"""Pure HTML/SVG rendering helpers and UI adapters for Muhafiz.sol.

Every dynamic string passed from contract code, filenames, model outputs, or
similarity metadata is escaped via ``html.escape`` before interpolation.
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional, Tuple

from app.styles import get_css

MAX_UPLOAD_MB = 2
MIN_SHOWN_DROP = 0.01

DISCLAIMER = (
    "Muhafiz.sol is a student research tool and a fast first-pass triage aid. "
    "It does not replace a professional security audit, never certifies that a "
    "contract is safe, and is not affiliated with or approved by PVARA or any regulator."
)

RISK_COLORS: Dict[str, str] = {
    "low": "#22C55E",
    "medium": "#F59E0B",
    "high": "#F97316",
    "critical": "#EF4444",
}

RISK_STYLE: Dict[str, Dict[str, str]] = {
    "low": {
        "icon": "check_circle",
        "word": "Low risk",
        "tone": "low",
        "color": "#22C55E",
        "text": "No weakness family crossed its alert level. This is NOT a safety guarantee.",
    },
    "medium": {
        "icon": "alert_triangle",
        "word": "Medium risk",
        "tone": "medium",
        "color": "#F59E0B",
        "text": "At least one weakness family crossed its alert level. Inspect the flagged lines.",
    },
    "high": {
        "icon": "alert_hexagon",
        "word": "High risk",
        "tone": "high",
        "color": "#F97316",
        "text": "At least one weakness family is well above its alert level. Review and remediate before deploy.",
    },
    "critical": {
        "icon": "alert_octagon",
        "word": "Critical risk",
        "tone": "critical",
        "color": "#EF4444",
        "text": "High-confidence or multi-family exposure detected far past alert levels. Manual audit strongly advised.",
    },
}

CLASS_INFO: Dict[str, Dict[str, str]] = {
    "reentrancy": {
        "title": "Reentrancy",
        "plain": (
            "Funds are sent externally before internal balances are updated, allowing recursive re-entry."
        ),
        "tech": (
            "Aggregates Slither detectors reentrancy-eth and reentrancy-no-eth (SWC-107). "
            "Triggered when external call tokens co-occur with state writes lacking a mutex/CEI guard."
        ),
        "fix": "Update state first (checks-effects-interactions) or add a nonReentrant modifier.",
    },
    "access-control": {
        "title": "Access control",
        "plain": (
            "Sensitive state changes or fund transfers appear reachable without strict msg.sender checks."
        ),
        "tech": (
            "Aggregates Slither detectors suicidal, arbitrary-send, tx-origin, controlled-delegatecall, "
            "controlled-array-length, and unprotected-upgrade."
        ),
        "fix": "Guard privileged functions with explicit owner/role modifiers using msg.sender, never tx.origin.",
    },
    "unchecked-calls": {
        "title": "Unchecked calls",
        "plain": (
            "Low-level call, send, or token transfer return values appear ignored, masking failed payments."
        ),
        "tech": (
            "Aggregates Slither detectors unused-return, unchecked-lowlevel, unchecked-send, and "
            "unchecked-transfer (SWC-104)."
        ),
        "fix": "Capture boolean success from low-level calls and enforce require(success) or SafeERC20.",
    },
    "arithmetic": {
        "title": "Arithmetic precision",
        "plain": (
            "Division precedes multiplication, truncating intermediate integer precision unexpectedly."
        ),
        "tech": (
            "Maps Slither detector divide-before-multiply. Note: this training label captures "
            "precision loss, not Solidity <0.8 integer overflow/underflow."
        ),
        "fix": "Multiply before dividing or use a fixed-point arithmetic library.",
    },
    "bad-randomness": {
        "title": "Bad randomness",
        "plain": (
            "Random values depend on miner-visible block attributes such as timestamp or blockhash."
        ),
        "tech": (
            "Maps Slither detector weak-prng (SWC-120): hash/modulo expressions driven by block.timestamp, "
            "now, block.difficulty, or blockhash."
        ),
        "fix": "Use verifiable off-chain randomness (e.g., Chainlink VRF) or a commit-reveal scheme.",
    },
    "locked-ether": {
        "title": "Locked ether",
        "plain": (
            "The contract accepts Ether via payable paths but lacks a reachable withdrawal path."
        ),
        "tech": (
            "Maps Slither detector locked-ether: payable functions or fallback/receive handlers without "
            "corresponding call/send/transfer/selfdestruct."
        ),
        "fix": "Implement a guarded withdraw function or remove unnecessary payable modifiers.",
    },
    "double-spending": {
        "title": "Loop value reuse",
        "plain": (
            "msg.value or delegatecall inside a loop can credit the same Ether multiple times."
        ),
        "tech": (
            "Slither msg-value-loop and delegatecall-loop detectors; merged into 'other' during model training."
        ),
        "fix": "Track remaining value explicitly inside loops instead of reading msg.value per iteration.",
    },
    "other": {
        "title": "Other weaknesses",
        "plain": (
            "Captures less common Slither findings including uninitialized storage/state and strict balance checks."
        ),
        "tech": (
            "Aggregates constant-function-state, array-by-reference, incorrect-equality, rtlo, backdoor, "
            "constant-function-asm, uninitialized-storage/local/state, mapping-deletion, and double-spending."
        ),
        "fix": "Inspect the highlighted lines manually for uninitialized variables or strict equality traps.",
    },
}

SAMPLE_CATALOG: List[Dict[str, str]] = [
    {
        "file": "01_clean_token.sol",
        "title": "SimpleToken (ERC-20)",
        "desc": "Well-structured Solidity 0.8 token with zero-address and balance checks.",
        "expected_risk": "low",
        "expected_label": "Clean baseline",
    },
    {
        "file": "02_reentrancy_bank.sol",
        "title": "CommunityBank",
        "desc": "Classic reentrancy: external call runs before resetting user balance.",
        "expected_risk": "critical",
        "expected_label": "Reentrancy",
    },
    {
        "file": "03_unchecked_send.sol",
        "title": "TicketRefunds",
        "desc": "Ignores boolean return values on buyer.send() and treasury.call().",
        "expected_risk": "high",
        "expected_label": "Unchecked calls",
    },
    {
        "file": "04_weak_randomness_lottery.sol",
        "title": "BlockLottery",
        "desc": "Picks lottery winner from keccak256(block.timestamp, block.difficulty).",
        "expected_risk": "critical",
        "expected_label": "Bad randomness",
    },
    {
        "file": "05_tricky_safe_with_keywords.sol",
        "title": "SafeVault (Control)",
        "desc": "Uses low-level .call safely behind nonReentrant and checks-effects-interactions.",
        "expected_risk": "low",
        "expected_label": "Safe control",
    },
    {
        "file": "06_tricky_renamed_reentrancy.sol",
        "title": "Piggy (Obfuscated)",
        "desc": "Identical reentrancy bug disguised behind unusual contract/function names.",
        "expected_risk": "critical",
        "expected_label": "Renamed reentrancy",
    },
]

_SOLIDITY_TOKEN_RE = re.compile(
    r"(?P<cmt>//[^\n]*|/\*[\s\S]*?\*/)"
    r"|(?P<str>\"(?:\\.|[^\"\\])*\"|'(?:\\.|[^'\\])*')"
    r"|(?P<kw>\b(?:pragma|solidity|contract|library|interface|abstract|is|using|for|struct|enum|"
    r"event|error|modifier|function|constructor|fallback|receive|returns|return|require|assert|"
    r"revert|emit|if|else|while|do|break|continue|new|delete|import|as|from|public|external|"
    r"internal|private|view|pure|payable|memory|storage|calldata|virtual|override|immutable|constant)\b)"
    r"|(?P<type>\b(?:address|bool|string|bytes(?:\d+)?|u?int(?:\d+)?|mapping|msg|tx|block|abi|this)\b)"
    r"|(?P<num>\b0x[0-9a-fA-F]+\b|\b\d+(?:\.\d+)?(?:\s*(?:wei|gwei|ether|seconds|minutes|hours|days))?\b)"
)

_SVG_PATHS: Dict[str, str] = {
    "shield": '<path d="M12 2L4 5v6.09c0 5.05 3.41 9.76 8 10.91 4.59-1.15 8-5.86 8-10.91V5l-8-3z"/>',
    "check_circle": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M8.5 12.5l2.5 2.5 5-5.5"/>'
    ),
    "alert_triangle": (
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/>'
        '<line x1="12" y1="17" x2="12.01" y2="17"/>'
    ),
    "alert_hexagon": (
        '<path d="M10.29 2.86L3.82 6.6a2 2 0 0 0-1 1.73v7.34a2 2 0 0 0 1 1.73l6.47 3.74a2 2 0 0 0 2 0l6.47-3.74a2 2 0 0 0 1-1.73V8.33a2 2 0 0 0-1-1.73l-6.47-3.74a2 2 0 0 0-2 0z"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/>'
        '<line x1="12" y1="16" x2="12.01" y2="16"/>'
    ),
    "alert_octagon": (
        '<polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/>'
        '<line x1="12" y1="16" x2="12.01" y2="16"/>'
    ),
    "info": (
        '<circle cx="12" cy="12" r="9"/>'
        '<line x1="12" y1="16" x2="12" y2="12"/>'
        '<line x1="12" y1="8" x2="12.01" y2="8"/>'
    ),
    "code": (
        '<polyline points="16 18 22 12 16 6"/>'
        '<polyline points="8 6 2 12 8 18"/>'
    ),
    "search": (
        '<circle cx="11" cy="11" r="7"/>'
        '<line x1="21" y1="21" x2="16.65" y2="16.65"/>'
    ),
}


class UploadTooLarge(ValueError):
    """Raised when an uploaded Solidity file exceeds the configured byte limit."""


def read_upload(upload, max_mb: float = MAX_UPLOAD_MB) -> str:
    """Decode uploaded file bytes to UTF-8 text while enforcing size limits."""
    data = upload.getvalue()
    if len(data) > max_mb * 1024 * 1024:
        raise UploadTooLarge(f"The file exceeds the {max_mb:g} MB upload limit.")
    return data.decode("utf-8", errors="replace")


def style_block() -> str:
    """Return centralized stylesheet (backward-compatible wrapper)."""
    return get_css()


def class_title(c: str) -> str:
    """Return human-readable label for a model weakness class."""
    return CLASS_INFO.get(c, {"title": c})["title"]


def risk_to_color(level: str) -> str:
    """Map a risk tier name (low/medium/high/critical) to its semantic hex colour."""
    key = str(level).strip().lower()
    return RISK_COLORS.get(key, RISK_COLORS["low"])


def display_risk_tier(result: Dict) -> str:
    """Thin UI adapter deriving the 4-tier display badge without mutating ``src/`` output.

    ``src/predict.py`` emits ``low``, ``medium``, or ``high``. When ``risk_level``
    is ``high`` and either multiple families pass their high cutoff or peak
    flagged probability reaches 85%, display as ``critical`` for triage clarity.
    """
    base = str(result.get("risk_level", "low")).lower()
    if base != "high":
        return base if base in RISK_COLORS else "low"
    probs = result.get("probabilities", {})
    cutoffs = result.get("high_cutoffs", {})
    flags = result.get("flags", {})
    n_high = sum(1 for c, hc in cutoffs.items() if probs.get(c, 0.0) >= hc)
    peak_flagged = max((probs.get(c, 0.0) for c, fl in flags.items() if fl), default=0.0)
    if n_high >= 2 or peak_flagged >= 0.85:
        return "critical"
    return "high"


def icon_svg(name: str, size: int = 18, label: Optional[str] = None) -> str:
    """Render an inline stroke SVG icon with optional accessibility label."""
    body = _SVG_PATHS.get(name, _SVG_PATHS["shield"])
    aria = f'role="img" aria-label="{html.escape(label)}"' if label else 'aria-hidden="true"'
    return (
        f'<svg class="muhafiz-svg" xmlns="http://www.w3.org/2000/svg" width="{int(size)}" '
        f'height="{int(size)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" {aria}>{body}</svg>'
    )


def hero_header(model_version: str, active_model: str, runtime_status: str) -> str:
    """Build the top security operations console header bar."""
    return (
        '<header class="muhafiz-hero">'
        '<div class="muhafiz-hero-left">'
        f'<div class="muhafiz-logo-mark">{icon_svg("shield", 22, "Muhafiz.sol Shield")}</div>'
        '<div>'
        '<div class="muhafiz-eyebrow">AI2002 SEMESTER PROJECT &middot; GROUP 39 &middot; SOLIDITY TRIAGE</div>'
        '<h1 class="muhafiz-hero-title">Muhafiz.sol</h1>'
        '<p class="muhafiz-hero-tag">'
        'First-pass neural vulnerability screening, line occlusion localization, and clone retrieval.'
        '</p></div></div>'
        '<div class="muhafiz-hero-right">'
        f'<span class="muhafiz-pill muhafiz-pill-accent"><span class="muhafiz-dot"></span>'
        f'{html.escape(model_version)}</span>'
        f'<span class="muhafiz-pill">{html.escape(active_model)}</span>'
        f'<span class="muhafiz-pill">{html.escape(runtime_status)}</span>'
        '</div></header>'
    )


def onboarding_strip() -> str:
    """Render a 3-step first-run strip so the initial screen never feels bare."""
    steps = [
        ("1", "Load Solidity source", "Pick one of the curated benchmark contracts, paste code, or drop a .sol file."),
        ("2", "Run multi-label triage", "TF-IDF 1-3-gram scoring runs all 7 Slither weakness families in under 200 ms."),
        ("3", "Inspect lines & neighbours", "Two-stage occlusion highlights risky lines while SVD cosine retrieval finds precedents."),
    ]
    cards = "".join(
        f'<div class="muhafiz-step-card">'
        f'<div class="muhafiz-step-num">{n}</div>'
        f'<div class="muhafiz-step-title">{html.escape(t)}</div>'
        f'<p class="muhafiz-step-body">{html.escape(b)}</p></div>'
        for n, t, b in steps
    )
    return (
        '<section class="muhafiz-onboard" aria-label="How Muhafiz.sol works">'
        '<div class="muhafiz-onboard-head">How first-pass triage works — select a sample below or paste Solidity to begin</div>'
        f'<div class="muhafiz-steps-grid">{cards}</div></section>'
    )


def sample_card_html(item: Dict[str, str], active: bool = False) -> str:
    """Render metadata card for a curated Solidity sample contract."""
    risk = item.get("expected_risk", "low")
    active_cls = " muhafiz-active" if active else ""
    icon_name = RISK_STYLE.get(risk, RISK_STYLE["low"])["icon"]
    return (
        f'<div class="muhafiz-sample-card{active_cls}">'
        '<div class="muhafiz-sample-top">'
        f'<span class="muhafiz-sample-name" title="{html.escape(item["file"])}">{html.escape(item["title"])}</span>'
        f'<span class="muhafiz-chip muhafiz-chip-{html.escape(risk)}">'
        f'{icon_svg(icon_name, 12)}{html.escape(item["expected_label"])}</span>'
        '</div>'
        f'<p class="muhafiz-sample-desc">{html.escape(item["desc"])}</p>'
        '</div>'
    )


def editor_meta_bar(source: str, source_name: str, input_mode: str, max_chars: int) -> str:
    """Display live line, character, and input-source status badges under the editor."""
    text = source or ""
    n_chars = len(text)
    n_lines = len(text.splitlines()) if text else 0
    mode_txt = "Upload stream" if input_mode == "upload" else "Editor buffer"
    return (
        '<div class="muhafiz-meta-bar">'
        f'<span class="muhafiz-chip">{html.escape(mode_txt)}: {html.escape(source_name)}</span>'
        f'<span class="muhafiz-chip">{n_lines:,} lines</span>'
        f'<span class="muhafiz-chip">{n_chars:,} / {max_chars:,} chars</span>'
        '</div>'
    )


def risk_badge(level: str, extra_note: str = "") -> str:
    """Render WCAG AA compliant risk badge combining colour, icon shape, and text."""
    tier = level.lower() if level.lower() in RISK_STYLE else "low"
    s = RISK_STYLE[tier]
    note_html = f" {html.escape(extra_note)}" if extra_note else ""
    return (
        f'<div class="muhafiz-badge muhafiz-tone-{s["tone"]}" role="status">'
        f'{icon_svg(s["icon"], 26, s["word"])}'
        '<div>'
        f'<div class="muhafiz-badge-title">{html.escape(s["word"])}</div>'
        f'<div class="muhafiz-badge-text">{html.escape(s["text"])}{note_html}</div>'
        '</div></div>'
    )


def radial_gauge_svg(score: float, tier: str, caption: str = "Peak family score") -> str:
    """Pure-SVG radial arc gauge depicting peak weakness score in the summary row."""
    pct = max(0.0, min(1.0, float(score)))
    color = risk_to_color(tier)
    radius = 42.0
    circ = 2.0 * 3.14159265 * radius
    dash = circ * pct
    gap = circ - dash
    return (
        '<div class="muhafiz-kpi-box" role="img" '
        f'aria-label="{html.escape(caption)}: {pct:.0%}">'
        '<svg width="112" height="92" viewBox="0 0 112 96" aria-hidden="true">'
        '<circle cx="56" cy="52" r="42" fill="none" stroke="rgba(148,163,184,0.22)" stroke-width="10"/>'
        f'<circle cx="56" cy="52" r="42" fill="none" stroke="{color}" stroke-width="10" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.1f} {gap:.1f}" '
        'transform="rotate(-90 56 52)"/>'
        f'<text x="56" y="56" text-anchor="middle" fill="currentColor" '
        'font-family="JetBrains Mono, monospace" font-size="18" font-weight="700">'
        f'{pct:.0%}</text></svg>'
        f'<div class="muhafiz-kpi-label">{html.escape(caption)}</div>'
        '</div>'
    )


def kpi_flagged_box(n_flagged: int, total_families: int, latency_ms: float, model_name: str) -> str:
    """Render flagged-family counter KPI card for the top summary row."""
    return (
        '<div class="muhafiz-kpi-box">'
        f'<div class="muhafiz-kpi-num">{int(n_flagged)} / {int(total_families)}</div>'
        '<div class="muhafiz-kpi-label">Families Flagged</div>'
        f'<div class="muhafiz-kpi-sub">{latency_ms:.0f} ms &middot; {html.escape(model_name)}</div>'
        '</div>'
    )


def weakness_family_card_html(
    class_key: str,
    prob: float,
    threshold: float,
    flagged: bool,
    band_text: str = "",
) -> str:
    """Render one sorted weakness family card with bar, threshold tick, and description."""
    info = CLASS_INFO.get(class_key, {"title": class_key, "plain": ""})
    name = html.escape(info["title"])
    plain = html.escape(info.get("plain", ""))
    delta = prob - threshold
    margin_txt = f"{delta:+.0%} vs {threshold:.0%} alert"
    chip = (
        f'<span class="muhafiz-chip muhafiz-chip-critical">{icon_svg("alert_octagon", 12)}Flagged</span>'
        if flagged
        else '<span class="muhafiz-chip">Below alert</span>'
    )
    band_badge = (
        f'<span class="muhafiz-chip">{html.escape(band_text)}</span>' if band_text else ""
    )
    card_cls = "muhafiz-family-card muhafiz-flag-card" if flagged else "muhafiz-family-card"
    fill_cls = "muhafiz-fill muhafiz-fill-flagged" if flagged else "muhafiz-fill"
    return (
        f'<div class="{card_cls}" role="group" aria-label="{name}: {prob:.1%}">'
        '<div class="muhafiz-family-head">'
        f'<span class="muhafiz-family-name">{name}</span>'
        f'<span class="muhafiz-family-stats">{band_badge}<span>{html.escape(margin_txt)}</span>'
        f'<strong>{prob:.1%}</strong>{chip}</span>'
        '</div>'
        '<div class="muhafiz-track">'
        f'<div class="{fill_cls}" style="width:{min(100.0, max(0.0, prob * 100)):.1f}%"></div>'
        f'<div class="muhafiz-tick" style="left:calc({min(100.0, max(0.0, threshold * 100)):.1f}% - 1px)" '
        f'title="Decision threshold: {threshold:.1%}"></div>'
        '</div>'
        f'<p class="muhafiz-family-desc">{plain}</p>'
        '</div>'
    )


def probability_bars(result: Dict, order: Optional[List[str]] = None) -> str:
    """Render sorted horizontal probability cards (retained API for components & tests)."""
    probs, thr, flags = result["probabilities"], result["thresholds"], result["flags"]
    order = order or sorted(probs, key=lambda c: -probs[c])
    cards = [weakness_family_card_html(c, probs[c], thr[c], flags[c]) for c in order]
    return '<div class="muhafiz-bars">' + "".join(cards) + "</div>"


def build_altair_probability_chart(result: Dict, light_mode: bool = False):
    """Build a transparent-background Altair horizontal bar chart with threshold ticks."""
    import altair as alt
    import pandas as pd

    probs = result["probabilities"]
    thr = result["thresholds"]
    flags = result["flags"]
    order = sorted(probs, key=lambda c: -probs[c])

    rows = [
        {
            "family": class_title(c),
            "probability": round(probs[c] * 100.0, 1),
            "threshold": round(thr[c] * 100.0, 1),
            "status": "Flagged" if flags[c] else "Below alert",
            "color": RISK_COLORS["critical"] if flags[c] else ("#0284C7" if light_mode else "#38BDF8"),
        }
        for c in order
    ]
    df = pd.DataFrame(rows)
    text_color = "#0F172A" if light_mode else "#E2E8F0"
    grid_color = "rgba(15, 23, 42, 0.10)" if light_mode else "rgba(148, 163, 184, 0.16)"
    thresh_color = "#334155" if light_mode else "#F8FAFC"

    y_enc = alt.Y("family:N", sort=[r["family"] for r in rows], title=None)
    bars = (
        alt.Chart(df)
        .mark_bar(cornerRadiusEnd=6, height=18)
        .encode(
            x=alt.X(
                "probability:Q",
                scale=alt.Scale(domain=[0, 105]),
                title="Predicted probability (%)",
            ),
            y=y_enc,
            color=alt.Color("color:N", scale=None, legend=None),
            tooltip=[
                alt.Tooltip("family:N", title="Family"),
                alt.Tooltip("probability:Q", title="Score (%)", format=".1f"),
                alt.Tooltip("threshold:Q", title="Alert threshold (%)", format=".1f"),
                alt.Tooltip("status:N", title="Status"),
            ],
        )
    )
    labels = (
        alt.Chart(df)
        .mark_text(align="left", dx=6, font="JetBrains Mono, monospace", fontSize=11, color=text_color)
        .encode(
            x=alt.X("probability:Q"),
            y=y_enc,
            text=alt.Text("probability:Q", format=".1f"),
        )
    )
    ticks = (
        alt.Chart(df)
        .mark_tick(color=thresh_color, thickness=2.5, size=24, strokeDash=[3, 2])
        .encode(x="threshold:Q", y=y_enc)
    )
    return (
        (bars + labels + ticks)
        .properties(height=280, background="transparent")
        .configure_view(stroke=None, fill="transparent")
        .configure_axis(
            labelColor=text_color,
            titleColor=text_color,
            gridColor=grid_color,
            domainColor=grid_color,
            labelFont="Inter, sans-serif",
            titleFont="Inter, sans-serif",
            labelFontSize=12,
        )
    )


def build_plotly_probability_chart(result: Dict, light_mode: bool = False):
    """Build a transparent-background Plotly horizontal bar chart with threshold markers."""
    import plotly.graph_objects as go

    probs = result["probabilities"]
    thr = result["thresholds"]
    flags = result["flags"]
    order = sorted(probs, key=lambda c: probs[c])

    labels = [class_title(c) for c in order]
    values = [probs[c] * 100.0 for c in order]
    thresholds = [thr[c] * 100.0 for c in order]
    bar_colors = [RISK_COLORS["critical"] if flags[c] else "#38BDF8" for c in order]

    text_color = "#0F172A" if light_mode else "#E2E8F0"
    grid_color = "rgba(15, 23, 42, 0.10)" if light_mode else "rgba(148, 163, 184, 0.16)"
    thresh_color = "#475569" if light_mode else "#F8FAFC"

    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            y=labels,
            x=values,
            orientation="h",
            marker=dict(color=bar_colors, line=dict(width=0)),
            text=[f"{v:.1f}%" for v in values],
            textposition="outside",
            textfont=dict(color=text_color, size=12, family="JetBrains Mono, monospace"),
            hovertemplate="%{y}<br>Score: %{x:.1f}%<extra></extra>",
            name="Model score",
        )
    )
    fig.add_trace(
        go.Scatter(
            y=labels,
            x=thresholds,
            mode="markers",
            marker=dict(symbol="line-ns-open", size=18, line=dict(width=2.5, color=thresh_color)),
            hovertemplate="%{y}<br>Alert threshold: %{x:.1f}%<extra></extra>",
            name="Decision threshold",
        )
    )
    for y_idx, t_val in enumerate(thresholds):
        fig.add_shape(
            type="line",
            x0=t_val,
            x1=t_val,
            y0=y_idx - 0.36,
            y1=y_idx + 0.36,
            line=dict(color=thresh_color, width=2, dash="dash"),
        )

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=12, r=42, t=28, b=28),
        height=320,
        font=dict(color=text_color, family="Inter, sans-serif", size=12),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0),
        xaxis=dict(
            range=[0, 112],
            title="Predicted probability (%)",
            gridcolor=grid_color,
            zeroline=False,
            ticksuffix="%",
        ),
        yaxis=dict(gridcolor="rgba(0,0,0,0)", automargin=True),
        bargap=0.32,
    )
    return fig


def highlight_solidity_line(raw_line: str) -> str:
    """Syntax-highlight a single Solidity source line with strict HTML escaping."""
    if not raw_line:
        return "&nbsp;"
    out: List[str] = []
    pos = 0
    for m in _SOLIDITY_TOKEN_RE.finditer(raw_line):
        if m.start() > pos:
            out.append(html.escape(raw_line[pos:m.start()]))
        kind = m.lastgroup or "plain"
        out.append(f'<span class="muhafiz-tok-{kind}">{html.escape(m.group(0))}</span>')
        pos = m.end()
    if pos < len(raw_line):
        out.append(html.escape(raw_line[pos:]))
    return "".join(out) or "&nbsp;"


def code_viewer(
    source: str,
    highlights: Dict[int, float],
    max_lines: int = 2500,
    family_name: str = "",
) -> str:
    """Render syntax-highlighted, line-numbered Solidity with escaped code and occlusion markers."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ranked = {ln: i + 1 for i, ln in enumerate(sorted(highlights, key=lambda k: -highlights[k]))}
    show = range(len(lines))
    note = ""
    if len(lines) > max_lines:
        keep = set()
        for ln in highlights or [1]:
            keep.update(range(max(0, ln - 40), min(len(lines), ln + 40)))
        show = sorted(keep)
        note = (
            f'<div class="muhafiz-code-head">Long file ({len(lines):,} lines): '
            'displaying windows around highlighted lines.</div>'
        )
    out: List[str] = []
    prev = -1
    fam_label = html.escape(family_name or "Selected weakness")
    for i in show:
        if prev != -1 and i != prev + 1:
            out.append('<div class="muhafiz-line"><span class="muhafiz-ln">...</span>'
                       '<span class="muhafiz-src muhafiz-tok-cmt">// skipped unchanged lines</span></div>')
        prev = i
        ln = i + 1
        highlighted_html = highlight_solidity_line(lines[i])
        if ln in ranked:
            drop = highlights[ln]
            cls = "muhafiz-line muhafiz-hl-critical" if drop >= 0.25 else "muhafiz-line muhafiz-hl"
            tip = html.escape(f"{family_name or 'Score'} drop if line {ln} removed: -{drop:.3f}")
            badge = (
                f'<span class="muhafiz-line-pill" title="{tip}">'
                f'#{ranked[ln]} &middot; {fam_label} -{drop:.3f}</span>'
            )
        else:
            cls = "muhafiz-line"
            badge = ""
        out.append(
            f'<div class="{cls}"><span class="muhafiz-ln">{ln}</span>'
            f'<span class="muhafiz-src">{badge}{highlighted_html}</span></div>'
        )
    header = (
        f'<div class="muhafiz-code-head"><span>{len(lines):,} lines &middot; Solidity source</span>'
        f'<span>{len(ranked)} highlighted line(s)</span></div>'
    )
    return (
        f'<div class="muhafiz-code-wrap">{note}{header}'
        '<div class="muhafiz-code" role="region" tabindex="0" '
        f'aria-label="Solidity source code with highlighted lines">{"".join(out)}</div></div>'
    )


def editor_gutter_preview(source: str, max_lines: int = 300) -> str:
    """Render a compact line-numbered Solidity preview for verification of pasted code."""
    if not source.strip():
        return empty_state("code", "Paste or load Solidity source above to preview line numbers.")
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")[:max_lines]
    rows = [
        f'<div class="muhafiz-line"><span class="muhafiz-ln">{idx}</span>'
        f'<span class="muhafiz-src">{highlight_solidity_line(txt)}</span></div>'
        for idx, txt in enumerate(lines, start=1)
    ]
    return f'<div class="muhafiz-editor-preview">{"".join(rows)}</div>'


def similar_card_html(item: Dict) -> str:
    """Render an escaped card for one nearest training contract neighbour."""
    name = html.escape(str(item.get("contract_name", "Unknown")))
    sim = max(0.0, min(1.0, float(item.get("similarity", 0.0))))
    labels = item.get("labels", []) or []
    chips = "".join(
        f'<span class="muhafiz-chip">{html.escape(class_title(lbl))}</span>' for lbl in labels
    ) or '<span class="muhafiz-chip">Clean / No flags</span>'
    raw_url = str(item.get("etherscan_url", ""))
    safe_url = html.escape(raw_url) if raw_url.startswith(("https://", "http://")) else "#"
    return (
        '<div class="muhafiz-sim-card">'
        f'<div class="muhafiz-sim-title">{name}</div>'
        f'<div class="muhafiz-family-stats"><span>Cosine similarity</span><strong>{sim:.1%}</strong></div>'
        '<div class="muhafiz-sim-bar-track">'
        f'<div class="muhafiz-sim-bar-fill" style="width:{sim * 100:.1f}%"></div></div>'
        f'<div class="muhafiz-chip-row">{chips}</div>'
        f'<a class="muhafiz-btn-link" href="{safe_url}" target="_blank" rel="noopener noreferrer">'
        'Inspect on Etherscan</a>'
        '</div>'
    )


def sidebar_legend_html() -> str:
    """Render compact semantic risk colour + icon legend for the sidebar."""
    rows = [
        ("low", "No class at alert level"),
        ("medium", ">= 1 class at alert"),
        ("high", "Well above alert"),
        ("critical", ">= 85% or multi-high"),
    ]
    items = []
    for key, rule in rows:
        s = RISK_STYLE[key]
        items.append(
            f'<div class="muhafiz-legend-row">'
            f'<span class="muhafiz-legend-left" style="color:{s["color"]}">'
            f'{icon_svg(s["icon"], 14)}{html.escape(s["word"].replace(" risk", ""))}</span>'
            f'<span class="muhafiz-legend-rule">{html.escape(rule)}</span></div>'
        )
    return "".join(items)


def status_line(text: str) -> str:
    """Short success banner shown once results are ready."""
    return (
        '<div class="muhafiz-status-banner" role="status">'
        f'{icon_svg("check_circle", 18)}<span>{html.escape(text)}</span></div>'
    )


def empty_state(icon: str, text: str) -> str:
    """Consistent accessible empty-state card."""
    return (
        '<div class="muhafiz-empty-state">'
        f'{icon_svg(icon, 28)}<p style="margin:0;font-size:13px;">{html.escape(text)}</p></div>'
    )


def error_state(title: str, detail: str, hint: str) -> str:
    """Friendly, specific error state card with explicit recovery guidance."""
    return (
        '<div class="muhafiz-error-box" role="alert">'
        f'{icon_svg("alert_octagon", 22, "Error")}'
        '<div>'
        f'<div class="muhafiz-error-title">{html.escape(title)}</div>'
        f'<p class="muhafiz-error-body">{html.escape(detail)} <b>Next:</b> {html.escape(hint)}</p>'
        '</div></div>'
    )


def report_markdown(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    """Build downloadable Markdown audit triage report with timestamp and disclaimer."""
    tier = display_risk_tier(result)
    s = RISK_STYLE[tier]
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Muhafiz.sol Scan Report",
        "",
        f"- File: {source_name}",
        f"- Timestamp: {ts_utc}",
        f"- Model: {result['model']}",
        f"- Overall tier: **{s['word']}** - {s['text']}",
        "",
        "## Weakness families",
        "",
        "| Family | Probability | Alert threshold | Flagged |",
        "|---|---|---|---|",
    ]
    for c in sorted(result["probabilities"], key=lambda k: -result["probabilities"][k]):
        lines.append(
            f"| {class_title(c)} | {result['probabilities'][c]:.1%} | "
            f"{result['thresholds'][c]:.1%} | {'yes' if result['flags'][c] else 'no'} |"
        )
    lines += ["", "## Most influential lines", ""]
    for c, items in explanation.get("lines", {}).items():
        if result["flags"].get(c) and items:
            lines.append(f"**{class_title(c)}**")
            lines += [f"- line {it['line']} (score drop {it['score']:.3f}): `{it['text']}`" for it in items]
            lines.append("")
    if similar:
        lines += ["## Similar known contracts (training pool)", ""]
        lines += [
            f"- {s_['contract_name']} ({s_['address']}), similarity {s_['similarity']:.2f}, "
            f"labels: {', '.join(s_['labels'])}"
            for s_ in similar
        ]
    lines += ["", "---", DISCLAIMER]
    return "\n".join(lines)


def report_json(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    """Serialize scan output, timestamp, and disclaimer to formatted JSON."""
    payload = {
        "file": source_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "display_risk_tier": display_risk_tier(result),
        "result": result,
        "explanation": explanation,
        "similar": similar,
        "disclaimer": DISCLAIMER,
    }
    return json.dumps(payload, indent=2)
