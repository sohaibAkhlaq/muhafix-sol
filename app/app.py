"""Muhafiz.sol - Streamlit security operations console for Solidity triage.

Run locally:
    streamlit run app/app.py

Presentation and UI orchestration live here, in ``app/components.py``, and in
``app/styles.py``. Inference, feature extraction, and explanation modules in
``src/`` remain untouched.
"""

from __future__ import annotations

import importlib.util
import json
import os
import sys
from pathlib import Path
from typing import Dict, Optional

import pandas as pd
import streamlit as st
import yaml

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app import components as ui  # noqa: E402
from src.predict import MAX_INPUT_CHARS, InputError, MockPredictor  # noqa: E402

SAMPLES_DIR = ROOT / "app" / "sample_contracts"
FAVICON_PATH = ROOT / "app" / "static" / "favicon.png"
SAMPLE_TITLES = {item["file"]: f"{item['title']} - {item['expected_label']}" for item in ui.SAMPLE_CATALOG}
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
    initial_sidebar_state="expanded",
)
st.markdown(ui.get_css(), unsafe_allow_html=True)


@st.cache_resource(show_spinner="Loading frozen model-v1 artefacts...")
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
    """Read model version and dataset metadata from frozen JSON and config.yaml."""
    version = "v1.0.0"
    tag = "model-v1"
    cfg_path = ROOT / "config.yaml"
    if cfg_path.exists():
        cfg = yaml.safe_load(cfg_path.read_text(encoding="utf-8")) or {}
        version = str(cfg.get("project", {}).get("version", version))
    lm_path = ROOT / "models" / "label_map.json"
    if lm_path.exists():
        lm = json.loads(lm_path.read_text(encoding="utf-8"))
        version = str(lm.get("version", version))
    return {"version": version, "tag": tag}


@st.cache_data
def load_eval_table(filename: str) -> Optional[pd.DataFrame]:
    """Load a cached CSV summary table from reports/tables/ if present."""
    p = ROOT / "reports" / "tables" / filename
    return pd.read_csv(p) if p.exists() else None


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
    """Load a sample contract cleanly into session state."""
    st.session_state["code"] = load_sample_source(filename)
    st.session_state["loaded_sample"] = filename
    if sync_sidebar:
        st.session_state["sidebar_sample"] = filename
    st.session_state["source_name"] = filename
    st.session_state["input_source"] = "text"
    st.session_state.pop("last_error", None)


def _use_text() -> None:
    st.session_state["input_source"] = "text"
    if not st.session_state.get("source_name"):
        st.session_state["source_name"] = "pasted-contract.sol"


def _use_upload() -> None:
    st.session_state["input_source"] = "upload"


def _toast_export(kind: str) -> None:
    st.toast(f"{kind} downloaded.")


def run_staged_scan(source: str, name: str, model_key: str, scale: float) -> None:
    """Execute the real 5-step prediction, explanation, and retrieval pipeline inside st.status."""
    pred, _ = get_predictor()
    with st.status("Running vulnerability triage pipeline...", expanded=True) as status:
        status.write("1/5 Parsing source & validating Solidity constraints...")
        pred.prepare(source)

        status.write("2/5 Extracting TF-IDF 1-3-grams & scoring 7 weakness families...")
        result = pred.predict(source, model=model_key, threshold_scale=scale)

        status.write("3/5 Evaluating per-class F2 thresholds & severity tier...")
        n_flagged = sum(1 for v in result["flags"].values() if v)
        tier = ui.display_risk_tier(result)

        explanation, similar = {"lines": {}, "functions": {}}, []
        if not isinstance(pred, MockPredictor):
            from src.explain import explain_all

            status.write("4/5 Locating high-impact lines via two-stage occlusion...")
            explanation = explain_all(source, pred, model=model_key)

            status.write("5/5 Retrieving nearest Ethereum training contracts...")
            similar = pred.similar(source, k=3)
        else:
            status.write("4/5 Skipping occlusion & retrieval (mock mode active)...")
            status.write("5/5 Pipeline complete.")

        status.update(
            label=f"Scan complete: {tier.upper()} ({n_flagged} flagged, {result['latency_ms']:.0f} ms)",
            state="complete",
            expanded=False,
        )

    st.session_state["scan"] = {
        "source": source,
        "name": name,
        "result": result,
        "explanation": explanation,
        "similar": similar,
    }
    st.session_state.pop("last_error", None)


def render_probability_chart(result: Dict, light_mode: bool) -> None:
    """Render interactive Plotly chart when installed, otherwise transparent Altair chart."""
    if importlib.util.find_spec("plotly") is not None:
        fig = ui.build_plotly_probability_chart(result, light_mode=light_mode)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
    else:
        chart = ui.build_altair_probability_chart(result, light_mode=light_mode)
        st.altair_chart(chart, width="stretch")


# --------------------------------------------------------------------------- #
# Bootstrap predictor & deep-link support (?sample=...&scan=1)
# --------------------------------------------------------------------------- #
predictor, mock_reason = get_predictor()
meta = load_model_metadata()

qp = st.query_params
link_sample = qp.get("sample")
if link_sample and not link_sample.endswith(".sol"):
    link_sample += ".sol"
pending_auto_scan = False
if link_sample in SAMPLE_TITLES and st.session_state.get("deep_link_done") != link_sample:
    st.session_state["deep_link_done"] = link_sample
    _select_sample(link_sample)
    pending_auto_scan = qp.get("scan") == "1"

# --------------------------------------------------------------------------- #
# Sidebar: Load a contract | About the model | How to read results
# --------------------------------------------------------------------------- #
with st.sidebar:
    st.markdown("### Load a contract")
    sample_options = ["(none)"] + [s["file"] for s in ui.SAMPLE_CATALOG]
    sample_choice = st.selectbox(
        "Curated benchmark sample",
        sample_options,
        key="sidebar_sample",
        format_func=lambda k: SAMPLE_TITLES.get(k, "Choose a sample..."),
        help="Populates the code editor below with a known benchmark Solidity contract.",
    )
    if sample_choice != "(none)" and st.session_state.get("loaded_sample") != sample_choice:
        _select_sample(sample_choice, sync_sidebar=False)

    st.caption("Or paste Solidity directly in the editor or drop a `.sol` file up to 2 MB.")

    st.divider()
    st.markdown("### Inference controls")
    model = st.radio(
        "Model family",
        predictor.available_models,
        index=predictor.available_models.index(predictor.default_model),
        format_func=lambda m: MODEL_LABELS.get(m, m) + (" (primary)" if m == predictor.default_model else ""),
    )
    scale = st.slider(
        "Decision threshold sensitivity",
        0.50,
        1.50,
        1.00,
        0.05,
        format="%.2fx",
        help="Scales validation F2 thresholds. <1.00x flags more aggressively; >1.00x is stricter.",
    )
    theme_choice = st.selectbox(
        "Surface theme",
        ["Dark console (default)", "Light audit", "Follow OS preference"],
        index=0,
        help="Dark console is the primary security theme; Light audit or Follow OS ensure legibility in any environment.",
    )
    theme_class = (
        "muhafiz-theme-light"
        if theme_choice == "Light audit"
        else ("muhafiz-theme-auto" if theme_choice == "Follow OS preference" else "muhafiz-theme-dark")
    )
    light_mode = theme_choice == "Light audit"
    st.markdown(f'<span class="{theme_class}" aria-hidden="true"></span>', unsafe_allow_html=True)

    st.divider()
    st.markdown("### How to read results")
    st.markdown(ui.sidebar_legend_html(), unsafe_allow_html=True)
    st.caption("Bars show predicted score; dashed lines mark each family's alert threshold.")

    st.divider()
    st.markdown("### About the model")
    st.caption(
        f"**{meta['tag']} (`{meta['version']}`)** trained on **45,540** train / **9,759** val / "
        f"**9,759** test unique Slither contracts split by MinHash-LSH clone clusters (0.0% leakage)."
    )
    st.warning(ui.DISCLAIMER)
    with st.expander("Full model card & limitations"):
        st.markdown(load_model_card_text())
    if mock_reason:
        st.warning(f"Fallback active: {mock_reason}")

# --------------------------------------------------------------------------- #
# Custom security console hero header
# --------------------------------------------------------------------------- #
runtime_pill = "Mock mode" if mock_reason else "Frozen weights ready"
st.markdown(
    ui.hero_header(
        model_version=f"{meta['tag']} v{meta['version']}",
        active_model=MODEL_LABELS.get(model, model),
        runtime_status=runtime_pill,
    ),
    unsafe_allow_html=True,
)

if pending_auto_scan:
    try:
        run_staged_scan(st.session_state["code"], link_sample, predictor.default_model, 1.0)
    except InputError:
        pass

tab_scan, tab_metrics, tab_batch, tab_about = st.tabs(
    ["Scan a contract", "Model benchmarks", "Batch scan", "About & limits"]
)

# --------------------------------------------------------------------------- #
# Tab 1: Single-contract scanner & results dashboard
# --------------------------------------------------------------------------- #
with tab_scan:
    with st.container(border=True, key="muhafiz_card_input"):
        st.markdown(
            '<div class="muhafiz-section-head">'
            '<span class="muhafiz-section-title">Contract Source Input</span>'
            '<span class="muhafiz-chip">Solidity 0.4 - 0.8 &middot; Single flattened file recommended</span>'
            '</div>',
            unsafe_allow_html=True,
        )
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
            st.markdown(
                ui.editor_meta_bar(code_val, active_name, active_mode, MAX_INPUT_CHARS),
                unsafe_allow_html=True,
            )
            with st.expander("Line-numbered syntax preview"):
                st.markdown(ui.editor_gutter_preview(code_val), unsafe_allow_html=True)

        with col_upload:
            upload = st.file_uploader(
                "Upload `.sol` or `.txt` file",
                type=["sol", "txt"],
                on_change=_use_upload,
                help=f"Maximum size {ui.MAX_UPLOAD_MB} MB. Only UTF-8 source text is parsed.",
            )
            use_upload = upload is not None and st.session_state.get("input_source", "upload") == "upload"
            if upload is not None:
                size_kb = len(upload.getvalue()) / 1024.0
                if len(upload.getvalue()) > ui.MAX_UPLOAD_MB * 1024 * 1024:
                    st.error(f"{upload.name} ({size_kb/1024:.2f} MB) exceeds the {ui.MAX_UPLOAD_MB} MB limit.")
                elif use_upload:
                    st.info(f"Active input: uploaded file `{upload.name}` ({size_kb:.1f} KB).")
                else:
                    st.caption("Editor buffer was modified after upload; Analyse will scan editor text.")

            has_input = bool((upload is not None and use_upload) or (code_val and code_val.strip()))
            # IMPORTANT: Keep Analyse as the very first st.button on the page (at.button[0]) for tests/test_integration.py
            analyse_clicked = st.button(
                "Analyse contract",
                type="primary",
                disabled=not has_input,
                width="stretch",
            )
            if not has_input:
                st.caption("Hint: paste Solidity code, upload a `.sol` file, or pick a sample card below to enable Analyse.")

    if analyse_clicked:
        try:
            if use_upload and upload is not None:
                source_text = ui.read_upload(upload, ui.MAX_UPLOAD_MB)
                source_name = upload.name
            else:
                source_text = st.session_state.get("code", "")
                source_name = st.session_state.get("source_name") or "pasted-contract.sol"
            run_staged_scan(source_text, source_name, model, scale)
        except (InputError, ui.UploadTooLarge) as exc:
            st.session_state.pop("scan", None)
            st.session_state["last_error"] = str(exc)

    if st.session_state.get("last_error"):
        st.markdown(
            ui.error_state(
                "Unable to analyse input",
                st.session_state["last_error"],
                "Provide at least 5 valid Solidity tokens (not comments alone), or load a sample contract below.",
            ),
            unsafe_allow_html=True,
        )
        st.button(
            "Load working reentrancy sample",
            type="secondary",
            key="recover_sample_btn",
            on_click=_select_sample,
            args=("02_reentrancy_bank.sol",),
        )

    # Interactive selectable sample contract cards (placed AFTER Analyse button)
    with st.expander("Quick-load benchmark sample contracts (6 curated examples)", expanded="scan" not in st.session_state):
        current_sample = st.session_state.get("loaded_sample", "")
        for row_start in range(0, len(ui.SAMPLE_CATALOG), 3):
            cols = st.columns(3, gap="small")
            for col, item in zip(cols, ui.SAMPLE_CATALOG[row_start : row_start + 3]):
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

    scan_state = st.session_state.get("scan")
    if scan_state:
        res = scan_state["result"]
        probs = res["probabilities"]
        thr = res["thresholds"]
        flags = res["flags"]
        n_flag = sum(1 for v in flags.values() if v)
        tier = ui.display_risk_tier(res)
        peak_cls = max(probs, key=probs.get)
        peak_prob = probs[peak_cls]

        st.markdown(
            ui.status_line(
                f"Scanned {scan_state['name']}: {len(probs)} families evaluated, {n_flag} crossed alert threshold."
            ),
            unsafe_allow_html=True,
        )
        for warning_msg in res.get("warnings", []):
            st.warning(warning_msg)

        # Summary KPI row: Large Risk Badge | Radial Gauge | Flagged Counter
        with st.container(border=True, key="muhafiz_card_summary"):
            st.markdown(f"#### Assessment summary &mdash; `{scan_state['name']}`")
            k1, k2, k3 = st.columns([2.2, 1, 1], gap="medium")
            with k1:
                st.markdown(ui.risk_badge(tier), unsafe_allow_html=True)
            with k2:
                st.markdown(
                    ui.radial_gauge_svg(peak_prob, tier, f"Peak: {ui.class_title(peak_cls)}"),
                    unsafe_allow_html=True,
                )
            with k3:
                st.markdown(
                    ui.kpi_flagged_box(n_flag, len(probs), res["latency_ms"], MODEL_LABELS.get(res["model"], res["model"])),
                    unsafe_allow_html=True,
                )

        # Weakness families breakdown: interactive chart + sorted cards + technical definitions
        with st.container(border=True, key="muhafiz_card_families"):
            st.markdown("#### Weakness family probabilities vs alert thresholds")
            st.caption(
                "Probabilities are raw F2 triage scores for MLP (class-averaged validation ECE 0.0475) "
                "and Platt-calibrated probabilities for Logistic Regression."
            )
            ch_col, card_col = st.columns([1.05, 1.15], gap="large")
            with ch_col:
                render_probability_chart(res, light_mode=light_mode)
            with card_col:
                per_class_df = load_eval_table("e1_per_class_mlp.csv")
                pr_lookup = {}
                if per_class_df is not None and "class" in per_class_df.columns:
                    pr_lookup = {
                        row["class"]: f"PR-AUC {row['pr_auc']:.2f}"
                        for _, row in per_class_df.iterrows()
                    }
                sorted_classes = sorted(probs, key=lambda c: -probs[c])
                cards_html = "".join(
                    ui.weakness_family_card_html(
                        c, probs[c], thr[c], flags[c], band_text=pr_lookup.get(c, "")
                    )
                    for c in sorted_classes
                )
                st.markdown(cards_html, unsafe_allow_html=True)

            with st.expander("Technical Slither definitions & test-split benchmarks"):
                tech_rows = []
                for c in sorted_classes:
                    ci = ui.CLASS_INFO.get(c, {})
                    tech_rows.append(
                        {
                            "Family": ui.class_title(c),
                            "Score": f"{probs[c]:.1%}",
                            "Threshold": f"{thr[c]:.1%}",
                            "Technical definition": ci.get("tech", ""),
                            "Recommended fix": ci.get("fix", ""),
                        }
                    )
                st.dataframe(pd.DataFrame(tech_rows), hide_index=True, width="stretch")

        # Line-level explanation highlighting & syntax-highlighted source viewer
        with st.container(border=True, key="muhafiz_card_where"):
            st.markdown("#### Line-level occlusion explanation")
            flagged_classes = [c for c, fl in flags.items() if fl]
            order = flagged_classes + [c for c in sorted(probs, key=lambda k: -probs[k]) if c not in flagged_classes]
            chosen = st.selectbox(
                "Inspect responsible lines for family",
                order,
                format_func=lambda c: ui.class_title(c) + (" (FLAGGED)" if flags[c] else ""),
            )
            info = ui.CLASS_INFO.get(chosen, {})
            if info:
                st.info(
                    f"**{info['title']}**: {info['plain']}\n\n"
                    f"*Technical scope:* {info.get('tech', '')}\n\n"
                    f"*Remediation:* {info['fix']}"
                )
            items = [
                it
                for it in scan_state["explanation"].get("lines", {}).get(chosen, [])
                if it["score"] >= ui.MIN_SHOWN_DROP
            ]
            if items:
                st.dataframe(
                    pd.DataFrame(
                        [
                            {
                                "Rank": idx + 1,
                                "Line": it["line"],
                                "Scope": it["function"] or "top-level",
                                "Score drop": round(it["score"], 3),
                                "Source line": it["text"].strip(),
                            }
                            for idx, it in enumerate(items)
                        ]
                    ),
                    hide_index=True,
                    width="stretch",
                )
            else:
                st.caption("No single line produced a >= 0.01 probability drop when occluded for this family.")

            st.markdown(
                ui.code_viewer(
                    scan_state["source"],
                    {it["line"]: it["score"] for it in items},
                    family_name=ui.class_title(chosen),
                ),
                unsafe_allow_html=True,
            )

            funcs = scan_state["explanation"].get("functions", {}).get(chosen, [])
            if funcs:
                with st.expander("Function-level occlusion impact"):
                    st.dataframe(
                        pd.DataFrame(
                            [
                                {
                                    "Function": f["function"],
                                    "Kind": f["kind"],
                                    "Lines": f"{f['start_line']}-{f['end_line']}",
                                    "Score drop": round(f["score"], 3),
                                }
                                for f in funcs
                            ]
                        ),
                        hide_index=True,
                        width="stretch",
                    )

        # Similar known contracts
        if scan_state["similar"]:
            with st.container(border=True, key="muhafiz_card_similar"):
                st.markdown("#### Nearest Ethereum training neighbours")
                st.caption(
                    "Retrieved via cosine similarity in 256-D TruncatedSVD TF-IDF space across the deduplicated training pool."
                )
                sim_cols = st.columns(len(scan_state["similar"]), gap="medium")
                for col, sim_item in zip(sim_cols, scan_state["similar"]):
                    with col:
                        st.markdown(ui.similar_card_html(sim_item), unsafe_allow_html=True)
                        with st.expander("View matched code snippet"):
                            st.code(sim_item.get("snippet", "")[:600] or "(no preview)", language="solidity")

        # Download report
        with st.container(border=True, key="muhafiz_card_download"):
            st.markdown("#### Export triage report")
            d1, d2 = st.columns(2, gap="medium")
            report_args = (res, scan_state["explanation"], scan_state["similar"], scan_state["name"])
            d1.download_button(
                "Download Markdown report",
                ui.report_markdown(*report_args),
                file_name="muhafiz_scan_report.md",
                mime="text/markdown",
                width="stretch",
                on_click=_toast_export,
                args=("Markdown report",),
            )
            d2.download_button(
                "Download JSON report",
                ui.report_json(*report_args),
                file_name="muhafiz_scan_report.json",
                mime="application/json",
                width="stretch",
                on_click=_toast_export,
                args=("JSON report",),
            )
    else:
        st.markdown(ui.onboarding_strip(), unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Tab 2: Model benchmarks
# --------------------------------------------------------------------------- #
with tab_metrics:
    st.markdown("### Held-out & external benchmark results")
    st.caption("All metrics are loaded directly from `reports/tables/` matching the final project report.")
    for key_id, title, sub, csv_name in [
        ("muhafiz_card_e1", "Model family comparison (held-out cluster test split, n = 9,759)", "Higher PR-AUC and F1 are better.", "e1_test_summary.csv"),
        ("muhafiz_card_e2", "MinHash-LSH cluster split vs random split leakage", "Shows why near-clone grouping is mandatory.", "e2_leakage.csv"),
        ("muhafiz_card_e3", "Independent benchmark: SmartBugs Curated", "Human-annotated Solidity contracts split by overlap.", "e3_smartbugs_recall.csv"),
        ("muhafiz_card_e3b", "Line-level occlusion hit rate on SmartBugs", "Fraction of contracts whose vulnerable line falls in Top-1 / Top-3.", "e3b_hit_rate.csv"),
    ]:
        df = load_eval_table(csv_name)
        if df is not None:
            with st.container(border=True, key=key_id):
                st.markdown(f"#### {title}")
                st.caption(sub)
                st.dataframe(df, hide_index=True, width="stretch")

# --------------------------------------------------------------------------- #
# Tab 3: Batch scanner
# --------------------------------------------------------------------------- #
with tab_batch:
    st.markdown("### Batch contract triage")
    with st.container(border=True, key="muhafiz_card_batch"):
        batch_files = st.file_uploader(
            "Drop multiple `.sol` or `.txt` files to rank by risk",
            type=["sol", "txt"],
            accept_multiple_files=True,
            key="batch_files",
        )
        if batch_files and st.button("Scan all contracts", type="primary"):
            rows = []
            progress = st.progress(0.0, text="Scanning batch...")
            for idx, f in enumerate(batch_files):
                try:
                    r = predictor.predict(ui.read_upload(f, ui.MAX_UPLOAD_MB), model=model, threshold_scale=scale)
                    tier_b = ui.display_risk_tier(r)
                    top = max(r["probabilities"], key=r["probabilities"].get)
                    rows.append(
                        {
                            "File": f.name,
                            "Tier": tier_b.upper(),
                            "Top family": ui.class_title(top),
                            "Peak score": round(r["probabilities"][top], 3),
                            "Flagged families": ", ".join(ui.class_title(c) for c, v in r["flags"].items() if v) or "-",
                        }
                    )
                except (InputError, ui.UploadTooLarge) as exc:
                    rows.append({"File": f.name, "Tier": "ERROR", "Top family": str(exc), "Peak score": None, "Flagged families": "-"})
                progress.progress((idx + 1) / len(batch_files), text=f"Processed {idx + 1}/{len(batch_files)} files")
            rank_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3, "ERROR": 4}
            out_df = pd.DataFrame(rows).sort_values(
                ["Tier", "Peak score"],
                key=lambda col: col.map(rank_order) if col.name == "Tier" else -col.fillna(0),
            )
            st.markdown(ui.status_line(f"Scanned {len(rows)} file(s), ordered highest to lowest severity."), unsafe_allow_html=True)
            st.dataframe(out_df, hide_index=True, width="stretch")
            st.download_button(
                "Download batch summary (CSV)",
                out_df.to_csv(index=False),
                file_name="muhafiz_batch_triage.csv",
                mime="text/csv",
                on_click=_toast_export,
                args=("Batch CSV",),
            )
        elif not batch_files:
            st.markdown(ui.empty_state("code", "Upload two or more Solidity files above to compare and rank them by severity."), unsafe_allow_html=True)

# --------------------------------------------------------------------------- #
# Tab 4: Scope & honest limitations
# --------------------------------------------------------------------------- #
with tab_about:
    with st.container(border=True, key="muhafiz_card_about"):
        st.markdown("""
### Scope & Engineering Architecture
Muhafiz.sol converts cleaned Solidity source code into normalized token 1–3-gram TF-IDF vectors (20,000 features) and evaluates a frozen multi-label Neural Network (MLP `20,000 -> 512 -> 128 -> 7`) alongside baseline classifiers. Feature attribution uses model-agnostic two-stage occlusion (function blocks, then individual lines), and similar contract lookup operates in a 256-D TruncatedSVD subspace.

### Out of Scope
- Does **not** compile bytecode, execute transactions, connect to RPC nodes, or generate exploits.
- Does **not** replace formal static/symbolic verifiers (Slither, Mythril) or professional human audits.

### Honest Model Limitations
- Weak supervision labels come from Slither v0.x detectors, so Slither blind spots propagate to predictions.
- Integer overflow/underflow, denial of service, front-running, and timestamp dependence lack matching Slither training labels.
- Short Solidity `0.8` snippets using newer `.call{value: ...}()` syntax can diverge from older `0.4–0.6` training token patterns.
- A **Low risk** badge only means no class crossed its triage threshold — never proof of contract safety.
""")

st.divider()
st.caption(f"Important triage notice: {ui.DISCLAIMER}")
