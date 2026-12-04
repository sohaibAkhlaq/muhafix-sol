"""Single stylesheet for the Muhafiz.sol Streamlit app.

Injected once per run via ``st.markdown(get_css(), unsafe_allow_html=True)``.

Design tokens
-------------
* Colour: every token is a ``(dark, light)`` pair in ``TOKENS`` and is emitted as
  ``light-dark(<light>, <dark>)``. Streamlit sets ``color-scheme`` on ``.stApp``
  from the active theme (see .streamlit/config.toml), so custom HTML switches
  with native widgets, with no Python round trip and no lag.
* ``STATUS_HEX`` holds the one strong colour per status. Each one keeps >= 3:1
  contrast against both the dark (#111821) and light (#FFFFFF) surfaces, so the
  same hex is safe in SVG and Plotly marks in either theme.
* Spacing: 4px scale only (4, 8, 12, 16, 24, 32).
* Radius: 12px cards (``--mz-r-card``), 6px chips and pills (``--mz-r-chip``).
* Type scale: 12, 14, 16, 20, 28 px. Weights: 400, 600, 700 only.

Streamlit ``data-testid`` hooks relied on (internal; may change between
Streamlit versions, verified on 1.67.0):
  stApp (class) ............ colour-scheme carrier, page background
  stHeader ................. fixed top bar; given a solid background
  stToolbar / stMainMenu ... kept visible (theme switch lives in the menu)
  stDecoration ............. coloured strip, hidden
  stMainBlockContainer ..... page padding and max width
  stSidebar ................ sidebar border
  stFileUploaderDropzone ... upload surface
  stBaseButton-primary / stBaseButton-secondary ... buttons
  stExpander ............... expander radius
  stAlertContainer ......... alert radius
  stPlotlyChart ............ chart wrapper (frame removed)
  st-key-muhafiz_card_* .... class Streamlit adds to keyed st.container()s
"""

from __future__ import annotations

import re
from typing import Dict, Tuple

# Strong status colours: identical in both themes (>= 3:1 on #111821 and #FFFFFF).
STATUS_HEX: Dict[str, str] = {
    "low": "#16A34A",
    "medium": "#D97706",
    "high": "#EA580C",
    "critical": "#DC2626",
    "neutral": "#64748B",
    "accent": "#0284C7",
    "threshold": "#7C8BA1",
}

# (dark, light) pairs.
TOKENS: Dict[str, Tuple[str, str]] = {
    "bg": ("#0B0F14", "#F8FAFC"),
    "bg-alt": ("#0E141B", "#F1F5F9"),
    "surface": ("#111821", "#FFFFFF"),
    "surface-2": ("#16202C", "#F1F5F9"),
    "border": ("#1E2A37", "#CBD5E1"),
    "border-strong": ("#2D3E52", "#94A3B8"),
    "text": ("#F1F5F9", "#0F172A"),
    "text-2": ("#CBD5E1", "#334155"),
    "text-muted": ("#94A3B8", "#475569"),
    "accent": ("#38BDF8", "#0369A1"),
    "accent-text": ("#7DD3FC", "#075985"),
    "accent-soft": ("rgba(56,189,248,0.12)", "rgba(3,105,161,0.08)"),
    "on-accent": ("#061019", "#FFFFFF"),
    # status text (AA >= 4.5:1 on its tinted background) and tinted backgrounds
    "low-text": ("#86EFAC", "#166534"),
    "low-bg": ("rgba(34,197,94,0.12)", "#F0FDF4"),
    "medium-text": ("#FCD34D", "#92400E"),
    "medium-bg": ("rgba(245,158,11,0.12)", "#FFFBEB"),
    "high-text": ("#FDBA74", "#9A3412"),
    "high-bg": ("rgba(249,115,22,0.14)", "#FFF7ED"),
    "critical-text": ("#FCA5A5", "#991B1B"),
    "critical-bg": ("rgba(239,68,68,0.14)", "#FEF2F2"),
    "neutral-text": ("#CBD5E1", "#334155"),
    "neutral-bg": ("#16202C", "#F1F5F9"),
    # code viewer
    "code-bg": ("#090D12", "#F8FAFC"),
    "code-kw": ("#7DD3FC", "#0369A1"),
    "code-type": ("#34D399", "#047857"),
    "code-str": ("#FDE68A", "#92400E"),
    "code-num": ("#FDBA74", "#C2410C"),
    "code-cmt": ("#7C8BA1", "#64748B"),
}


def _token_block() -> str:
    lines = [f"  --mz-{k}: light-dark({light}, {dark});" for k, (dark, light) in TOKENS.items()]
    # status hexes; theme tokens win on a name clash ("accent" stays theme-aware in CSS)
    lines += [f"  --mz-{k}: {v};" for k, v in STATUS_HEX.items() if k not in TOKENS]
    return "\n".join(lines)


_CSS_BODY = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&family=JetBrains+Mono:wght@400;600;700&display=swap');

.stApp {
__TOKENS__
  --mz-font: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif;
  --mz-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Consolas, monospace;
  --mz-r-card: 12px;
  --mz-r-chip: 6px;
  --mz-ease: 180ms cubic-bezier(0.2, 0.8, 0.2, 1);
  --mz-header-h: 48px;
  background-color: var(--mz-bg);
  color: var(--mz-text);
  font-family: var(--mz-font);
}

/* ---------------------------------------------------------------- shell -- */
[data-testid="stDecoration"] { display: none !important; }
footer { display: none !important; }

/* Solid, bordered header: toolbar icons and the sidebar chevron no longer
   float over scrolled content (defects: clipped "Fork", stray chevrons). */
[data-testid="stHeader"] {
  background: var(--mz-bg) !important;
  border-bottom: 1px solid var(--mz-border);
  height: var(--mz-header-h) !important;
  min-height: var(--mz-header-h) !important;
}
[data-testid="stMainBlockContainer"] {
  max-width: 1320px;
  padding: calc(var(--mz-header-h) + 16px) 32px 96px 32px !important;
}
[data-testid="stSidebar"] { border-right: 1px solid var(--mz-border); }

/* Keyed Streamlit containers become cards */
[class*="st-key-muhafiz_card_"] {
  background: var(--mz-surface);
  border: 1px solid var(--mz-border) !important;
  border-radius: var(--mz-r-card) !important;
  padding: 16px !important;
  gap: 12px !important;
}

/* Native controls */
[data-testid^="stBaseButton"] {
  border-radius: var(--mz-r-chip) !important;
  font-weight: 600 !important;
  transition: background-color var(--mz-ease), border-color var(--mz-ease), color var(--mz-ease);
}
[data-testid="stBaseButton-primary"] {
  background: var(--mz-accent) !important;
  border-color: var(--mz-accent) !important;
  color: var(--mz-on-accent) !important;
}
[data-testid="stBaseButton-primary"] p { color: var(--mz-on-accent) !important; }
[data-testid="stBaseButton-primary"]:disabled { opacity: 0.45 !important; }
[data-testid="stFileUploaderDropzone"] {
  border: 1px dashed var(--mz-border-strong) !important;
  border-radius: var(--mz-r-card) !important;
  transition: border-color var(--mz-ease), background-color var(--mz-ease);
}
[data-testid="stFileUploaderDropzone"]:hover { border-color: var(--mz-accent) !important; }
[data-testid="stExpander"] details,
[data-testid="stAlertContainer"] { border-radius: var(--mz-r-card) !important; }
[data-testid="stPlotlyChart"] { border: 0 !important; background: transparent !important; }
/* Chart column stays in view while the longer family list scrolls past it */
.st-key-muhafiz_chart { position: sticky; top: calc(var(--mz-header-h) + 16px); align-self: flex-start; }

/* Visible focus ring on every custom and native control */
button:focus-visible, a:focus-visible, summary:focus-visible,
[role="tab"]:focus-visible, .muhafiz-code:focus-visible, .muhafiz-focusable:focus-visible {
  outline: 2px solid var(--mz-accent) !important;
  outline-offset: 2px !important;
}

/* ------------------------------------------------------- typography -- */
.muhafiz-h1, .muhafiz-h2, .muhafiz-h3 { padding: 0 !important; scroll-margin-top: 64px; }
.muhafiz-h1 { font-size: 28px; font-weight: 700; line-height: 1.2; letter-spacing: -0.02em; margin: 0; color: var(--mz-text); }
.muhafiz-h2 { font-size: 20px; font-weight: 600; line-height: 1.3; margin: 0; color: var(--mz-text); }
.muhafiz-h3 { font-size: 16px; font-weight: 600; line-height: 1.4; margin: 0; color: var(--mz-text); }
.muhafiz-body { font-size: 14px; line-height: 1.5; color: var(--mz-text-2); margin: 0; }
.muhafiz-small { font-size: 12px; line-height: 1.5; color: var(--mz-text-muted); margin: 0; }
.muhafiz-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: 0.08em; text-transform: uppercase; color: var(--mz-text-muted); margin: 0 0 4px 0; }
.muhafiz-mono { font-family: var(--mz-mono); }
.muhafiz-prose { max-width: 72ch; text-wrap: pretty; }
.muhafiz-section-head { display: flex; flex-direction: column; gap: 4px; margin: 0 0 4px 0; }
.muhafiz-section-head .muhafiz-small { text-wrap: pretty; }
.muhafiz-file { font-family: var(--mz-mono); font-size: 14px; font-weight: 600; color: var(--mz-accent-text);
  background: var(--mz-surface-2); border: 1px solid var(--mz-border); border-radius: var(--mz-r-chip);
  padding: 4px 8px; overflow-wrap: anywhere; }

/* ---------------------------------------------------------- chips -- */
.muhafiz-chip {
  display: inline-flex; align-items: center; gap: 4px; padding: 4px 8px;
  border-radius: var(--mz-r-chip); font-size: 12px; font-weight: 600; line-height: 1.2;
  border: 1px solid var(--mz-border); background: var(--mz-surface-2); color: var(--mz-text-2);
  white-space: nowrap;
}
.muhafiz-chip-low { color: var(--mz-low-text); background: var(--mz-low-bg); border-color: var(--mz-low); }
.muhafiz-chip-medium { color: var(--mz-medium-text); background: var(--mz-medium-bg); border-color: var(--mz-medium); }
.muhafiz-chip-high { color: var(--mz-high-text); background: var(--mz-high-bg); border-color: var(--mz-high); }
.muhafiz-chip-critical { color: var(--mz-critical-text); background: var(--mz-critical-bg); border-color: var(--mz-critical); }
.muhafiz-chip-neutral { color: var(--mz-neutral-text); background: var(--mz-neutral-bg); border-color: var(--mz-border-strong); }
.muhafiz-chip-accent { color: var(--mz-accent-text); background: var(--mz-accent-soft); border-color: var(--mz-accent); }

/* ----------------------------------------------------------- hero -- */
.muhafiz-hero {
  display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 16px;
  padding: 16px 24px; margin: 0 0 16px 0;
  background: var(--mz-surface); border: 1px solid var(--mz-border); border-radius: var(--mz-r-card);
}
.muhafiz-hero-left { display: flex; align-items: center; gap: 12px; min-width: 0; }
.muhafiz-logo-mark {
  width: 40px; height: 40px; flex: none; display: inline-flex; align-items: center; justify-content: center;
  border-radius: var(--mz-r-chip); background: var(--mz-accent-soft); border: 1px solid var(--mz-accent); color: var(--mz-accent);
}
.muhafiz-hero-right { display: flex; flex-wrap: wrap; gap: 8px; }

/* -------------------------------------------- 12-column results grid -- */
.muhafiz-grid { display: grid; grid-template-columns: repeat(12, minmax(0, 1fr)); gap: 16px; align-items: stretch; }
.muhafiz-span-12 { grid-column: span 12; }
.muhafiz-span-6 { grid-column: span 6; }
.muhafiz-span-3 { grid-column: span 3; }

.muhafiz-card {
  background: var(--mz-surface); border: 1px solid var(--mz-border); border-radius: var(--mz-r-card);
  padding: 16px; margin: 0 0 16px 0;
}
.muhafiz-card-head { display: flex; flex-wrap: wrap; align-items: center; gap: 8px 12px; margin: 0 0 16px 0; }

/* Status banner: same edge, radius and border weight as the cards */
.muhafiz-status-banner {
  display: flex; align-items: center; gap: 8px; padding: 12px 16px; margin: 0 0 16px 0;
  border-radius: var(--mz-r-card); border: 1px solid var(--mz-low); background: var(--mz-low-bg);
  color: var(--mz-text); font-size: 14px; font-weight: 600; line-height: 1.4;
}
.muhafiz-status-banner .muhafiz-svg { color: var(--mz-low); flex: none; }

/* Summary row cells: equal height, centred content, no overflow */
.muhafiz-cell {
  min-height: 176px; height: 100%; box-sizing: border-box;
  display: flex; flex-direction: column; justify-content: center; gap: 8px;
  padding: 16px; border-radius: var(--mz-r-card);
  background: var(--mz-surface-2); border: 1px solid var(--mz-border); overflow: hidden;
}
.muhafiz-cell-center { align-items: center; text-align: center; }
.muhafiz-risk { flex-direction: row; align-items: center; justify-content: flex-start; gap: 16px; border-width: 1px; }
.muhafiz-risk .muhafiz-svg { flex: none; }
.muhafiz-risk-title { font-size: 20px; font-weight: 700; line-height: 1.3; margin: 0 0 4px 0; }
.muhafiz-risk-text { font-size: 14px; line-height: 1.5; color: var(--mz-text-2); margin: 0; text-wrap: pretty; }
.muhafiz-tone-low { background: var(--mz-low-bg); border-color: var(--mz-low); }
.muhafiz-tone-low .muhafiz-svg { color: var(--mz-low); }
.muhafiz-tone-low .muhafiz-risk-title { color: var(--mz-low-text); }
.muhafiz-tone-medium { background: var(--mz-medium-bg); border-color: var(--mz-medium); }
.muhafiz-tone-medium .muhafiz-svg { color: var(--mz-medium); }
.muhafiz-tone-medium .muhafiz-risk-title { color: var(--mz-medium-text); }
.muhafiz-tone-high { background: var(--mz-high-bg); border-color: var(--mz-high); }
.muhafiz-tone-high .muhafiz-svg { color: var(--mz-high); }
.muhafiz-tone-high .muhafiz-risk-title { color: var(--mz-high-text); }
.muhafiz-tone-critical { background: var(--mz-critical-bg); border-color: var(--mz-critical); }
.muhafiz-tone-critical .muhafiz-svg { color: var(--mz-critical); }
.muhafiz-tone-critical .muhafiz-risk-title { color: var(--mz-critical-text); }

/* KPI rhythm: label / value / sub-label, 8px apart */
.muhafiz-kpi-label { font-size: 12px; font-weight: 600; letter-spacing: 0.06em; text-transform: uppercase; color: var(--mz-text-muted); line-height: 1.3; margin: 0; }
.muhafiz-kpi-value { font-family: var(--mz-mono); font-size: 28px; font-weight: 700; line-height: 1.1; color: var(--mz-text); margin: 0; }
.muhafiz-kpi-sub { font-size: 12px; line-height: 1.4; color: var(--mz-text-2); margin: 0; }
.muhafiz-gauge { width: 96px; height: 96px; display: block; flex: none; }
.muhafiz-gauge text { font-family: var(--mz-mono); font-weight: 700; fill: var(--mz-text); }
.muhafiz-gauge .muhafiz-gauge-track { stroke: var(--mz-border); }

/* ---------------------------------------------------------- legend -- */
.muhafiz-legend { display: flex; flex-wrap: wrap; gap: 8px 16px; margin: 0 0 8px 0; }
.muhafiz-legend-item { display: inline-flex; align-items: center; gap: 8px; font-size: 12px; font-weight: 600; color: var(--mz-text-2); }
.muhafiz-swatch { width: 12px; height: 12px; border-radius: 4px; flex: none; }
.muhafiz-swatch-line { width: 0; height: 14px; border-radius: 0; border-left: 2px dashed; }
.muhafiz-legend-item .muhafiz-svg { flex: none; }

/* --------------------------------------------------- family cards -- */
.muhafiz-family-list { display: flex; flex-direction: column; gap: 8px; container-type: inline-size; }
.muhafiz-family-card {
  padding: 12px 16px; border-radius: var(--mz-r-card);
  background: var(--mz-surface-2); border: 1px solid var(--mz-border);
  border-left: 3px solid var(--mz-border-strong);
  transition: border-color var(--mz-ease);
}
.muhafiz-family-card.is-flagged { border-left-color: var(--mz-critical); }
.muhafiz-family-card:hover { border-color: var(--mz-border-strong); }
.muhafiz-family-card.is-flagged:hover { border-left-color: var(--mz-critical); }
.muhafiz-family-head { display: grid; grid-template-columns: minmax(0, 1fr) 112px; align-items: center; gap: 8px; margin: 0 0 8px 0; }
.muhafiz-family-head .muhafiz-chip { justify-self: end; width: 112px; justify-content: center; box-sizing: border-box; }
.muhafiz-family-name { font-size: 14px; font-weight: 600; color: var(--mz-text); line-height: 1.3; }
.muhafiz-metrics { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 8px; margin: 0 0 8px 0; }
.muhafiz-metric { display: flex; flex-direction: column; gap: 4px; min-width: 0; }
.muhafiz-metric dt { font-size: 12px; color: var(--mz-text-muted); line-height: 1.2; margin: 0; }
.muhafiz-metric dd { font-family: var(--mz-mono); font-size: 14px; font-weight: 600; color: var(--mz-text); line-height: 1.2; margin: 0; white-space: nowrap; }
.muhafiz-metric dd.is-over { color: var(--mz-critical-text); }
.muhafiz-track {
  position: relative; height: 8px; border-radius: 4px; margin: 4px 0 8px 0;
  background: var(--mz-bg); border: 1px solid var(--mz-border); box-sizing: content-box;
}
.muhafiz-fill { position: absolute; left: 0; top: 0; bottom: 0; border-radius: 4px; min-width: 2px; }
.muhafiz-fill.is-zero { min-width: 0; }
.muhafiz-tick { position: absolute; top: -5px; height: 18px; width: 0; border-left: 2px dashed var(--mz-threshold); margin-left: -1px; }
.muhafiz-family-desc { font-size: 12px; line-height: 1.5; color: var(--mz-text-muted); margin: 0; max-width: 72ch; text-wrap: pretty; hyphens: manual; }

@container (max-width: 400px) {
  .muhafiz-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); row-gap: 8px; }
}

/* -------------------------------------------------- empty state -- */
.muhafiz-onboard { padding: 24px; }
.muhafiz-steps { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 16px; margin: 16px 0 0 0; }
.muhafiz-step { padding: 16px; border-radius: var(--mz-r-card); background: var(--mz-surface-2); border: 1px solid var(--mz-border); }
.muhafiz-step-num {
  display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; margin: 0 0 8px 0;
  border-radius: var(--mz-r-chip); border: 1px solid var(--mz-accent); background: var(--mz-accent-soft);
  color: var(--mz-accent-text); font-family: var(--mz-mono); font-size: 12px; font-weight: 700;
}
.muhafiz-empty-state {
  display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px; padding: 32px 16px;
  border-radius: var(--mz-r-card); border: 1px dashed var(--mz-border-strong); background: var(--mz-surface-2); color: var(--mz-text-2);
}

/* ---------------------------------------------------- error box -- */
.muhafiz-error-box {
  display: flex; gap: 12px; align-items: flex-start; padding: 16px; margin: 0 0 16px 0;
  border-radius: var(--mz-r-card); border: 1px solid var(--mz-critical); background: var(--mz-critical-bg);
}
.muhafiz-error-box .muhafiz-svg { color: var(--mz-critical); flex: none; }
.muhafiz-error-title { font-size: 14px; font-weight: 700; color: var(--mz-critical-text); margin: 0 0 4px 0; }

/* -------------------------------------------------- sample cards -- */
.muhafiz-sample-card {
  padding: 12px; margin: 0 0 8px 0; border-radius: var(--mz-r-card);
  background: var(--mz-surface-2); border: 1px solid var(--mz-border); transition: border-color var(--mz-ease);
}
.muhafiz-sample-card.is-active { border-color: var(--mz-accent); background: var(--mz-accent-soft); }
.muhafiz-sample-top { display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 4px 8px; margin: 0 0 4px 0; }
.muhafiz-sample-name { font-size: 14px; font-weight: 600; color: var(--mz-text); overflow-wrap: anywhere; }
.muhafiz-meta-bar { display: flex; flex-wrap: wrap; gap: 8px; margin: 4px 0 0 0; }

/* ---------------------------------------------------- code viewer -- */
.muhafiz-code-wrap { background: var(--mz-code-bg); border: 1px solid var(--mz-border); border-radius: var(--mz-r-card); overflow: hidden; }
.muhafiz-code-head {
  display: flex; flex-wrap: wrap; justify-content: space-between; gap: 8px; padding: 8px 12px;
  background: var(--mz-surface-2); border-bottom: 1px solid var(--mz-border);
  font-family: var(--mz-mono); font-size: 12px; color: var(--mz-text-muted);
}
.muhafiz-code { font-family: var(--mz-mono); font-size: 12px; line-height: 1.6; max-height: 520px; overflow: auto; padding: 8px 0; color: var(--mz-text); }
.muhafiz-line { display: flex; align-items: flex-start; white-space: pre; padding: 0 12px 0 0; border-left: 3px solid transparent; width: max-content; min-width: 100%; box-sizing: border-box; }
.muhafiz-line.muhafiz-hl { background: var(--mz-high-bg); border-left-color: var(--mz-high); }
.muhafiz-line.muhafiz-hl-critical { background: var(--mz-critical-bg); border-left-color: var(--mz-critical); }
.muhafiz-ln { min-width: 3.4em; text-align: right; padding: 0 12px 0 8px; color: var(--mz-text-muted); user-select: none; flex: none; }
.muhafiz-src { flex: 1; }
.muhafiz-tok-kw { color: var(--mz-code-kw); font-weight: 600; }
.muhafiz-tok-type { color: var(--mz-code-type); }
.muhafiz-tok-str { color: var(--mz-code-str); }
.muhafiz-tok-num { color: var(--mz-code-num); }
.muhafiz-tok-cmt { color: var(--mz-code-cmt); font-style: italic; }
.muhafiz-line-pill {
  display: inline-flex; margin: 0 8px 0 0; padding: 0 8px; border-radius: var(--mz-r-chip);
  font-size: 12px; font-weight: 600; background: var(--mz-surface); border: 1px solid var(--mz-high); color: var(--mz-high-text);
}
.muhafiz-line.muhafiz-hl-critical .muhafiz-line-pill { border-color: var(--mz-critical); color: var(--mz-critical-text); }
.muhafiz-editor-preview {
  max-height: 220px; overflow: auto; padding: 8px 0; margin: 8px 0 0 0;
  font-family: var(--mz-mono); font-size: 12px; line-height: 1.5;
  background: var(--mz-code-bg); border: 1px solid var(--mz-border); border-radius: var(--mz-r-card);
}

/* -------------------------------------------------- similar cards -- */
.muhafiz-sim-card { padding: 16px; height: 100%; box-sizing: border-box; border-radius: var(--mz-r-card); background: var(--mz-surface-2); border: 1px solid var(--mz-border); }
.muhafiz-sim-row { display: flex; justify-content: space-between; gap: 8px; font-size: 12px; color: var(--mz-text-muted); margin: 8px 0 4px 0; }
.muhafiz-sim-row strong { font-family: var(--mz-mono); color: var(--mz-text); }
.muhafiz-sim-track { height: 8px; border-radius: 4px; background: var(--mz-bg); border: 1px solid var(--mz-border); overflow: hidden; }
.muhafiz-sim-fill { height: 100%; background: var(--mz-accent); }
.muhafiz-chip-row { display: flex; flex-wrap: wrap; gap: 8px; margin: 12px 0; }
.muhafiz-link { font-size: 14px; font-weight: 600; color: var(--mz-accent-text); text-decoration: underline; text-underline-offset: 3px; }

/* ------------------------------------------------- sidebar legend -- */
.muhafiz-legend-row {
  display: grid; grid-template-columns: auto minmax(0, 1fr); align-items: center; gap: 8px;
  padding: 8px; margin: 0 0 8px 0; border-radius: var(--mz-r-chip);
  border: 1px solid var(--mz-border); background: var(--mz-surface); font-size: 12px;
}
.muhafiz-legend-row .muhafiz-chip { justify-self: start; }
.muhafiz-legend-rule { color: var(--mz-text-muted); text-align: right; }

/* ---------------------------------------------------- disclaimer -- */
.muhafiz-disclaimer {
  display: flex; gap: 8px; align-items: flex-start; padding: 12px 16px; margin: 16px 0 0 0;
  border-radius: var(--mz-r-card); border: 1px solid var(--mz-medium); background: var(--mz-medium-bg);
  font-size: 12px; line-height: 1.5; color: var(--mz-text-2);
}
.muhafiz-disclaimer .muhafiz-svg { color: var(--mz-medium); flex: none; margin-top: 2px; }
.muhafiz-disclaimer strong { color: var(--mz-medium-text); }

/* ------------------------------------------------------- responsive -- */
@media (max-width: 1024px) {
  [data-testid="stMainBlockContainer"] { padding-left: 16px !important; padding-right: 16px !important; }
  .muhafiz-span-6 { grid-column: span 12; }
  .muhafiz-span-3 { grid-column: span 6; }
}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] { padding-left: 12px !important; padding-right: 12px !important; }
  .muhafiz-span-3 { grid-column: span 12; }
  .muhafiz-cell { min-height: 0; }
  .muhafiz-steps { grid-template-columns: 1fr; }
  .muhafiz-hero { padding: 16px; }
  .muhafiz-h1 { font-size: 20px; }
  .muhafiz-metrics { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .muhafiz-family-head { grid-template-columns: minmax(0, 1fr) auto; }
  .muhafiz-family-head .muhafiz-chip { width: auto; }
}

/* Motion: hover/focus transitions only, and none when reduced motion is asked for */
@media (prefers-reduced-motion: reduce) {
  .stApp *, .stApp *::before, .stApp *::after { transition: none !important; animation: none !important; }
}
"""


def _scope(css: str) -> str:
    """Prefix every ``.muhafiz-*`` selector with ``.stApp``.

    Streamlit styles Markdown elements with ``.st-emotion-cache-x h2`` style
    selectors (specificity 0,1,1). ``.stApp .muhafiz-h2`` (0,2,0) wins without
    ``!important`` and keeps every custom rule scoped inside the app root.
    """
    def fix(match: "re.Match[str]") -> str:
        head = match.group(1)
        if head.lstrip().startswith("@"):
            return match.group(0)
        parts = [f".stApp {p.strip()}" if p.strip().startswith(".muhafiz") else p.strip() for p in head.split(",")]
        lead = head[: len(head) - len(head.lstrip())]
        return lead + ", ".join(parts) + " {"

    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)  # comments would hide the first selector
    return re.sub(r"([^{}]+)\{", fix, css)


def get_css() -> str:
    """Return the complete <style> block (tokens resolved for both themes)."""
    return "<style>" + _scope(_CSS_BODY.replace("__TOKENS__", _token_block())) + "</style>"
