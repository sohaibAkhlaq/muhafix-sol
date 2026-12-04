"""Muhafiz.sol - Streamlit app for first-pass Solidity vulnerability triage.

Run locally:
    streamlit run app/app.py

Presentation lives here, in ``app/components.py`` (pure HTML builders) and in
``app/styles.py`` (the single stylesheet). Inference, feature extraction and
explanation code in ``src/`` is unchanged.
"""

from __future__ import annotations

import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent.parent
# `streamlit run app/app.py` puts app/ itself on sys.path, where "app" resolves to this
# very file and `from app import components` fails as a circular import. Always put the
# project root first, and drop a wrongly cached non-package "app" module.
if str(ROOT) in sys.path:
    sys.path.remove(str(ROOT))
sys.path.insert(0, str(ROOT))
if "app" in sys.modules and not hasattr(sys.modules["app"], "__path__"):
    del sys.modules["app"]

from app import components as ui  # noqa: E402
from src.predict import MAX_INPUT_CHARS, InputError, MockPredictor  # noqa: E402

SAMPLES_DIR = ROOT / "app" / "sample_contracts"
FAVICON_PATH = ROOT / "app" / "static" / "favicon.png"
SAMPLE_TITLES = {item["file"]: f"{item['title']} - {item['expected_label']}" for item in ui.SAMPLE_CATALOG}
DEMO_SAMPLE = "04_weak_randomness_lottery.sol"
MODEL_LABELS = {
    "mlp": "Neural Network (MLP)",
    "logreg": "Logistic Regression",
    "forest": "Random Forest",
    "knn": "Nearest Neighbours",
    "tree": "Decision Tree",
    "mock": "Mock Predictor",
}

st.set_page_config(
    page_title="Muhafiz.sol | Smart Contract Triage",
    page_icon=str(FAVICON_PATH) if FAVICON_PATH.exists() else ":material/shield:",
    layout="wide",
    initial_sidebar_state="auto",
)
st.markdown(ui.get_css(), unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading the frozen model files...")
def get_predictor():
    """Return cached Predictor instance (or MockPredictor when models are absent)."""
    if os.environ.get("MUHAFIZ_MOCK") == "1":
        return MockPredictor(), "Mock mode (MUHAFIZ_MOCK=1)"
    try:
        from src.predict import Predictor

        return Predictor(), None
    except FileNotFoundError as exc:
        return MockPredictor(), f"Model files missing ({exc.filename}); running mock mode"


@st.cache_data
def load_model_metadata() -> Dict[str, str]:
    """Read model version from config.yaml and the frozen label map."""
    version, tag = "v1.0.0", "model-v1"
    cfg_path = ROOT / "config.yaml"
    if cfg_path.exists():
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        version = str(cfg.get("project", {}).get("version", version))
    lm_path = ROOT / "models" / "label_map.json"
    if lm_path.exists():
        import json

        version = str(json.loads(lm_path.read_text(encoding="utf-8")).get("version", version))
    return {"version": version, "tag": tag}


@st.cache_data
def load_eval_table(filename: str) -> Optional[pd.DataFrame]:
    """Load a CSV summary table from reports/tables/ if present."""
    p = ROOT / "reports" / "tables" / filename
    return pd.read_csv(p) if p.exists() else None


@st.cache_data
def pr_auc_for(model_key: str) -> Dict[str, float]:
    """Held-out test PR-AUC per family for the model that produced the scores."""
    df = load_eval_table(f"e1_per_class_{model_key}.csv")
    if df is None or not {"class", "pr_auc"} <= set(df.columns):
        return {}
    return {str(r["class"]): float(r["pr_auc"]) for _, r in df.iterrows()}


@st.cache_data
def score_note_for(model_key: str) -> str:
    """One sentence on what the scores mean, read from the validation table."""
    df = load_eval_table("model_selection_val.csv")
    row = None
    if df is not None and "model" in df.columns:
        hit = df[df["model"] == model_key]
        row = hit.iloc[0] if len(hit) else None
    if row is not None and str(row.get("calibrated")).strip().lower() == "true":
        return "Scores are Platt-calibrated probabilities (validation ECE {:.3f}).".format(float(row["ece_after"]))
    if row is not None:
        return ("Scores are raw model outputs, not calibrated probabilities "
                "(class-averaged validation ECE {:.3f}).".format(float(row["ece_before"])))
    return "Scores are raw model outputs."


@st.cache_data
def load_sample_source(filename: str) -> str:
    """Read a curated Solidity sample file from app/sample_contracts/."""
    return (SAMPLES_DIR / filename).read_text(encoding="utf-8")


@st.cache_data
def load_model_card_text() -> str:
    """Read docs/model_card.md if available."""
    p = ROOT / "docs" / "model_card.md"
    return p.read_text(encoding="utf-8") if p.exists() else "Model card not generated yet."


def _select_sample(filename: str, sync_sidebar: bool = True) -> None:
    """Load a sample contract into the editor."""
    st.session_state["code"] = load_sample_source(filename)
    st.session_state["loaded_sample"] = filename
    if sync_sidebar:
        st.session_state["sidebar_sample"] = filename
    st.session_state["source_name"] = filename
    st.session_state["input_source"] = "text"
    st.session_state.pop("last_error", None)


def _demo_sample() -> None:
    """Empty-state call to action: load the demo sample and analyse it on this run."""
    _select_sample(DEMO_SAMPLE)
    st.session_state["auto_scan"] = True


def _use_text() -> None:
    """Editor changed: if it no longer holds the loaded sample, treat it as pasted code."""
    st.session_state["input_source"] = "text"
    loaded = st.session_state.get("loaded_sample")
    if loaded and st.session_state.get("code", "") != load_sample_source(loaded):
        st.session_state["loaded_sample"] = None
        st.session_state["sidebar_sample"] = "(none)"  # stop the sidebar re-loading the sample over the edit
        st.session_state["source_name"] = "pasted-contract.sol"
    elif not st.session_state.get("source_name"):
        st.session_state["source_name"] = "pasted-contract.sol"


def _use_upload() -> None:
    st.session_state["input_source"] = "upload"


def _toast_export(kind: str) -> None:
    st.toast(f"{kind} downloaded.")


def run_staged_scan(source: str, name: str, model_key: str, scale: float) -> None:
    """Run the real pipeline; each status line names the call being made."""
    pred, _ = get_predictor()
    mock = isinstance(pred, MockPredictor)
    with st.status("Analysing contract...", expanded=True) as status:
        status.write("Parsing source")
        prepared = pred.prepare(source) if hasattr(pred, "prepare") else None

        if not mock and prepared is not None:
            status.write("Extracting features")
            X = pred.vec.transform([" ".join(prepared.tokens)])
            status.write(f"{X.nnz:,} non-zero n-gram features from {prepared.n_tokens_full:,} tokens")

        status.write("Scoring weakness families")
        result = pred.predict(source, model=model_key, threshold_scale=scale)

        explanation, similar = {"lines": {}, "functions": {}}, []
        if not mock:
            from src.explain import explain_all

            status.write("Locating risky lines")
            explanation = explain_all(source, pred, model=model_key)

            status.write("Finding similar contracts")
            similar = pred.similar(source, k=3)
        else:
            status.write("Mock mode: line explanations and similar contracts are skipped")

        tier = ui.display_risk_tier(result)
        n_flagged = sum(1 for v in result["flags"].values() if v)
        status.update(
            label=f"Done: {ui.RISK_STYLE[tier]['word']}, {n_flagged} of {len(result['flags'])} families flagged "
                  f"({result['latency_ms']:.0f} ms scoring)",
            state="complete",
            expanded=False,
        )

    st.session_state["scan"] = {
        "source": source,
        "name": name,
        "result": result,
        "explanation": explanation,
        "similar": similar,
        "scale": scale,
        "scanned_at": datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"),
    }
    st.session_state.pop("last_error", None)


def safe_scan(source: str, name: str, model_key: str, scale: float) -> None:
    """Run a scan; turn every failure into a friendly message, never a traceback."""
    try:
        run_staged_scan(source, name, model_key, scale)
    except (InputError, ui.UploadTooLarge) as exc:
        st.session_state.pop("scan", None)
        st.session_state["last_error"] = ("input", str(exc))
    except Exception as exc:  # noqa: BLE001 - presentation boundary
        st.session_state.pop("scan", None)
        st.session_state["last_error"] = ("internal", f"{type(exc).__name__}: {exc}")


# --------------------------------------------------------------------------- #
# Bootstrap predictor & deep-link support (?sample=...&scan=1)
# --------------------------------------------------------------------------- #
predictor, mock_reason = get_predictor()
meta = load_model_metadata()

qp = st.query_params
link_sample = qp.get("sample")
if link_sample and not link_sample.endswith(".sol"):
    link_sample += ".sol"
if link_sample in SAMPLE_TITLES and st.session_state.get("deep_link_done") != link_sample:
    st.session_state["deep_link_done"] = link_sample
    _select_sample(link_sample)
    if qp.get("scan") == "1":
        st.session_state["auto_scan"] = True

# --------------------------------------------------------------------------- #
# Sidebar
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown('<h2 class="muhafiz-h3">Load a contract</h2>', unsafe_allow_html=True)
    sample_options = ["(none)"] + [s["file"] for s in ui.SAMPLE_CATALOG]
    sample_choice = st.selectbox(
        "Sample contract",
        sample_options,
        key="sidebar_sample",
        format_func=lambda k: SAMPLE_TITLES.get(k, "Choose a sample..."),
        help="Puts a known example contract into the editor.",
    )
    if sample_choice != "(none)" and st.session_state.get("loaded_sample") != sample_choice:
        _select_sample(sample_choice, sync_sidebar=False)
    st.caption("Or paste Solidity into the editor, or upload a `.sol` file up to 2 MB.")

    st.divider()
    st.markdown('<h2 class="muhafiz-h3">Model settings</h2>', unsafe_allow_html=True)
    model = st.radio(
        "Model",
        predictor.available_models,
        index=predictor.available_models.index(predictor.default_model),
        format_func=lambda m: MODEL_LABELS.get(m, m) + (" (primary)" if m == predictor.default_model else ""),
    )
    scale = st.slider(
        "Alert threshold sensitivity",
        0.50, 1.50, 1.00, 0.05,
        format="%.2fx",
        help="Multiplies each family's validation F2 threshold. Below 1.00x flags more; above 1.00x flags less.",
    )
    scan_state_sb = st.session_state.get("scan")
    if scan_state_sb and (scan_state_sb["result"]["model"] != model or scan_state_sb.get("scale", 1.0) != scale):
        st.caption("Settings changed since the last scan. Press Analyse to apply them.")
    st.caption("Theme: open the menu (top right) > Settings > Theme to switch between dark and light.")

    st.divider()
    st.markdown('<h2 class="muhafiz-h3">How to read results</h2>', unsafe_allow_html=True)
    st.markdown(ui.sidebar_legend_html(), unsafe_allow_html=True)
    st.caption("Bars show each family's score; the dashed line marks its alert threshold.")

    st.divider()
    st.markdown('<h2 class="muhafiz-h3">About the model</h2>', unsafe_allow_html=True)
    st.caption(
        f"**{meta['tag']} (`{meta['version']}`)**, trained on **45,540** train / **9,759** validation / "
        f"**9,759** test contracts labelled by Slither, split by MinHash-LSH clone clusters (0.0% leakage)."
    )
    with st.expander("Full model card and limitations"):
        st.markdown(load_model_card_text())
    if mock_reason:
        st.warning(f"Fallback active: {mock_reason}")

# --------------------------------------------------------------------------- #
# Header
# --------------------------------------------------------------------------- #
st.markdown(
    ui.hero_header(
        model_version=f"{meta['tag']} v{meta['version']}",
        active_model=MODEL_LABELS.get(model, model),
        runtime_status="Mock mode" if mock_reason else "Frozen weights loaded",
    ),
    unsafe_allow_html=True,
)

tab_scan, tab_metrics, tab_batch, tab_about = st.tabs(
    ["Scan a contract", "Model benchmarks", "Batch scan", "About and limits"]
)

# --------------------------------------------------------------------------- #
# Tab 1: scan a single contract
# --------------------------------------------------------------------------- #
with tab_scan:
    with st.container(border=True, key="muhafiz_card_input"):
        st.markdown(ui.section_head("Contract source", "Solidity 0.4 to 0.8. A single flattened file works best."),
                    unsafe_allow_html=True)
        col_editor, col_upload = st.columns([3, 2], gap="medium")
        with col_editor:
            code_val = st.text_area(
                "Solidity source code",
                key="code",
                height=260,
                on_change=_use_text,
                placeholder="pragma solidity ^0.8.20;\ncontract Vault {\n    ...\n}",
            )
            active_mode = st.session_state.get("input_source", "text")
            active_name = st.session_state.get("source_name") or "pasted-contract.sol"
            st.markdown(ui.editor_meta_bar(code_val, active_name, active_mode, MAX_INPUT_CHARS), unsafe_allow_html=True)
            with st.expander("Line-numbered preview"):
                st.markdown(ui.editor_gutter_preview(code_val), unsafe_allow_html=True)

        with col_upload:
            upload = st.file_uploader(
                "Upload a .sol or .txt file",
                type=["sol", "txt"],
                on_change=_use_upload,
                help=f"Up to {ui.MAX_UPLOAD_MB} MB of UTF-8 text.",
            )
            use_upload = upload is not None and st.session_state.get("input_source", "upload") == "upload"
            if upload is not None:
                size_kb = len(upload.getvalue()) / 1024.0
                if len(upload.getvalue()) > ui.MAX_UPLOAD_MB * 1024 * 1024:
                    st.error(f"{upload.name} ({size_kb / 1024:.2f} MB) is over the {ui.MAX_UPLOAD_MB} MB limit. "
                             "Upload a smaller file or paste the relevant contract.")
                elif use_upload:
                    st.info(f"Analyse will scan the uploaded file `{upload.name}` ({size_kb:.1f} KB).")
                else:
                    st.caption("The editor changed after the upload, so Analyse will scan the editor text.")

            has_input = bool((upload is not None and use_upload) or (code_val and code_val.strip()))
            # Keep Analyse as the first st.button on the page (at.button[0] in tests/test_integration.py).
            analyse_clicked = st.button("Analyse contract", type="primary", disabled=not has_input, width="stretch")
            if not has_input:
                st.caption("Paste code, upload a file or load a sample to enable Analyse.")

    if analyse_clicked:
        try:
            if use_upload and upload is not None:
                source_text, source_name = ui.read_upload(upload, ui.MAX_UPLOAD_MB), upload.name
            else:
                source_text = st.session_state.get("code", "")
                source_name = st.session_state.get("source_name") or "pasted-contract.sol"
        except ui.UploadTooLarge as exc:
            st.session_state["last_error"] = ("input", str(exc))
        else:
            safe_scan(source_text, source_name, model, scale)
    elif st.session_state.pop("auto_scan", False):
        safe_scan(st.session_state.get("code", ""), st.session_state.get("source_name") or DEMO_SAMPLE,
                  model, scale)

    err = st.session_state.get("last_error")
    if err:
        kind, detail = err if isinstance(err, tuple) else ("input", str(err))
        if kind == "input":
            st.markdown(ui.error_state(
                "This input could not be analysed", detail,
                "Paste at least a few lines of real Solidity (comments alone are not enough), or load a sample."),
                unsafe_allow_html=True)
        else:
            st.markdown(ui.error_state(
                "Something went wrong while analysing", "The app hit an unexpected error and stopped the scan.",
                "Try again, or load a sample. If it keeps happening, report this detail: " + detail),
                unsafe_allow_html=True)
        st.button("Load the reentrancy sample instead", key="recover_sample_btn",
                  on_click=_select_sample, args=("02_reentrancy_bank.sol",))

    scan_state = st.session_state.get("scan")

    if not scan_state:
        st.markdown(ui.onboarding_strip(), unsafe_allow_html=True)
        st.button("Analyse a sample contract (BlockLottery)", type="primary", key="cta_demo",
                  on_click=_demo_sample, icon=":material/play_arrow:")

    with st.expander("Sample contracts (6 examples)", expanded=not scan_state):
        current_sample = st.session_state.get("loaded_sample", "")
        for row_start in range(0, len(ui.SAMPLE_CATALOG), 3):
            cols = st.columns(3, gap="small")
            for col, item in zip(cols, ui.SAMPLE_CATALOG[row_start: row_start + 3]):
                with col:
                    is_active = current_sample == item["file"]
                    st.markdown(ui.sample_card_html(item, active=is_active), unsafe_allow_html=True)
                    st.button(
                        "Loaded" if is_active else f"Load {item['title'].split()[0]}",
                        key=f"pick_{item['file']}",
                        width="stretch",
                        on_click=_select_sample,
                        args=(item["file"],),
                    )

    if scan_state:
        res = scan_state["result"]
        probs, thr, flags = res["probabilities"], res["thresholds"], res["flags"]
        n_flag = sum(1 for v in flags.values() if v)
        tier = ui.display_risk_tier(res)
        peak_cls = max(probs, key=probs.get)
        model_name = MODEL_LABELS.get(res["model"], res["model"])

        st.markdown(ui.status_line(
            f"Scanned {scan_state['name']}: {len(probs)} families scored, {n_flag} at or above their alert threshold."),
            unsafe_allow_html=True)
        for warning_msg in res.get("warnings", []):
            st.warning(warning_msg)

        st.markdown(ui.summary_card(
            tier=tier, file_name=scan_state["name"], peak_family=ui.class_title(peak_cls),
            peak_prob=probs[peak_cls], n_flagged=n_flag, total=len(probs),
            latency_ms=res["latency_ms"], model_name=model_name),
            unsafe_allow_html=True)

        with st.container(border=True, key="muhafiz_card_families"):
            st.markdown(ui.section_head("Weakness families vs alert thresholds", score_note_for(res["model"])),
                        unsafe_allow_html=True)
            st.markdown(ui.chart_legend(), unsafe_allow_html=True)
            ch_col, card_col = st.columns([1, 1], gap="large")
            with ch_col, st.container(key="muhafiz_chart"):
                st.plotly_chart(ui.build_plotly_probability_chart(res), width="stretch", theme="streamlit",
                                config={"displayModeBar": False, "responsive": True})
            with card_col:
                st.markdown(ui.family_list(res, pr_auc_for(res["model"])), unsafe_allow_html=True)

            with st.expander("Technical definitions and fixes"):
                st.dataframe(pd.DataFrame([
                    {"Family": ui.class_title(c), "Score": ui.fmt_pct(probs[c]), "Alert threshold": ui.fmt_pct(thr[c]),
                     "Technical definition": ui.CLASS_INFO.get(c, {}).get("tech", ""),
                     "Recommended fix": ui.CLASS_INFO.get(c, {}).get("fix", "")}
                    for c in sorted(probs, key=lambda k: -probs[k])
                ]), hide_index=True, width="stretch")

        with st.container(border=True, key="muhafiz_card_where"):
            st.markdown(ui.section_head("Which lines drive the score",
                                        "Each line is removed in turn; the bigger the score drop, the more that line matters."),
                        unsafe_allow_html=True)
            by_score = sorted(probs, key=lambda k: -probs[k])
            order = [c for c in by_score if flags[c]] + [c for c in by_score if not flags[c]]  # highest flagged first
            chosen = st.selectbox(
                "Family to explain",
                order,
                format_func=lambda c: ui.class_title(c) + (" (flagged)" if flags[c] else ""),
            )
            info = ui.CLASS_INFO.get(chosen, {})
            if info:
                st.info(f"**{info['title']}**: {info['plain']}\n\n*Fix:* {info['fix']}")
            items = [it for it in scan_state["explanation"].get("lines", {}).get(chosen, [])
                     if it["score"] >= ui.MIN_SHOWN_DROP]
            if items:
                st.dataframe(pd.DataFrame([
                    {"Rank": i + 1, "Line": it["line"], "Function": it["function"] or "top level",
                     "Score drop": round(it["score"], 3), "Source line": it["text"].strip()}
                    for i, it in enumerate(items)
                ]), hide_index=True, width="stretch")
            else:
                st.caption("No single line lowers this family's score by 0.01 or more when removed.")
            st.markdown(ui.code_viewer(scan_state["source"], {it["line"]: it["score"] for it in items},
                                       family_name=ui.class_title(chosen)), unsafe_allow_html=True)
            funcs = scan_state["explanation"].get("functions", {}).get(chosen, [])
            if funcs:
                with st.expander("Impact of removing whole functions"):
                    st.dataframe(pd.DataFrame([
                        {"Function": f["function"], "Kind": f["kind"], "Lines": f"{f['start_line']}-{f['end_line']}",
                         "Score drop": round(f["score"], 3)} for f in funcs
                    ]), hide_index=True, width="stretch")

        if scan_state["similar"]:
            with st.container(border=True, key="muhafiz_card_similar"):
                st.markdown(ui.section_head("Similar contracts from the training set",
                                            "Nearest neighbours by cosine similarity in the 256-dimension SVD space."),
                            unsafe_allow_html=True)
                sim_cols = st.columns(len(scan_state["similar"]), gap="medium")
                for col, sim_item in zip(sim_cols, scan_state["similar"]):
                    with col:
                        st.markdown(ui.similar_card_html(sim_item), unsafe_allow_html=True)
                        with st.expander("Matched code"):
                            st.code(sim_item.get("snippet", "")[:600] or "(no preview)", language="solidity")

        with st.container(border=True, key="muhafiz_card_download"):
            st.markdown(ui.section_head("Export", "Both files include a timestamp and the not-an-audit notice."),
                        unsafe_allow_html=True)
            d1, d2 = st.columns(2, gap="medium")
            stem = Path(scan_state["name"]).stem or "contract"
            stamp = scan_state.get("scanned_at", datetime.now(timezone.utc).strftime("%Y%m%d-%H%M%S"))
            report_args = (res, scan_state["explanation"], scan_state["similar"], scan_state["name"])
            d1.download_button("Download Markdown summary", ui.report_markdown(*report_args),
                               file_name=f"muhafiz_{stem}_{stamp}.md", mime="text/markdown", width="stretch",
                               on_click=_toast_export, args=("Markdown summary",), icon=":material/description:")
            d2.download_button("Download JSON report", ui.report_json(*report_args),
                               file_name=f"muhafiz_{stem}_{stamp}.json", mime="application/json", width="stretch",
                               on_click=_toast_export, args=("JSON report",), icon=":material/data_object:")

# --------------------------------------------------------------------------- #
# Tab 2: benchmarks
# --------------------------------------------------------------------------- #
with tab_metrics:
    st.markdown(ui.section_head("Benchmark results", "Loaded from reports/tables/, the same files the final report uses."),
                unsafe_allow_html=True)
    for key_id, title, sub, csv_name in [
        ("muhafiz_card_e1", "Model comparison (held-out clone-cluster test split, n = 9,759)", "Higher PR-AUC and F1 are better.", "e1_test_summary.csv"),
        ("muhafiz_card_e2", "Clone-cluster split vs random split", "Shows why near-duplicate grouping is needed.", "e2_leakage.csv"),
        ("muhafiz_card_e3", "External benchmark: SmartBugs Curated", "Human-labelled Solidity contracts.", "e3_smartbugs_recall.csv"),
        ("muhafiz_card_e3b", "Line-level hit rate on SmartBugs", "Share of contracts whose vulnerable line is in the top 1 / top 3.", "e3b_hit_rate.csv"),
    ]:
        df = load_eval_table(csv_name)
        if df is not None:
            with st.container(border=True, key=key_id):
                st.markdown(f'<h3 class="muhafiz-h3">{ui.esc(title)}</h3><p class="muhafiz-small">{ui.esc(sub)}</p>',
                            unsafe_allow_html=True)
                st.dataframe(df, hide_index=True, width="stretch")

# --------------------------------------------------------------------------- #
# Tab 3: batch scan
# --------------------------------------------------------------------------- #
with tab_batch:
    with st.container(border=True, key="muhafiz_card_batch"):
        st.markdown(ui.section_head("Batch scan", "Upload several contracts to rank them by risk."), unsafe_allow_html=True)
        batch_files = st.file_uploader("Upload .sol or .txt files", type=["sol", "txt"],
                                       accept_multiple_files=True, key="batch_files")
        if batch_files and st.button("Scan all contracts", type="primary"):
            rows = []
            progress = st.progress(0.0, text="Scanning...")
            for idx, f in enumerate(batch_files):
                try:
                    r = predictor.predict(ui.read_upload(f, ui.MAX_UPLOAD_MB), model=model, threshold_scale=scale)
                    top = max(r["probabilities"], key=r["probabilities"].get)
                    rows.append({
                        "File": f.name,
                        "Tier": ui.display_risk_tier(r).upper(),
                        "Top family": ui.class_title(top),
                        "Peak score": round(r["probabilities"][top], 3),
                        "Flagged families": ", ".join(ui.class_title(c) for c, v in r["flags"].items() if v) or "-",
                    })
                except (InputError, ui.UploadTooLarge) as exc:
                    rows.append({"File": f.name, "Tier": "ERROR", "Top family": str(exc), "Peak score": None,
                                 "Flagged families": "-"})
                except Exception as exc:  # noqa: BLE001
                    rows.append({"File": f.name, "Tier": "ERROR", "Top family": f"Unexpected error ({type(exc).__name__})",
                                 "Peak score": None, "Flagged families": "-"})
                progress.progress((idx + 1) / len(batch_files), text=f"Scanned {idx + 1} of {len(batch_files)}")
            rank_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "ERROR": 4}
            out_df = pd.DataFrame(rows).sort_values(
                ["Tier", "Peak score"],
                key=lambda col: col.map(rank_order) if col.name == "Tier" else -col.fillna(0),
            )
            st.markdown(ui.status_line(f"Scanned {len(rows)} file(s), highest risk first."), unsafe_allow_html=True)
            st.dataframe(out_df, hide_index=True, width="stretch")
            st.download_button("Download batch summary (CSV)", out_df.to_csv(index=False),
                               file_name="muhafiz_batch_triage.csv", mime="text/csv",
                               on_click=_toast_export, args=("Batch CSV",))
        elif not batch_files:
            st.markdown(ui.empty_state("upload", "Upload two or more Solidity files above to rank them by risk."),
                        unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Tab 4: scope and limitations
# --------------------------------------------------------------------------- #
with tab_about:
    with st.container(border=True, key="muhafiz_card_about"):
        st.markdown("""
### How it works
Muhafiz.sol turns cleaned Solidity source into token 1-3-gram TF-IDF vectors (20,000 features) and scores them with a frozen multi-label neural network (MLP `20,000 -> 512 -> 128 -> 7`), alongside baseline models. Line explanations come from two-stage occlusion (whole functions, then single lines). Similar contracts are found in a 256-dimension TruncatedSVD space.

### Out of scope
- It does **not** compile bytecode, run transactions, connect to nodes, or generate exploits.
- It does **not** replace static or symbolic analysers (Slither, Mythril) or a professional audit.

### Known limitations
- Training labels come from Slither detectors, so Slither's blind spots carry over to the model.
- Integer overflow, denial of service, front-running and timestamp dependence have no matching training labels.
- Short Solidity 0.8 snippets using newer syntax such as `.call{value: ...}()` can differ from the older 0.4-0.6 training code.
- A **Low risk** result only means no family crossed its alert threshold. It never proves a contract is safe.
""")

st.markdown(ui.disclaimer_html(), unsafe_allow_html=True)
