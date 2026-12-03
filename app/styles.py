"""Centralized stylesheet for the Muhafiz.sol security operations console.

All custom component rules are scoped under ``.muhafiz-`` classes so they do
not leak into unrelated DOM nodes. Native Streamlit containers and widgets are
harmonized using documented ``data-testid`` selectors; note that Streamlit
upgrades could rename internal ``data-testid`` or ``[data-baseweb]`` hooks:
  - ``[data-testid="stMainBlockContainer"]`` (main content width & padding)
  - ``[data-testid="stSidebar"]`` (left navigation rail)
  - ``[data-testid="stHeader"]`` / ``[data-testid="stToolbar"]`` (top bar kept
    accessible for Settings / Deploy while hiding ``#MainMenu`` & ``footer``)
  - ``[data-testid="stDecoration"]`` (top coloured strip)
  - ``[data-testid="stFileUploaderDropzone"]`` (drag-and-drop upload surface)
  - ``[data-testid^="stBaseButton"]`` (primary / secondary action buttons)
  - ``[data-testid="stAlertContainer"]``, ``[data-testid="stExpander"]``
  - ``[class*="st-key-muhafiz_card_"]`` (explicitly keyed card containers)
"""

from __future__ import annotations

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500;600&display=swap');

:root {
  --muhafiz-bg: #0B0F14;
  --muhafiz-bg-alt: #0E141B;
  --muhafiz-surface: #111821;
  --muhafiz-surface-2: #16202C;
  --muhafiz-border: #1E2A37;
  --muhafiz-border-strong: #2D3E52;
  --muhafiz-text: #F1F5F9;
  --muhafiz-text-2: #CBD5E1;
  --muhafiz-text-muted: #94A3B8;
  --muhafiz-accent: #38BDF8;
  --muhafiz-accent-hover: #0EA5E9;
  --muhafiz-accent-soft: rgba(56, 189, 248, 0.12);

  /* Strict risk colour semantics */
  --muhafiz-low: #22C55E;
  --muhafiz-low-text: #86EFAC;
  --muhafiz-low-bg: rgba(34, 197, 94, 0.12);
  --muhafiz-medium: #F59E0B;
  --muhafiz-medium-text: #FCD34D;
  --muhafiz-medium-bg: rgba(245, 158, 11, 0.12);
  --muhafiz-high: #F97316;
  --muhafiz-high-text: #FDBA74;
  --muhafiz-high-bg: rgba(249, 115, 22, 0.14);
  --muhafiz-critical: #EF4444;
  --muhafiz-critical-text: #FCA5A5;
  --muhafiz-critical-bg: rgba(239, 68, 68, 0.14);

  /* Code highlighting palette (dark-first) */
  --muhafiz-code-bg: #090D12;
  --muhafiz-code-kw: #7DD3FC;
  --muhafiz-code-type: #34D399;
  --muhafiz-code-str: #FDE68A;
  --muhafiz-code-num: #FDBA74;
  --muhafiz-code-cmt: #64748B;

  --muhafiz-font: 'Inter', -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, 'Helvetica Neue', sans-serif;
  --muhafiz-mono: 'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, Consolas, 'Liberation Mono', monospace;
  --muhafiz-ease: 180ms cubic-bezier(0.2, 0.8, 0.2, 1);
}

/* Secondary high-contrast light theme variant when activated via Streamlit theme or System light helper */
[data-theme="light"] .stApp,
.stApp:has(.muhafiz-theme-light) {
  --muhafiz-bg: #F8FAFC;
  --muhafiz-bg-alt: #F1F5F9;
  --muhafiz-surface: #FFFFFF;
  --muhafiz-surface-2: #F1F5F9;
  --muhafiz-border: #CBD5E1;
  --muhafiz-border-strong: #94A3B8;
  --muhafiz-text: #0F172A;
  --muhafiz-text-2: #334155;
  --muhafiz-text-muted: #475569;
  --muhafiz-accent: #0284C7;
  --muhafiz-accent-hover: #0369A1;
  --muhafiz-accent-soft: rgba(2, 132, 199, 0.10);

  --muhafiz-low: #22C55E;
  --muhafiz-low-text: #15803D;
  --muhafiz-low-bg: rgba(34, 197, 94, 0.12);
  --muhafiz-medium: #F59E0B;
  --muhafiz-medium-text: #92400E;
  --muhafiz-medium-bg: rgba(245, 158, 11, 0.14);
  --muhafiz-high: #F97316;
  --muhafiz-high-text: #9A3412;
  --muhafiz-high-bg: rgba(249, 115, 22, 0.13);
  --muhafiz-critical: #EF4444;
  --muhafiz-critical-text: #991B1B;
  --muhafiz-critical-bg: rgba(239, 68, 68, 0.12);

  --muhafiz-code-bg: #F1F5F9;
  --muhafiz-code-kw: #0369A1;
  --muhafiz-code-type: #047857;
  --muhafiz-code-str: #B45309;
  --muhafiz-code-num: #C2410C;
  --muhafiz-code-cmt: #64748B;
}

/* System light preference support when user selects Auto / System theme */
@media (prefers-color-scheme: light) {
  .stApp:has(.muhafiz-theme-auto) {
    --muhafiz-bg: #F8FAFC;
    --muhafiz-bg-alt: #F1F5F9;
    --muhafiz-surface: #FFFFFF;
    --muhafiz-surface-2: #F1F5F9;
    --muhafiz-border: #CBD5E1;
    --muhafiz-border-strong: #94A3B8;
    --muhafiz-text: #0F172A;
    --muhafiz-text-2: #334155;
    --muhafiz-text-muted: #475569;
    --muhafiz-accent: #0284C7;
    --muhafiz-accent-hover: #0369A1;
    --muhafiz-accent-soft: rgba(2, 132, 199, 0.10);

    --muhafiz-low: #22C55E;
    --muhafiz-low-text: #15803D;
    --muhafiz-low-bg: rgba(34, 197, 94, 0.12);
    --muhafiz-medium: #F59E0B;
    --muhafiz-medium-text: #92400E;
    --muhafiz-medium-bg: rgba(245, 158, 11, 0.14);
    --muhafiz-high: #F97316;
    --muhafiz-high-text: #9A3412;
    --muhafiz-high-bg: rgba(249, 115, 22, 0.13);
    --muhafiz-critical: #EF4444;
    --muhafiz-critical-text: #991B1B;
    --muhafiz-critical-bg: rgba(239, 68, 68, 0.12);

    --muhafiz-code-bg: #F1F5F9;
    --muhafiz-code-kw: #0369A1;
    --muhafiz-code-type: #047857;
    --muhafiz-code-str: #B45309;
    --muhafiz-code-num: #C2410C;
    --muhafiz-code-cmt: #64748B;
  }
}

/* Global typography & shell */
html, body, .stApp, [data-testid="stSidebar"], button, input, textarea, select {
  font-family: var(--muhafiz-font);
}
.stApp {
  background-color: var(--muhafiz-bg);
  color: var(--muhafiz-text);
}
.stApp:has(.muhafiz-theme-light) [data-testid="stSidebar"],
[data-theme="light"] [data-testid="stSidebar"] {
  background-color: var(--muhafiz-bg-alt);
  border-right: 1px solid var(--muhafiz-border);
}
.stApp:has(.muhafiz-theme-light) [data-testid="stMarkdownContainer"],
.stApp:has(.muhafiz-theme-light) [data-testid="stWidgetLabel"] p,
.stApp:has(.muhafiz-theme-light) [data-testid="stMetricValue"],
.stApp:has(.muhafiz-theme-light) [data-testid="stMetricLabel"],
.stApp:has(.muhafiz-theme-light) [data-baseweb="select"] *,
.stApp:has(.muhafiz-theme-light) [data-testid="stExpander"] summary,
.stApp:has(.muhafiz-theme-light) [data-baseweb="tab"] p {
  color: var(--muhafiz-text);
}
.stApp:has(.muhafiz-theme-light) [data-testid="stHeader"] {
  background: var(--muhafiz-bg) !important;
}
@media (prefers-color-scheme: light) {
  .stApp:has(.muhafiz-theme-auto) [data-testid="stSidebar"] {
    background-color: var(--muhafiz-bg-alt);
    border-right: 1px solid var(--muhafiz-border);
  }
  .stApp:has(.muhafiz-theme-auto) [data-testid="stMarkdownContainer"],
  .stApp:has(.muhafiz-theme-auto) [data-testid="stWidgetLabel"] p {
    color: var(--muhafiz-text);
  }
}

/* Keep Deploy / Settings toolbar reachable, hide clutter menu + footer + strip */
#MainMenu, footer, [data-testid="stDecoration"] {
  display: none !important;
}
[data-testid="stHeader"] {
  background: transparent !important;
  height: 2.5rem;
}
[data-testid="stMainBlockContainer"] {
  max-width: 1320px;
  padding-top: 16px !important;
  padding-bottom: 40px !important;
  padding-left: 24px !important;
  padding-right: 24px !important;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
  border-right: 1px solid var(--muhafiz-border);
}
[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
  color: var(--muhafiz-text-muted) !important;
  font-size: 12px;
  line-height: 1.5;
}

/* Borders on keyed containers */
[class*="st-key-muhafiz_card_"] {
  background: var(--muhafiz-surface);
  border: 1px solid var(--muhafiz-border) !important;
  border-radius: 12px !important;
  padding: 4px;
}

/* Buttons & inputs */
[data-testid^="stBaseButton"] {
  border-radius: 8px;
  font-weight: 600;
  font-size: 14px;
  transition: background-color var(--muhafiz-ease), border-color var(--muhafiz-ease), color var(--muhafiz-ease);
}
[data-testid="stBaseButton-primary"] {
  background: var(--muhafiz-accent) !important;
  border: 1px solid var(--muhafiz-accent) !important;
  color: #061019 !important;
}
[data-testid="stBaseButton-primary"]:hover:not(:disabled) {
  background: var(--muhafiz-accent-hover) !important;
  border-color: var(--muhafiz-accent-hover) !important;
}
[data-testid="stBaseButton-primary"]:disabled {
  opacity: 0.45 !important;
  cursor: not-allowed !important;
}
[data-testid="stBaseButton-secondary"] {
  background: var(--muhafiz-surface-2) !important;
  border: 1px solid var(--muhafiz-border) !important;
  color: var(--muhafiz-text) !important;
}
[data-testid="stBaseButton-secondary"]:hover:not(:disabled) {
  border-color: var(--muhafiz-accent) !important;
  color: var(--muhafiz-accent) !important;
}

[data-baseweb="textarea"],
[data-baseweb="input"],
[data-baseweb="select"] > div {
  background: var(--muhafiz-code-bg) !important;
  border-color: var(--muhafiz-border) !important;
  border-radius: 8px !important;
  transition: border-color var(--muhafiz-ease), box-shadow var(--muhafiz-ease);
}
[data-baseweb="textarea"]:focus-within,
[data-baseweb="input"]:focus-within,
[data-baseweb="select"] > div:focus-within {
  border-color: var(--muhafiz-accent) !important;
  box-shadow: 0 0 0 2px rgba(56, 189, 248, 0.25) !important;
}
[data-baseweb="textarea"] textarea {
  font-family: var(--muhafiz-mono) !important;
  font-size: 13px !important;
  line-height: 1.55 !important;
  color: var(--muhafiz-text) !important;
}

/* Styled drag-and-drop upload zone */
[data-testid="stFileUploaderDropzone"] {
  background: var(--muhafiz-bg-alt) !important;
  border: 1px dashed var(--muhafiz-border-strong) !important;
  border-radius: 10px !important;
  padding: 16px !important;
  transition: border-color var(--muhafiz-ease), background-color var(--muhafiz-ease);
}
[data-testid="stFileUploaderDropzone"]:hover {
  border-color: var(--muhafiz-accent) !important;
  background: var(--muhafiz-accent-soft) !important;
}

/* Tabs & alerts */
[data-baseweb="tab-list"] {
  gap: 8px;
  border-bottom: 1px solid var(--muhafiz-border);
}
[data-baseweb="tab"] p {
  font-size: 14px;
  font-weight: 600;
}
[data-baseweb="tab"][aria-selected="true"] {
  color: var(--muhafiz-accent) !important;
}
[data-testid="stAlertContainer"],
[data-testid="stExpander"] details {
  border-radius: 10px !important;
  border-color: var(--muhafiz-border) !important;
}

/* Keyboard accessibility focus ring on every custom interactive control */
.muhafiz-focusable:focus-visible,
.muhafiz-code:focus-visible,
.muhafiz-btn-link:focus-visible,
button:focus-visible,
a:focus-visible,
[role="tab"]:focus-visible,
summary:focus-visible {
  outline: 2px solid var(--muhafiz-accent) !important;
  outline-offset: 2px !important;
}

/* Hero header */
.muhafiz-hero {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 16px;
  padding: 16px 20px;
  margin-bottom: 16px;
  background: var(--muhafiz-surface);
  border: 1px solid var(--muhafiz-border);
  border-radius: 12px;
}
.muhafiz-hero-left {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  min-width: 0;
}
.muhafiz-logo-mark {
  width: 40px;
  height: 40px;
  border-radius: 10px;
  background: var(--muhafiz-accent-soft);
  border: 1px solid var(--muhafiz-border-strong);
  display: inline-flex;
  align-items: center;
  justify-content: center;
  color: var(--muhafiz-accent);
  flex: none;
}
.muhafiz-eyebrow {
  font-size: 11px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.08em;
  color: var(--muhafiz-text-muted);
  margin: 0 0 2px 0;
}
.muhafiz-hero-title {
  font-size: 24px;
  font-weight: 700;
  line-height: 1.2;
  letter-spacing: -0.02em;
  color: var(--muhafiz-text);
  margin: 0;
}
.muhafiz-hero-tag {
  font-size: 14px;
  line-height: 1.45;
  color: var(--muhafiz-text-2);
  margin: 4px 0 0 0;
}
.muhafiz-hero-right {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.muhafiz-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  font-family: var(--muhafiz-mono);
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  color: var(--muhafiz-text-2);
}
.muhafiz-pill-accent {
  border-color: var(--muhafiz-accent);
  color: var(--muhafiz-accent);
  background: var(--muhafiz-accent-soft);
}
.muhafiz-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--muhafiz-low);
  display: inline-block;
}

/* Section headers & editor stats strip */
.muhafiz-section-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 8px;
}
.muhafiz-section-title {
  font-size: 16px;
  font-weight: 600;
  color: var(--muhafiz-text);
  margin: 0;
}
.muhafiz-meta-bar {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  align-items: center;
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  color: var(--muhafiz-text-muted);
  margin-top: 4px;
}
.muhafiz-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  border-radius: 6px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid var(--muhafiz-border);
  background: var(--muhafiz-surface-2);
  color: var(--muhafiz-text-2);
}
.muhafiz-chip-low {
  color: var(--muhafiz-low-text);
  background: var(--muhafiz-low-bg);
  border-color: var(--muhafiz-low);
}
.muhafiz-chip-medium {
  color: var(--muhafiz-medium-text);
  background: var(--muhafiz-medium-bg);
  border-color: var(--muhafiz-medium);
}
.muhafiz-chip-high {
  color: var(--muhafiz-high-text);
  background: var(--muhafiz-high-bg);
  border-color: var(--muhafiz-high);
}
.muhafiz-chip-critical {
  color: var(--muhafiz-critical-text);
  background: var(--muhafiz-critical-bg);
  border-color: var(--muhafiz-critical);
}

/* Sample cards metadata */
.muhafiz-sample-card {
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  border-radius: 10px;
  padding: 12px;
  margin-bottom: 8px;
  transition: border-color var(--muhafiz-ease);
}
.muhafiz-sample-card.muhafiz-active {
  border-color: var(--muhafiz-accent);
  background: var(--muhafiz-accent-soft);
}
.muhafiz-sample-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 4px;
}
.muhafiz-sample-name {
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  font-weight: 600;
  color: var(--muhafiz-text);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.muhafiz-sample-desc {
  font-size: 12px;
  line-height: 1.45;
  color: var(--muhafiz-text-muted);
  margin: 0;
}

/* Three-step empty / first-run onboarding strip */
.muhafiz-onboard {
  background: var(--muhafiz-surface);
  border: 1px solid var(--muhafiz-border);
  border-radius: 12px;
  padding: 20px;
  margin-top: 12px;
}
.muhafiz-onboard-head {
  font-size: 15px;
  font-weight: 600;
  color: var(--muhafiz-text);
  margin: 0 0 12px 0;
}
.muhafiz-steps-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 12px;
}
.muhafiz-step-card {
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  border-radius: 10px;
  padding: 14px;
}
.muhafiz-step-num {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 22px;
  height: 22px;
  border-radius: 6px;
  background: var(--muhafiz-accent-soft);
  border: 1px solid var(--muhafiz-accent);
  color: var(--muhafiz-accent);
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  font-weight: 700;
  margin-bottom: 8px;
}
.muhafiz-step-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--muhafiz-text);
  margin: 0 0 4px 0;
}
.muhafiz-step-body {
  font-size: 13px;
  line-height: 1.5;
  color: var(--muhafiz-text-muted);
  margin: 0;
}

/* Summary KPI row & risk badge */
.muhafiz-badge {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 16px;
  border-radius: 12px;
  border: 1px solid var(--muhafiz-border);
  height: 100%;
}
.muhafiz-badge-title {
  font-size: 20px;
  font-weight: 700;
  line-height: 1.2;
}
.muhafiz-badge-text {
  font-size: 13px;
  line-height: 1.5;
  color: var(--muhafiz-text-2);
  margin-top: 6px;
}
.muhafiz-tone-low {
  background: var(--muhafiz-low-bg);
  border-color: var(--muhafiz-low);
}
.muhafiz-tone-low .muhafiz-badge-title,
.muhafiz-tone-low .muhafiz-svg { color: var(--muhafiz-low); }

.muhafiz-tone-medium {
  background: var(--muhafiz-medium-bg);
  border-color: var(--muhafiz-medium);
}
.muhafiz-tone-medium .muhafiz-badge-title,
.muhafiz-tone-medium .muhafiz-svg { color: var(--muhafiz-medium); }

.muhafiz-tone-high {
  background: var(--muhafiz-high-bg);
  border-color: var(--muhafiz-high);
}
.muhafiz-tone-high .muhafiz-badge-title,
.muhafiz-tone-high .muhafiz-svg { color: var(--muhafiz-high); }

.muhafiz-tone-critical {
  background: var(--muhafiz-critical-bg);
  border-color: var(--muhafiz-critical);
}
.muhafiz-tone-critical .muhafiz-badge-title,
.muhafiz-tone-critical .muhafiz-svg { color: var(--muhafiz-critical); }

.muhafiz-kpi-box {
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  border-radius: 12px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  text-align: center;
  height: 100%;
}
.muhafiz-kpi-num {
  font-size: 28px;
  font-weight: 700;
  font-family: var(--muhafiz-mono);
  line-height: 1.1;
  color: var(--muhafiz-text);
}
.muhafiz-kpi-label {
  font-size: 12px;
  font-weight: 600;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  color: var(--muhafiz-text-muted);
  margin-top: 6px;
}
.muhafiz-kpi-sub {
  font-size: 12px;
  color: var(--muhafiz-text-2);
  margin-top: 4px;
}

/* Sorted weakness family cards */
.muhafiz-family-card {
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  border-left: 3px solid var(--muhafiz-border-strong);
  border-radius: 10px;
  padding: 12px 14px;
  margin-bottom: 8px;
  transition: border-color var(--muhafiz-ease);
}
.muhafiz-family-card.muhafiz-flag-card {
  border-color: rgba(239, 68, 68, 0.35);
  border-left-color: var(--muhafiz-critical);
}
.muhafiz-family-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  margin-bottom: 6px;
}
.muhafiz-family-name {
  font-size: 14px;
  font-weight: 600;
  color: var(--muhafiz-text);
}
.muhafiz-family-stats {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  color: var(--muhafiz-text-2);
}
.muhafiz-track {
  position: relative;
  height: 8px;
  background: var(--muhafiz-bg);
  border: 1px solid var(--muhafiz-border);
  border-radius: 6px;
  margin-bottom: 6px;
  overflow: visible;
}
.muhafiz-fill {
  height: 100%;
  border-radius: 6px;
  background: var(--muhafiz-accent);
}
.muhafiz-fill-flagged {
  background: var(--muhafiz-critical);
}
.muhafiz-tick {
  position: absolute;
  top: -3px;
  width: 2px;
  height: 14px;
  background: var(--muhafiz-text);
  border-radius: 1px;
}
.muhafiz-family-desc {
  font-size: 12px;
  line-height: 1.45;
  color: var(--muhafiz-text-muted);
  margin: 0;
}

/* Syntax-highlighted line-numbered code viewer + occlusion gutters */
.muhafiz-code-wrap {
  background: var(--muhafiz-code-bg);
  border: 1px solid var(--muhafiz-border);
  border-radius: 10px;
  overflow: hidden;
}
.muhafiz-code-head {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: var(--muhafiz-surface-2);
  border-bottom: 1px solid var(--muhafiz-border);
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  color: var(--muhafiz-text-muted);
}
.muhafiz-code {
  font-family: var(--muhafiz-mono);
  font-size: 13px;
  line-height: 1.6;
  max-height: 520px;
  overflow: auto;
  padding: 8px 0;
}
.muhafiz-line {
  display: flex;
  align-items: flex-start;
  white-space: pre;
  padding: 0 12px 0 0;
  border-left: 3px solid transparent;
}
.muhafiz-line:hover {
  background: rgba(56, 189, 248, 0.06);
}
.muhafiz-line.muhafiz-hl {
  background: var(--muhafiz-high-bg);
  border-left-color: var(--muhafiz-high);
}
.muhafiz-line.muhafiz-hl-critical {
  background: var(--muhafiz-critical-bg);
  border-left-color: var(--muhafiz-critical);
}
.muhafiz-ln {
  min-width: 3.4em;
  text-align: right;
  padding: 0 12px 0 8px;
  color: var(--muhafiz-text-muted);
  user-select: none;
  flex: none;
}
.muhafiz-src {
  color: var(--muhafiz-text);
  flex: 1;
}
.muhafiz-tok-kw { color: var(--muhafiz-code-kw); font-weight: 500; }
.muhafiz-tok-type { color: var(--muhafiz-code-type); }
.muhafiz-tok-str { color: var(--muhafiz-code-str); }
.muhafiz-tok-num { color: var(--muhafiz-code-num); }
.muhafiz-tok-cmt { color: var(--muhafiz-code-cmt); font-style: italic; }
.muhafiz-line-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  margin-right: 8px;
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
  background: var(--muhafiz-surface);
  border: 1px solid var(--muhafiz-high);
  color: var(--muhafiz-high-text);
  flex: none;
}
.muhafiz-line.muhafiz-hl-critical .muhafiz-line-pill {
  border-color: var(--muhafiz-critical);
  color: var(--muhafiz-critical-text);
}

/* Editor compact line-numbered preview */
.muhafiz-editor-preview {
  background: var(--muhafiz-code-bg);
  border: 1px solid var(--muhafiz-border);
  border-radius: 8px;
  max-height: 220px;
  overflow: auto;
  font-family: var(--muhafiz-mono);
  font-size: 12px;
  line-height: 1.5;
  padding: 6px 0;
  margin-top: 8px;
}

/* Similar contracts cards */
.muhafiz-sim-card {
  background: var(--muhafiz-surface-2);
  border: 1px solid var(--muhafiz-border);
  border-radius: 10px;
  padding: 14px;
  height: 100%;
  transition: border-color var(--muhafiz-ease);
}
.muhafiz-sim-card:hover {
  border-color: var(--muhafiz-border-strong);
}
.muhafiz-sim-title {
  font-size: 14px;
  font-weight: 600;
  color: var(--muhafiz-text);
  margin: 0 0 6px 0;
  word-break: break-word;
}
.muhafiz-sim-bar-track {
  height: 6px;
  background: var(--muhafiz-bg);
  border-radius: 6px;
  overflow: hidden;
  margin: 6px 0 8px 0;
}
.muhafiz-sim-bar-fill {
  height: 100%;
  background: var(--muhafiz-accent);
  border-radius: 6px;
}
.muhafiz-chip-row {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin: 8px 0;
}

/* Status, loading & error banners */
.muhafiz-status-banner {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 8px;
  border: 1px solid var(--muhafiz-low);
  background: var(--muhafiz-low-bg);
  color: var(--muhafiz-text);
  font-size: 13px;
  font-weight: 500;
  margin: 8px 0 12px 0;
}
.muhafiz-error-box {
  display: flex;
  gap: 12px;
  align-items: flex-start;
  padding: 14px 16px;
  border-radius: 10px;
  border: 1px solid var(--muhafiz-critical);
  background: var(--muhafiz-critical-bg);
  color: var(--muhafiz-text);
  margin: 8px 0 12px 0;
}
.muhafiz-error-title {
  font-size: 14px;
  font-weight: 700;
  color: var(--muhafiz-critical-text);
  margin: 0 0 2px 0;
}
.muhafiz-error-body {
  font-size: 13px;
  line-height: 1.5;
  color: var(--muhafiz-text-2);
  margin: 0;
}
.muhafiz-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  text-align: center;
  gap: 8px;
  padding: 28px 16px;
  border-radius: 10px;
  border: 1px dashed var(--muhafiz-border-strong);
  background: var(--muhafiz-surface-2);
  color: var(--muhafiz-text-2);
}

/* Sidebar legend rows */
.muhafiz-legend-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 6px 8px;
  border-radius: 6px;
  border: 1px solid var(--muhafiz-border);
  background: var(--muhafiz-surface);
  font-size: 12px;
  margin-bottom: 6px;
}
.muhafiz-legend-left {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-weight: 600;
  color: var(--muhafiz-text);
}
.muhafiz-legend-rule {
  color: var(--muhafiz-text-muted);
  font-size: 11px;
  text-align: right;
}

/* Responsive layout adjustments */
@media (max-width: 1024px) {
  [data-testid="stMainBlockContainer"] {
    padding-left: 16px !important;
    padding-right: 16px !important;
  }
  .muhafiz-steps-grid {
    grid-template-columns: 1fr;
  }
}
@media (max-width: 640px) {
  [data-testid="stMainBlockContainer"] {
    padding-left: 12px !important;
    padding-right: 12px !important;
    padding-top: 40px !important;
  }
  .muhafiz-hero {
    padding: 14px;
  }
  .muhafiz-hero-title {
    font-size: 20px;
  }
  .muhafiz-code {
    font-size: 12px;
  }
}

/* Respect reduced motion */
@media (prefers-reduced-motion: reduce) {
  * {
    transition: none !important;
    animation: none !important;
  }
}
</style>
"""


def get_css() -> str:
    """Return the centralized Muhafiz.sol CSS block."""
    return CSS
