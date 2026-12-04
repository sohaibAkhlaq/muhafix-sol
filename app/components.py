"""Pure HTML/SVG builders and small UI adapters for Muhafiz.sol.

Rules followed by every builder in this module:
* Every dynamic value (contract code, file names, model output, retrieval
  metadata) passes through ``esc`` before it is interpolated.
* Status colour comes from exactly one function, ``risk_colour``. Components
  never hard-code hex values; CSS classes resolve theme tokens from
  ``app/styles.py``.
* Every percentage shown to the user is produced by ``fmt_pct`` (one decimal
  and a % sign), and every threshold margin by ``fmt_margin``.
"""

from __future__ import annotations

import html
import json
import re
from datetime import datetime, timezone
from typing import Dict, List, Optional

from app.styles import STATUS_HEX, get_css  # noqa: F401  (get_css re-exported for app.py)

MAX_UPLOAD_MB = 2
MIN_SHOWN_DROP = 0.01

DISCLAIMER = (
    "Muhafiz.sol is a student research tool and a fast first-pass triage aid. "
    "It does not replace a professional security audit, never certifies that a "
    "contract is safe, and is not affiliated with or approved by PVARA or any regulator."
)

RISK_LEVELS = ("low", "medium", "high", "critical")

RISK_STYLE: Dict[str, Dict[str, str]] = {
    "low": {
        "icon": "check_circle",
        "word": "Low risk",
        "text": "No weakness family crossed its alert threshold. This is not a safety guarantee.",
    },
    "medium": {
        "icon": "alert_triangle",
        "word": "Medium risk",
        "text": "At least one weakness family crossed its alert threshold. Inspect the highlighted lines.",
    },
    "high": {
        "icon": "alert_hexagon",
        "word": "High risk",
        "text": "At least one family is well above its alert threshold. Review and fix before deployment.",
    },
    "critical": {
        "icon": "alert_octagon",
        "word": "Critical risk",
        "text": "Very high scores or several families far past their alert thresholds. A manual audit is strongly advised.",
    },
}

CLASS_INFO: Dict[str, Dict[str, str]] = {
    "reentrancy": {
        "title": "Reentrancy",
        "plain": "Funds are sent out before internal balances are updated, so the receiver can call back in and withdraw again.",
        "tech": (
            "Aggregates Slither detectors reentrancy-eth and reentrancy-no-eth (SWC-107). "
            "Triggered when external call tokens co-occur with state writes lacking a mutex/CEI guard."
        ),
        "fix": "Update state first (checks-effects-interactions) or add a nonReentrant modifier.",
    },
    "access-control": {
        "title": "Access control",
        "plain": "Sensitive state changes or fund transfers appear reachable without strict msg.sender checks.",
        "tech": (
            "Aggregates Slither detectors suicidal, arbitrary-send, tx-origin, controlled-delegatecall, "
            "controlled-array-length, and unprotected-upgrade."
        ),
        "fix": "Guard privileged functions with explicit owner/role modifiers using msg.sender, never tx.origin.",
    },
    "unchecked-calls": {
        "title": "Unchecked calls",
        "plain": "Return values of low-level call, send or token transfer appear ignored, which hides failed payments.",
        "tech": (
            "Aggregates Slither detectors unused-return, unchecked-lowlevel, unchecked-send, and "
            "unchecked-transfer (SWC-104)."
        ),
        "fix": "Capture boolean success from low-level calls and enforce require(success) or SafeERC20.",
    },
    "arithmetic": {
        "title": "Arithmetic precision",
        "plain": "Division happens before multiplication, so integer precision is lost in the intermediate result.",
        "tech": (
            "Maps Slither detector divide-before-multiply. Note: this training label captures "
            "precision loss, not Solidity <0.8 integer overflow/underflow."
        ),
        "fix": "Multiply before dividing or use a fixed-point arithmetic library.",
    },
    "bad-randomness": {
        "title": "Bad randomness",
        "plain": "Random values depend on block attributes such as timestamp or blockhash, which miners can see or influence.",
        "tech": (
            "Maps Slither detector weak-prng (SWC-120): hash/modulo expressions driven by block.timestamp, "
            "now, block.difficulty, or blockhash."
        ),
        "fix": "Use verifiable off-chain randomness (e.g., Chainlink VRF) or a commit-reveal scheme.",
    },
    "locked-ether": {
        "title": "Locked ether",
        "plain": "The contract accepts Ether through payable paths but has no reachable way to withdraw it.",
        "tech": (
            "Maps Slither detector locked-ether: payable functions or fallback/receive handlers without "
            "corresponding call/send/transfer/selfdestruct."
        ),
        "fix": "Implement a guarded withdraw function or remove unnecessary payable modifiers.",
    },
    "double-spending": {
        "title": "Loop value reuse",
        "plain": "msg.value or delegatecall inside a loop can credit the same Ether more than once.",
        "tech": "Slither msg-value-loop and delegatecall-loop detectors; merged into 'other' during model training.",
        "fix": "Track remaining value explicitly inside loops instead of reading msg.value per iteration.",
    },
    "other": {
        "title": "Other weaknesses",
        "plain": "Less common Slither findings, including uninitialised storage or state and strict balance equality checks.",
        "tech": (
            "Aggregates constant-function-state, array-by-reference, incorrect-equality, rtlo, backdoor, "
            "constant-function-asm, uninitialized-storage/local/state, mapping-deletion, and double-spending."
        ),
        "fix": "Inspect the highlighted lines manually for uninitialized variables or strict equality traps.",
    },
}

SAMPLE_CATALOG: List[Dict[str, str]] = [
    {"file": "01_clean_token.sol", "title": "SimpleToken (ERC-20)",
     "desc": "Well-structured Solidity 0.8 token with zero-address and balance checks.",
     "expected_risk": "low", "expected_label": "Clean baseline"},
    {"file": "02_reentrancy_bank.sol", "title": "CommunityBank",
     "desc": "Classic reentrancy: external call runs before resetting user balance.",
     "expected_risk": "critical", "expected_label": "Reentrancy"},
    {"file": "03_unchecked_send.sol", "title": "TicketRefunds",
     "desc": "Ignores boolean return values on buyer.send() and treasury.call().",
     "expected_risk": "high", "expected_label": "Unchecked calls"},
    {"file": "04_weak_randomness_lottery.sol", "title": "BlockLottery",
     "desc": "Picks lottery winner from keccak256(block.timestamp, block.difficulty).",
     "expected_risk": "critical", "expected_label": "Bad randomness"},
    {"file": "05_tricky_safe_with_keywords.sol", "title": "SafeVault (Control)",
     "desc": "Uses low-level .call safely behind nonReentrant and checks-effects-interactions.",
     "expected_risk": "low", "expected_label": "Safe control"},
    {"file": "06_tricky_renamed_reentrancy.sol", "title": "Piggy (Obfuscated)",
     "desc": "Identical reentrancy bug disguised behind unusual contract/function names.",
     "expected_risk": "critical", "expected_label": "Renamed reentrancy"},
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
    "check_circle": '<circle cx="12" cy="12" r="9"/><path d="M8.5 12.5l2.5 2.5 5-5.5"/>',
    "alert_triangle": (
        '<path d="M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z"/>'
        '<line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/>'
    ),
    "alert_hexagon": (
        '<path d="M10.29 2.86L3.82 6.6a2 2 0 0 0-1 1.73v7.34a2 2 0 0 0 1 1.73l6.47 3.74a2 2 0 0 0 2 0'
        'l6.47-3.74a2 2 0 0 0 1-1.73V8.33a2 2 0 0 0-1-1.73l-6.47-3.74a2 2 0 0 0-2 0z"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>'
    ),
    "alert_octagon": (
        '<polygon points="7.86 2 16.14 2 22 7.86 22 16.14 16.14 22 7.86 22 2 16.14 2 7.86 7.86 2"/>'
        '<line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/>'
    ),
    "minus_circle": '<circle cx="12" cy="12" r="9"/><line x1="8" y1="12" x2="16" y2="12"/>',
    "info": (
        '<circle cx="12" cy="12" r="9"/><line x1="12" y1="16" x2="12" y2="12"/>'
        '<line x1="12" y1="8" x2="12.01" y2="8"/>'
    ),
    "code": '<polyline points="16 18 22 12 16 6"/><polyline points="8 6 2 12 8 18"/>',
    "upload": (
        '<path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4"/><polyline points="17 8 12 3 7 8"/>'
        '<line x1="12" y1="3" x2="12" y2="15"/>'
    ),
    "activity": '<polyline points="22 12 18 12 15 21 9 3 6 12 2 12"/>',
    "search": '<circle cx="11" cy="11" r="7"/><line x1="21" y1="21" x2="16.65" y2="16.65"/>',
}


# --------------------------------------------------------------------------- #
# Primitives: escaping, number formatting, colour
# --------------------------------------------------------------------------- #
def esc(value) -> str:
    """HTML-escape any value (quotes included) for safe interpolation."""
    return html.escape("" if value is None else str(value), quote=True)


def fmt_pct(p) -> str:
    """Format a 0-1 score as a percentage with one decimal and a % sign ("56.8%").

    Values are clamped to [0, 1]; None or NaN become an en dash.
    """
    try:
        x = float(p)
    except (TypeError, ValueError):
        return "\u2013"
    if x != x:  # NaN
        return "\u2013"
    return f"{min(1.0, max(0.0, x)) * 100:.1f}%"


def fmt_margin(prob: float, threshold: float) -> str:
    """Describe score minus threshold in percentage points, in words.

    Returns e.g. "72.0 above", "24.7 below" or "at alert" (the card labels the
    column "Margin (pts)"). Using
    one decimal avoids the old "+0%" display for a flagged 9.6% vs 9.0% case.
    """
    delta = round((float(prob) - float(threshold)) * 100.0, 1)
    if delta > 0:
        return f"{delta:.1f} above"
    if delta < 0:
        return f"{-delta:.1f} below"
    return "at alert"


def risk_colour(level: str) -> str:
    """Single source of truth: status name -> strong hex colour.

    Accepts the risk tiers ``low | medium | high | critical`` plus the UI
    statuses ``neutral`` (below alert), ``accent`` and ``threshold``. Unknown
    values map to ``neutral`` so an unexpected tier is never shown as "safe".
    The hex values come from ``app.styles.STATUS_HEX`` and keep >= 3:1 contrast
    on both theme surfaces, so they are valid in SVG and Plotly.
    """
    key = str(level).strip().lower()
    return STATUS_HEX.get(key, STATUS_HEX["neutral"])


risk_to_color = risk_colour  # backward-compatible alias


def family_status(flagged: bool) -> str:
    """Status key for a weakness family: flagged -> critical, else neutral."""
    return "critical" if flagged else "neutral"


def class_title(c: str) -> str:
    """Return human-readable label for a model weakness class."""
    return CLASS_INFO.get(c, {"title": c})["title"]


def display_risk_tier(result: Dict) -> str:
    """Thin UI adapter deriving the 4-tier display badge without mutating ``src/`` output.

    ``src/predict.py`` emits ``low``, ``medium``, or ``high``. When ``risk_level``
    is ``high`` and either multiple families pass their high cutoff or peak
    flagged probability reaches 85%, display as ``critical`` for triage clarity.
    """
    base = str(result.get("risk_level", "low")).lower()
    if base != "high":
        return base if base in RISK_LEVELS else "low"
    probs = result.get("probabilities", {})
    cutoffs = result.get("high_cutoffs", {})
    flags = result.get("flags", {})
    n_high = sum(1 for c, hc in cutoffs.items() if probs.get(c, 0.0) >= hc)
    peak_flagged = max((probs.get(c, 0.0) for c, fl in flags.items() if fl), default=0.0)
    if n_high >= 2 or peak_flagged >= 0.85:
        return "critical"
    return "high"


class UploadTooLarge(ValueError):
    """Raised when an uploaded Solidity file exceeds the configured byte limit."""


def read_upload(upload, max_mb: float = MAX_UPLOAD_MB) -> str:
    """Decode uploaded file bytes to UTF-8 text while enforcing size limits."""
    data = upload.getvalue()
    if len(data) > max_mb * 1024 * 1024:
        raise UploadTooLarge(f"The file exceeds the {max_mb:g} MB upload limit.")
    return data.decode("utf-8", errors="replace")


# --------------------------------------------------------------------------- #
# Small building blocks
# --------------------------------------------------------------------------- #
def icon_svg(name: str, size: int = 18, label: Optional[str] = None) -> str:
    """Inline stroke SVG icon; decorative unless a label is given."""
    body = _SVG_PATHS.get(name, _SVG_PATHS["shield"])
    aria = f'role="img" aria-label="{esc(label)}"' if label else 'aria-hidden="true" focusable="false"'
    return (
        f'<svg class="muhafiz-svg" xmlns="http://www.w3.org/2000/svg" width="{int(size)}" '
        f'height="{int(size)}" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
        f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round" {aria}>{body}</svg>'
    )


def status_chip(flagged: bool) -> str:
    """Flagged / Below alert pill: colour + icon shape + text, never colour alone."""
    if flagged:
        return f'<span class="muhafiz-chip muhafiz-chip-critical">{icon_svg("alert_octagon", 14)}Flagged</span>'
    return f'<span class="muhafiz-chip muhafiz-chip-neutral">{icon_svg("minus_circle", 14)}Below alert</span>'


def legend_item(colour: str, label: str, icon: str = "") -> str:
    """One legend entry. ``icon`` is an icon name, or "line" for a dashed threshold marker."""
    if icon == "line":
        mark = f'<span class="muhafiz-swatch muhafiz-swatch-line" style="border-color:{esc(colour)}"></span>'
    else:
        mark = f'<span class="muhafiz-swatch" style="background:{esc(colour)}"></span>'
        if icon:
            mark += f'<span style="color:{esc(colour)};display:inline-flex">{icon_svg(icon, 14)}</span>'
    return f'<span class="muhafiz-legend-item">{mark}{esc(label)}</span>'


def chart_legend() -> str:
    """Legend shared by the probability chart and the family cards."""
    return (
        '<div class="muhafiz-legend" aria-label="Chart legend">'
        + legend_item(risk_colour("critical"), "Flagged (score at or above alert)", "alert_octagon")
        + legend_item(risk_colour("neutral"), "Below alert", "minus_circle")
        + legend_item(risk_colour("threshold"), "Dashed line = alert threshold", "line")
        + "</div>"
    )


def section_head(title: str, subtitle: str = "") -> str:
    """One section heading (h2) with an optional wrapped subtitle."""
    sub = f'<p class="muhafiz-small">{esc(subtitle)}</p>' if subtitle else ""
    return f'<div class="muhafiz-section-head"><h2 class="muhafiz-h2">{esc(title)}</h2>{sub}</div>'


def hero_header(model_version: str, active_model: str, runtime_status: str) -> str:
    """Page header: the single h1 on the page."""
    return (
        '<header class="muhafiz-hero">'
        '<div class="muhafiz-hero-left">'
        f'<div class="muhafiz-logo-mark">{icon_svg("shield", 22)}</div>'
        '<div>'
        '<p class="muhafiz-eyebrow">AI2002 &middot; Group 39 &middot; Solidity triage</p>'
        '<h1 class="muhafiz-h1">Muhafiz.sol</h1>'
        '<p class="muhafiz-body">First-pass vulnerability screening for Solidity: scores, risky lines and similar contracts.</p>'
        '</div></div>'
        '<div class="muhafiz-hero-right">'
        f'<span class="muhafiz-chip muhafiz-chip-accent">{esc(model_version)}</span>'
        f'<span class="muhafiz-chip">{esc(active_model)}</span>'
        f'<span class="muhafiz-chip">{esc(runtime_status)}</span>'
        '</div></header>'
    )


def disclaimer_html() -> str:
    """Always-visible 'not an audit' notice."""
    return (
        '<div class="muhafiz-disclaimer" role="note">'
        f'{icon_svg("alert_triangle", 16)}'
        f'<span><strong>Not an audit.</strong> {esc(DISCLAIMER)}</span></div>'
    )


# --------------------------------------------------------------------------- #
# Summary row
# --------------------------------------------------------------------------- #
def risk_badge(level: str, extra_note: str = "") -> str:
    """Overall risk cell: colour, icon shape and words together."""
    tier = str(level).lower() if str(level).lower() in RISK_STYLE else "low"
    s = RISK_STYLE[tier]
    note = f" {esc(extra_note)}" if extra_note else ""
    return (
        f'<div class="muhafiz-cell muhafiz-risk muhafiz-tone-{tier}" role="status">'
        f'{icon_svg(s["icon"], 32, s["word"])}'
        '<div>'
        f'<p class="muhafiz-risk-title">{esc(s["word"])}</p>'
        f'<p class="muhafiz-risk-text">{esc(s["text"])}{note}</p>'
        '</div></div>'
    )


def gauge_svg(percent: float, colour: str) -> str:
    """Full-circle progress ring. ``percent`` is 0-100; the ring never clips.

    viewBox 0 0 120 120, radius 48, stroke 10: the stroke spans 7..113, leaving
    a 7px margin on every side.
    """
    pct = min(100.0, max(0.0, float(percent)))
    r = 48.0
    circ = 2.0 * 3.141592653589793 * r
    dash = circ * pct / 100.0
    return (
        '<svg class="muhafiz-gauge" viewBox="0 0 120 120" aria-hidden="true" focusable="false">'
        f'<circle class="muhafiz-gauge-track" cx="60" cy="60" r="{r:.0f}" fill="none" stroke-width="10"/>'
        f'<circle cx="60" cy="60" r="{r:.0f}" fill="none" stroke="{esc(colour)}" stroke-width="10" '
        f'stroke-linecap="round" stroke-dasharray="{dash:.2f} {circ:.2f}" transform="rotate(-90 60 60)"/>'
        f'<text x="60" y="60" text-anchor="middle" dominant-baseline="central" font-size="22">{pct:.0f}%</text>'
        '</svg>'
    )


def summary_card(
    tier: str,
    file_name: str,
    peak_family: str,
    peak_prob: float,
    n_flagged: int,
    total: int,
    latency_ms: float,
    model_name: str,
) -> str:
    """Assessment summary: one HTML block on a 12-column grid (risk 6, gauge 3, count 3).

    Rendering it as a single element means no Streamlit column wrappers, so all
    three cells share one row height and nothing can overflow the card.
    """
    peak_col = risk_colour(tier)
    gauge_cell = (
        f'<div class="muhafiz-cell muhafiz-cell-center" role="img" '
        f'aria-label="Peak family score: {esc(peak_family)} {esc(fmt_pct(peak_prob))}">'
        '<p class="muhafiz-kpi-label">Peak score</p>'
        f'{gauge_svg(peak_prob * 100.0, peak_col)}'
        f'<p class="muhafiz-kpi-sub">{esc(peak_family)} &middot; {esc(fmt_pct(peak_prob))}</p>'
        '</div>'
    )
    count_cell = (
        '<div class="muhafiz-cell muhafiz-cell-center">'
        '<p class="muhafiz-kpi-label">Families flagged</p>'
        f'<p class="muhafiz-kpi-value">{int(n_flagged)} / {int(total)}</p>'
        f'<p class="muhafiz-kpi-sub">{float(latency_ms):.0f} ms &middot; {esc(model_name)}</p>'
        '</div>'
    )
    return (
        '<section class="muhafiz-card" aria-label="Assessment summary">'
        '<div class="muhafiz-card-head">'
        '<h2 class="muhafiz-h2">Assessment summary</h2>'
        f'<span class="muhafiz-file">{esc(file_name)}</span>'
        '</div>'
        '<div class="muhafiz-grid">'
        f'<div class="muhafiz-span-6">{risk_badge(tier)}</div>'
        f'<div class="muhafiz-span-3">{gauge_cell}</div>'
        f'<div class="muhafiz-span-3">{count_cell}</div>'
        '</div></section>'
    )


# --------------------------------------------------------------------------- #
# Weakness family cards
# --------------------------------------------------------------------------- #
def family_card(
    name: str,
    probability: float,
    threshold: float,
    pr_auc: Optional[float],
    flagged: bool,
    description: str,
) -> str:
    """One family: name + status pill, four labelled metrics, bar with threshold, description.

    The four metrics sit in fixed equal columns so values line up across cards.
    """
    p = min(1.0, max(0.0, float(probability)))
    t = min(1.0, max(0.0, float(threshold)))
    colour = risk_colour(family_status(flagged))
    fill_cls = "muhafiz-fill is-zero" if p == 0 else "muhafiz-fill"
    auc_txt = f"{float(pr_auc):.2f}" if pr_auc is not None else "\u2013"
    margin_cls = ' class="is-over"' if flagged else ""
    card_cls = "muhafiz-family-card is-flagged" if flagged else "muhafiz-family-card"
    return (
        f'<article class="{card_cls}" aria-label="{esc(name)}: score {esc(fmt_pct(p))}, '
        f'alert threshold {esc(fmt_pct(t))}, {"flagged" if flagged else "below alert"}">'
        '<div class="muhafiz-family-head">'
        f'<span class="muhafiz-family-name">{esc(name)}</span>{status_chip(flagged)}'
        '</div>'
        '<dl class="muhafiz-metrics">'
        f'<div class="muhafiz-metric"><dt>Score</dt><dd>{esc(fmt_pct(p))}</dd></div>'
        f'<div class="muhafiz-metric"><dt>Alert threshold</dt><dd>{esc(fmt_pct(t))}</dd></div>'
        f'<div class="muhafiz-metric" title="Score minus alert threshold, in percentage points">'
        f'<dt>Margin (pts)</dt><dd{margin_cls}>{esc(fmt_margin(p, t))}</dd></div>'
        f'<div class="muhafiz-metric" title="Precision-recall AUC for this family on the held-out test split">'
        f'<dt>Test PR-AUC</dt><dd>{esc(auc_txt)}</dd></div>'
        '</dl>'
        '<div class="muhafiz-track" aria-hidden="true">'
        f'<div class="{fill_cls}" style="width:{p * 100:.1f}%;background:{esc(colour)}"></div>'
        f'<div class="muhafiz-tick" style="left:{t * 100:.1f}%"></div>'
        '</div>'
        f'<p class="muhafiz-family-desc">{esc(description)}</p>'
        '</article>'
    )


def family_list(result: Dict, pr_auc: Optional[Dict[str, float]] = None) -> str:
    """All family cards, highest score first."""
    probs, thr, flags = result["probabilities"], result["thresholds"], result["flags"]
    pr_auc = pr_auc or {}
    cards = [
        family_card(class_title(c), probs[c], thr[c], pr_auc.get(c), bool(flags[c]),
                    CLASS_INFO.get(c, {}).get("plain", ""))
        for c in sorted(probs, key=lambda k: -probs[k])
    ]
    return '<div class="muhafiz-family-list">' + "".join(cards) + "</div>"


def build_plotly_probability_chart(result: Dict):
    """Horizontal bar chart of family scores with dashed threshold markers.

    Bar and marker colours come from ``risk_colour`` and work on both themes;
    text and grid colours are left to Streamlit's Plotly theme so they follow
    the active light/dark theme. Fixed 0-100 axis, full family names
    (automargin), a minimum visible bar for near-zero scores, value labels in
    the same "56.8%" format as the cards.
    """
    import plotly.graph_objects as go

    probs, thr, flags = result["probabilities"], result["thresholds"], result["flags"]
    order = sorted(probs, key=lambda c: probs[c])  # Plotly draws bottom-up: highest ends on top
    labels = [class_title(c) for c in order]
    values = [min(100.0, max(0.0, probs[c] * 100.0)) for c in order]
    shown = [max(v, 0.8) for v in values]  # minimum visible width; labels and hover keep the true value
    colours = [risk_colour(family_status(bool(flags[c]))) for c in order]
    inside = [v >= 86.0 for v in values]

    fig = go.Figure(
        go.Bar(
            y=labels,
            x=shown,
            orientation="h",
            marker=dict(color=colours, line=dict(width=0)),
            text=[fmt_pct(v / 100.0) for v in values],
            textposition=["inside" if i else "outside" for i in inside],
            insidetextanchor="end",
            insidetextfont=dict(color="#FFFFFF"),
            textfont=dict(family="JetBrains Mono, Consolas, monospace", size=12),
            cliponaxis=False,
            customdata=[[fmt_pct(probs[c]), fmt_pct(thr[c]), "Flagged" if flags[c] else "Below alert"] for c in order],
            hovertemplate="<b>%{y}</b><br>Score %{customdata[0]}<br>Alert threshold %{customdata[1]}"
                          "<br>%{customdata[2]}<extra></extra>",
            showlegend=False,
        )
    )
    for i, c in enumerate(order):
        t = min(100.0, max(0.0, thr[c] * 100.0))
        fig.add_shape(type="line", x0=t, x1=t, y0=i - 0.42, y1=i + 0.42,
                      line=dict(color=risk_colour("threshold"), width=2, dash="dash"))
    fig.update_layout(
        height=56 + 44 * len(order),
        margin=dict(l=8, r=16, t=8, b=48),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        bargap=0.38,
        showlegend=False,
        font=dict(family="Inter, Segoe UI, system-ui, sans-serif", size=12),
        xaxis=dict(range=[0, 100], dtick=20, ticksuffix="%", title=dict(text="Model score"),
                   zeroline=False, fixedrange=True),
        yaxis=dict(automargin=True, ticks="", fixedrange=True, ticklabelstandoff=8),
        hoverlabel=dict(font=dict(family="Inter, Segoe UI, sans-serif")),
    )
    return fig


# --------------------------------------------------------------------------- #
# Input area, samples, empty and error states
# --------------------------------------------------------------------------- #
def onboarding_strip() -> str:
    """Empty state: three steps (Load, Analyse, Review)."""
    steps = [
        ("1", "Load", "Pick a sample contract, paste Solidity into the editor, or upload a .sol file."),
        ("2", "Analyse", "The model scores all 7 weakness families, usually in well under a second."),
        ("3", "Review", "See the overall risk, which families crossed their alert thresholds, the lines behind each score and similar known contracts."),
    ]
    cards = "".join(
        f'<div class="muhafiz-step"><div class="muhafiz-step-num">{n}</div>'
        f'<h3 class="muhafiz-h3">{esc(t)}</h3><p class="muhafiz-small muhafiz-prose" style="margin-top:4px">{esc(b)}</p></div>'
        for n, t, b in steps
    )
    return (
        '<section class="muhafiz-card muhafiz-onboard" aria-label="How Muhafiz.sol works">'
        + section_head("How it works", "No contract analysed yet. Start with a sample below, or paste your own code above.")
        + f'<div class="muhafiz-steps">{cards}</div></section>'
    )


def sample_card_html(item: Dict[str, str], active: bool = False) -> str:
    """Card for one curated Solidity sample."""
    risk = item.get("expected_risk", "low")
    risk = risk if risk in RISK_LEVELS else "low"
    return (
        f'<div class="muhafiz-sample-card{" is-active" if active else ""}">'
        '<div class="muhafiz-sample-top">'
        f'<span class="muhafiz-sample-name" title="{esc(item["file"])}">{esc(item["title"])}</span>'
        f'<span class="muhafiz-chip muhafiz-chip-{risk}">{icon_svg(RISK_STYLE[risk]["icon"], 12)}'
        f'{esc(item["expected_label"])}</span>'
        '</div>'
        f'<p class="muhafiz-small">{esc(item["desc"])}</p>'
        '</div>'
    )


def editor_meta_bar(source: str, source_name: str, input_mode: str, max_chars: int) -> str:
    """Live line / character / input-source chips under the editor."""
    text = source or ""
    n_lines = len(text.splitlines()) if text else 0
    mode_txt = "Upload" if input_mode == "upload" else "Editor"
    return (
        '<div class="muhafiz-meta-bar">'
        f'<span class="muhafiz-chip">{esc(mode_txt)}: {esc(source_name)}</span>'
        f'<span class="muhafiz-chip">{n_lines:,} lines</span>'
        f'<span class="muhafiz-chip">{len(text):,} / {int(max_chars):,} chars</span>'
        '</div>'
    )


def status_line(text: str) -> str:
    """Success banner aligned with the cards below it."""
    return f'<div class="muhafiz-status-banner" role="status">{icon_svg("check_circle", 18)}<span>{esc(text)}</span></div>'


def empty_state(icon: str, text: str) -> str:
    """Accessible empty-state card."""
    return f'<div class="muhafiz-empty-state">{icon_svg(icon, 28)}<p class="muhafiz-body">{esc(text)}</p></div>'


def error_state(title: str, detail: str, hint: str) -> str:
    """Friendly, specific error card with an explicit next step."""
    return (
        '<div class="muhafiz-error-box" role="alert">'
        f'{icon_svg("alert_octagon", 22, "Error")}'
        '<div>'
        f'<p class="muhafiz-error-title">{esc(title)}</p>'
        f'<p class="muhafiz-body">{esc(detail)} <strong>Next:</strong> {esc(hint)}</p>'
        '</div></div>'
    )


def sidebar_legend_html() -> str:
    """Risk tier legend for the sidebar (icon + word + rule)."""
    rules = {
        "low": "No family at alert",
        "medium": "1 or more families at alert",
        "high": "Well above an alert threshold",
        "critical": "Score of 85% or more, or several high",
    }
    rows = []
    for key in RISK_LEVELS:
        s = RISK_STYLE[key]
        rows.append(
            '<div class="muhafiz-legend-row">'
            f'<span class="muhafiz-chip muhafiz-chip-{key}">{icon_svg(s["icon"], 12)}{esc(s["word"].replace(" risk", ""))}</span>'
            f'<span class="muhafiz-legend-rule">{esc(rules[key])}</span></div>'
        )
    return "".join(rows)


# --------------------------------------------------------------------------- #
# Code viewer and similar contracts
# --------------------------------------------------------------------------- #
def highlight_solidity_line(raw_line: str) -> str:
    """Syntax-highlight a single Solidity source line with strict HTML escaping."""
    if not raw_line:
        return "&nbsp;"
    out: List[str] = []
    pos = 0
    for m in _SOLIDITY_TOKEN_RE.finditer(raw_line):
        if m.start() > pos:
            out.append(esc(raw_line[pos:m.start()]))
        out.append(f'<span class="muhafiz-tok-{m.lastgroup or "plain"}">{esc(m.group(0))}</span>')
        pos = m.end()
    if pos < len(raw_line):
        out.append(esc(raw_line[pos:]))
    return "".join(out) or "&nbsp;"


def code_viewer(source: str, highlights: Dict[int, float], max_lines: int = 2500, family_name: str = "") -> str:
    """Line-numbered, syntax-highlighted Solidity with occlusion markers (all text escaped)."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ranked = {ln: i + 1 for i, ln in enumerate(sorted(highlights, key=lambda k: -highlights[k]))}
    show = range(len(lines))
    note = ""
    if len(lines) > max_lines:
        keep = set()
        for ln in highlights or [1]:
            keep.update(range(max(0, ln - 40), min(len(lines), ln + 40)))
        show = sorted(keep)
        note = (f'<div class="muhafiz-code-head">Long file ({len(lines):,} lines): '
                'showing windows around highlighted lines.</div>')
    out: List[str] = []
    prev = -1
    fam = esc(family_name or "Selected family")
    for i in show:
        if prev != -1 and i != prev + 1:
            out.append('<div class="muhafiz-line"><span class="muhafiz-ln">...</span>'
                       '<span class="muhafiz-src muhafiz-tok-cmt">// lines skipped</span></div>')
        prev = i
        ln = i + 1
        body = highlight_solidity_line(lines[i])
        if ln in ranked:
            drop = highlights[ln]
            cls = "muhafiz-line muhafiz-hl-critical" if drop >= 0.25 else "muhafiz-line muhafiz-hl"
            tip = esc(f"{family_name or 'Score'} drops by {drop:.3f} if line {ln} is removed")
            badge = f'<span class="muhafiz-line-pill" title="{tip}">#{ranked[ln]} &middot; {fam} &minus;{drop:.3f}</span>'
        else:
            cls, badge = "muhafiz-line", ""
        out.append(f'<div class="{cls}"><span class="muhafiz-ln">{ln}</span><span class="muhafiz-src">{badge}{body}</span></div>')
    header = (f'<div class="muhafiz-code-head"><span>{len(lines):,} lines &middot; Solidity source</span>'
              f'<span>{len(ranked)} highlighted line(s)</span></div>')
    return (f'<div class="muhafiz-code-wrap">{note}{header}'
            '<div class="muhafiz-code" role="region" tabindex="0" '
            f'aria-label="Solidity source code with highlighted lines">{"".join(out)}</div></div>')


def editor_gutter_preview(source: str, max_lines: int = 300) -> str:
    """Compact line-numbered preview of the editor buffer."""
    if not source.strip():
        return empty_state("code", "Paste or load Solidity source above to preview line numbers.")
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")[:max_lines]
    rows = [f'<div class="muhafiz-line"><span class="muhafiz-ln">{i}</span>'
            f'<span class="muhafiz-src">{highlight_solidity_line(t)}</span></div>' for i, t in enumerate(lines, 1)]
    return f'<div class="muhafiz-editor-preview">{"".join(rows)}</div>'


def similar_card_html(item: Dict) -> str:
    """Escaped card for one nearest training-set neighbour."""
    name = esc(item.get("contract_name", "Unknown"))
    sim = max(0.0, min(1.0, float(item.get("similarity", 0.0))))
    labels = item.get("labels", []) or []
    chips = "".join(f'<span class="muhafiz-chip">{esc(class_title(lbl))}</span>' for lbl in labels) \
        or '<span class="muhafiz-chip">No flagged family</span>'
    raw_url = str(item.get("etherscan_url", ""))
    safe_url = esc(raw_url) if raw_url.startswith(("https://", "http://")) else "#"
    return (
        '<div class="muhafiz-sim-card">'
        f'<h3 class="muhafiz-h3" style="overflow-wrap:anywhere">{name}</h3>'
        f'<div class="muhafiz-sim-row"><span>Cosine similarity</span><strong>{esc(fmt_pct(sim))}</strong></div>'
        f'<div class="muhafiz-sim-track"><div class="muhafiz-sim-fill" style="width:{sim * 100:.1f}%"></div></div>'
        f'<div class="muhafiz-chip-row">{chips}</div>'
        f'<a class="muhafiz-link" href="{safe_url}" target="_blank" rel="noopener noreferrer">Open on Etherscan</a>'
        '</div>'
    )


# --------------------------------------------------------------------------- #
# Exports
# --------------------------------------------------------------------------- #
def report_markdown(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    """Downloadable Markdown summary with timestamp and disclaimer."""
    tier = display_risk_tier(result)
    s = RISK_STYLE[tier]
    ts_utc = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines = [
        "# Muhafiz.sol scan report",
        "",
        f"> **Not an audit.** {DISCLAIMER}",
        "",
        f"- File: {source_name}",
        f"- Generated: {ts_utc}",
        f"- Model: {result['model']}",
        f"- Overall: **{s['word']}**. {s['text']}",
        "",
        "## Weakness families",
        "",
        "| Family | Score | Alert threshold | Margin | Status |",
        "|---|---|---|---|---|",
    ]
    for c in sorted(result["probabilities"], key=lambda k: -result["probabilities"][k]):
        p, t = result["probabilities"][c], result["thresholds"][c]
        lines.append(f"| {class_title(c)} | {fmt_pct(p)} | {fmt_pct(t)} | {fmt_margin(p, t)} | "
                     f"{'Flagged' if result['flags'][c] else 'Below alert'} |")
    lines += ["", "## Most influential lines (flagged families)", ""]
    any_lines = False
    for c, items in explanation.get("lines", {}).items():
        if result["flags"].get(c) and items:
            any_lines = True
            lines.append(f"**{class_title(c)}**")
            lines += [f"- line {it['line']} (score drop {it['score']:.3f}): `{it['text'].strip()}`" for it in items]
            lines.append("")
    if not any_lines:
        lines += ["No line-level explanation for flagged families.", ""]
    if similar:
        lines += ["## Similar known contracts (training pool)", ""]
        lines += [f"- {x['contract_name']} ({x['address']}), similarity {fmt_pct(x['similarity'])}, "
                  f"labels: {', '.join(x['labels']) or 'none'}" for x in similar]
    lines += ["", "---", f"Generated {ts_utc}. {DISCLAIMER}"]
    return "\n".join(lines)


def report_json(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    """JSON report with timestamp and disclaimer."""
    payload = {
        "disclaimer": DISCLAIMER,
        "file": source_name,
        "generated_at_utc": datetime.now(timezone.utc).isoformat(),
        "display_risk_tier": display_risk_tier(result),
        "result": result,
        "explanation": explanation,
        "similar": similar,
    }
    return json.dumps(payload, indent=2)
