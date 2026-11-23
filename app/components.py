"""
Muhafiz.sol - rendering helpers for the Streamlit app (blueprint P3.3).

Everything here produces small, self-contained HTML snippets so the result page
stays readable for non-technical users: a risk badge with icon + words (never
colour alone), probability bars with the decision threshold marked, and a code
viewer with line numbers and highlighted lines.
"""

from __future__ import annotations

import html
import json
from datetime import datetime
from typing import Dict, List, Optional

MAX_UPLOAD_MB = 2
# Lines whose removal lowers the probability by less than this are not shown as "highlighted":
# on a clean contract every drop is ~0 and ranking them would suggest a reason that is not there.
MIN_SHOWN_DROP = 0.01


class UploadTooLarge(ValueError):
    pass


def read_upload(upload, max_mb: float = MAX_UPLOAD_MB) -> str:
    """Bytes of an uploaded file -> text, exactly as the app scans it (F1)."""
    data = upload.getvalue()
    if len(data) > max_mb * 1024 * 1024:
        raise UploadTooLarge(f"The file is larger than {max_mb:g} MB.")
    return data.decode("utf-8", errors="replace")


# Plain-language meaning of every label family the model may use (blueprint 5).
CLASS_INFO: Dict[str, Dict[str, str]] = {
    "reentrancy": {
        "title": "Reentrancy",
        "plain": "Money is sent out before the contract updates its own records, so an attacker can ask "
                 "again and again before the balance changes - like a shopkeeper who pays a refund before "
                 "crossing it out of the ledger.",
        "fix": "Update balances first, then send money (checks-effects-interactions), or add a reentrancy lock.",
    },
    "access-control": {
        "title": "Access control",
        "plain": "A sensitive action (moving funds, destroying the contract, changing the owner) may be "
                 "usable by anyone, or the permission check relies on tx.origin.",
        "fix": "Restrict sensitive functions with an owner/role check based on msg.sender.",
    },
    "unchecked-calls": {
        "title": "Unchecked calls",
        "plain": "The contract sends money or calls another contract but never checks whether that worked, "
                 "so it may carry on as if a failed payment succeeded.",
        "fix": "Check the return value of call/send (or use transfer / require(success)).",
    },
    "arithmetic": {
        "title": "Arithmetic (divide before multiply)",
        "plain": "A calculation divides before it multiplies, which silently throws away precision and can "
                 "produce wrong amounts.",
        "fix": "Multiply first and divide last, or use a fixed-point maths library.",
    },
    "bad-randomness": {
        "title": "Bad randomness",
        "plain": "A 'random' number is derived from block data (time, block hash) that miners can see or "
                 "nudge, so outcomes such as lottery winners can be predicted or influenced.",
        "fix": "Use a verifiable randomness source (e.g. a VRF oracle) or a commit-reveal scheme.",
    },
    "locked-ether": {
        "title": "Locked ether",
        "plain": "The contract can receive ether but has no way to send it out again, so funds can get stuck.",
        "fix": "Add a guarded withdraw function, or reject payments the contract cannot handle.",
    },
    "double-spending": {
        "title": "msg.value / delegatecall in a loop",
        "plain": "The same payment value is reused inside a loop, so one payment can be counted several times.",
        "fix": "Track the amount spent inside the loop instead of reusing msg.value.",
    },
    "other": {
        "title": "Other weaknesses",
        "plain": "A mix of less common issues flagged by the training labels (uninitialised storage, strict "
                 "equality on balances, hidden backdoors and similar).",
        "fix": "Review the highlighted lines manually.",
    },
}

# "word" and "text" also appear in the downloadable report, so they are unchanged.
RISK_STYLE = {
    "low": {"icon": "check_circle", "word": "Low risk", "tone": "success",
            "text": "No weakness type reached its alert level. This is NOT a guarantee that the contract is safe."},
    "medium": {"icon": "warning", "word": "Medium risk", "tone": "warning",
               "text": "At least one weakness type reached its alert level. Review the highlighted lines."},
    "high": {"icon": "error", "word": "High risk", "tone": "error",
             "text": "At least one weakness type is far above its alert level. Fix the highlighted code "
                     "and get a professional review before deploying."},
}

def icon_svg(name: str, size: int = 20, label: Optional[str] = None) -> str:
    """Material icon via the Material Symbols font Streamlit already ships (st.html strips inline SVG).
    Decorative unless a label is given (then it is announced to screen readers)."""
    aria = f'role="img" aria-label="{html.escape(label)}"' if label else 'aria-hidden="true"'
    return f'<span class="mz-icon" style="font-size:{size}px" {aria}>{html.escape(name)}</span>'


# One style block for the whole app: every colour is a token on :root (change the palette in one place).
STYLE = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700&display=swap');
:root {
  --mz-primary: #2563EB; --mz-primary-hover: #1D4ED8; --mz-primary-soft: #EFF6FF;
  --mz-text: #0F172A; --mz-text-2: #475569; --mz-text-muted: #64748B;
  --mz-bg: #F8FAFC; --mz-surface: #FFFFFF; --mz-border: #E2E8F0; --mz-head: #F1F5F9;
  --mz-success: #059669; --mz-success-bg: #ECFDF5;
  --mz-warning: #B45309; --mz-warning-bg: #FFFBEB;
  --mz-error: #B91C1C; --mz-error-bg: #FEF2F2;
  --mz-teal: #0D9488; --mz-neutral: #64748B;
  --mz-font: 'Inter', -apple-system, 'Segoe UI', Roboto, 'Helvetica Neue', Arial, sans-serif;
  --mz-mono: ui-monospace, SFMono-Regular, Consolas, 'Liberation Mono', monospace;
  --mz-ease: cubic-bezier(0.4, 0, 0.2, 1);
  --mz-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
html, body, .stApp, [data-testid="stSidebar"], button, input, textarea, select { font-family: var(--mz-font); }
.stApp { background: var(--mz-bg); color: var(--mz-text); }

/* layout: content capped at 1200px, centred; minimal header */
[data-testid="stMainBlockContainer"] { max-width: 1200px; padding-top: 32px; padding-bottom: 48px; }
#MainMenu, footer, [data-testid="stDecoration"] { display: none; }
[data-testid="stHeader"] { background: transparent; }

/* typography */
.stMarkdown h1, [data-testid="stHeading"] h1 { font-size: 28px; font-weight: 700; line-height: 1.2;
  letter-spacing: -0.01em; color: var(--mz-text); padding: 0 0 8px 0; }
.stMarkdown h2, .stMarkdown h3, [data-testid="stHeading"] h2, [data-testid="stHeading"] h3 {
  font-size: 20px; font-weight: 600; line-height: 1.3; color: var(--mz-text); padding: 0 0 8px 0; }
.stMarkdown h4 { font-size: 16px; font-weight: 600; color: var(--mz-text); }
[data-testid="stMarkdownContainer"] p, [data-testid="stMarkdownContainer"] li { font-size: 15px; line-height: 1.6; }
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] * { font-size: 13px;
  color: var(--mz-text-muted) !important; opacity: 1 !important; }
.mz-icon { font-family: 'Material Symbols Rounded'; font-weight: normal; font-style: normal; line-height: 1;
  letter-spacing: normal; text-transform: none; white-space: nowrap; direction: ltr; display: inline-block;
  -webkit-font-feature-settings: 'liga'; font-feature-settings: 'liga'; -webkit-font-smoothing: antialiased;
  user-select: none; vertical-align: middle; }
[data-testid="stWidgetLabel"] p { font-size: 14px; font-weight: 600; color: var(--mz-text); }
.mz-lead { font-size: 15px; line-height: 1.6; color: var(--mz-text-2); margin: 0 0 24px 0; max-width: 72ch; }
.mz-eyebrow { font-size: 13px; font-weight: 600; color: var(--mz-text-muted); letter-spacing: 0.04em;
  text-transform: uppercase; margin: 0 0 4px 0; }

/* cards: bordered containers whose key starts with card_ */
[class*="st-key-card_"] { background: var(--mz-surface); border-radius: 12px !important; box-shadow: var(--mz-shadow); }

/* buttons */
[data-testid^="stBaseButton"] { border-radius: 8px; font-weight: 600;
  transition: background-color 200ms var(--mz-ease), border-color 200ms var(--mz-ease), color 200ms var(--mz-ease); }
[data-testid="stBaseButton-primary"] { background: var(--mz-primary); border-color: var(--mz-primary); color: #FFFFFF; }
[data-testid="stBaseButton-primary"]:hover { background: var(--mz-primary-hover); border-color: var(--mz-primary-hover); }
[data-testid="stBaseButton-secondary"] { background: var(--mz-surface); border: 1px solid var(--mz-border); color: var(--mz-text); }
[data-testid="stBaseButton-secondary"]:hover { border-color: var(--mz-primary); color: var(--mz-primary); }

/* inputs: outline border, 2px primary focus ring at 20 % */
[data-baseweb="textarea"], [data-baseweb="input"], [data-baseweb="select"] > div, [data-testid="stFileUploaderDropzone"] {
  border-radius: 8px; transition: border-color 200ms var(--mz-ease), box-shadow 200ms var(--mz-ease); }
[data-baseweb="textarea"]:focus-within, [data-baseweb="input"]:focus-within, [data-baseweb="select"] > div:focus-within {
  border-color: var(--mz-primary); box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.2); }
textarea { font-family: var(--mz-mono) !important; font-size: 13px !important; }

/* keyboard focus is always visible */
button:focus-visible, a:focus-visible, [role="tab"]:focus-visible, summary:focus-visible, [tabindex]:focus-visible {
  outline: 2px solid var(--mz-primary); outline-offset: 2px; }

/* tabs and alerts */
[data-baseweb="tab"] p { font-size: 15px; font-weight: 600; }
[data-testid="stAlertContainer"] { border-radius: 8px; }
[data-testid="stExpander"] details { border-radius: 8px; }
a { color: var(--mz-primary); }

/* risk badge */
.mz-badge { display: flex; gap: 12px; align-items: flex-start; padding: 16px; border-radius: 12px; border: 1px solid; }
.mz-badge .mz-icon { flex: none; margin-top: 2px; }
.mz-badge-title { font-size: 20px; font-weight: 700; line-height: 1.2; }
.mz-badge-text { font-size: 15px; line-height: 1.6; color: var(--mz-text); margin-top: 4px; }
.mz-tone-success { background: var(--mz-success-bg); border-color: var(--mz-success); }
.mz-tone-success .mz-badge-title, .mz-tone-success .mz-icon { color: var(--mz-success); }
.mz-tone-warning { background: var(--mz-warning-bg); border-color: var(--mz-warning); }
.mz-tone-warning .mz-badge-title, .mz-tone-warning .mz-icon { color: var(--mz-warning); }
.mz-tone-error { background: var(--mz-error-bg); border-color: var(--mz-error); }
.mz-tone-error .mz-badge-title, .mz-tone-error .mz-icon { color: var(--mz-error); }

/* probability bars */
.mz-bars { display: flex; flex-direction: column; gap: 12px; container-type: inline-size; }
.mz-bar-row { display: grid; grid-template-columns: minmax(96px, 200px) minmax(96px, 1fr) auto; gap: 12px;
  align-items: center; }
.mz-bar-label { font-size: 15px; font-weight: 600; color: var(--mz-text); }
.mz-bar-track { position: relative; height: 12px; background: var(--mz-head); border-radius: 6px; }
.mz-bar-fill { height: 100%; border-radius: 6px; background: var(--mz-primary); }
.mz-bar-fill.mz-flag { background: var(--mz-error); }
.mz-bar-tick { position: absolute; top: -4px; width: 2px; height: 20px; background: var(--mz-text); border-radius: 1px; }
.mz-bar-value { text-align: right; font-variant-numeric: tabular-nums; font-size: 15px; color: var(--mz-text); }
.mz-bar-status { display: inline-flex; align-items: center; gap: 4px; font-size: 13px; color: var(--mz-text-muted); }
.mz-bar-status.mz-flag { color: var(--mz-error); font-weight: 600; }
.mz-legend { font-size: 13px; color: var(--mz-text-muted); margin-top: 16px; line-height: 1.5; }
/* stack label + value above the bar whenever the bars' own column is narrow (sidebar open, phones) */
@container (max-width: 560px) {
  .mz-bar-row { grid-template-columns: 1fr auto; row-gap: 4px; }
  .mz-bar-track { grid-column: 1 / -1; grid-row: 2; }
}
@media (max-width: 640px) {
  .mz-bar-row { grid-template-columns: 1fr auto; row-gap: 4px; }
  .mz-bar-track { grid-column: 1 / -1; grid-row: 2; }
}

/* code viewer */
.mz-code { font-family: var(--mz-mono); font-size: 13px; line-height: 1.5; background: var(--mz-surface);
  border: 1px solid var(--mz-border); border-radius: 8px; padding: 8px 0; max-height: 520px; overflow: auto; }
.mz-line { display: flex; white-space: pre; border-left: 4px solid transparent; }
.mz-line.mz-hl { background: var(--mz-warning-bg); border-left-color: var(--mz-warning); }
.mz-ln { color: var(--mz-text-muted); min-width: 3.2em; text-align: right; padding-right: 12px; user-select: none; }
.mz-rank { color: var(--mz-warning); font-weight: 700; padding-right: 8px; }
.mz-gap, .mz-note { color: var(--mz-text-muted); padding: 4px 8px; font-size: 13px; }

/* status lines and empty states */
.mz-status { display: flex; align-items: center; gap: 8px; font-size: 15px; color: var(--mz-text); margin: 0 0 16px 0; }
.mz-status .mz-icon { color: var(--mz-success); }
.mz-empty { display: flex; flex-direction: column; align-items: center; text-align: center; gap: 8px;
  padding: 48px 16px; color: var(--mz-text-2); }
.mz-empty .mz-icon { color: var(--mz-neutral); }
.mz-empty p { margin: 0; font-size: 15px; max-width: 48ch; }

/* motion: confirms changes only; never longer than 400ms; off for reduced motion */
@media (prefers-reduced-motion: no-preference) {
  @keyframes mz-reveal { from { opacity: 0; transform: translateY(6px); } to { opacity: 1; transform: none; } }
  [class*="st-key-card_result"] { animation: mz-reveal 300ms ease-out both; }
  [class*="st-key-card_result_where"] { animation-delay: 60ms; }
  [class*="st-key-card_result_similar"] { animation-delay: 120ms; }
  [class*="st-key-card_result_download"] { animation-delay: 180ms; }
}
</style>
"""


def style_block() -> str:
    return STYLE


def status_line(text: str) -> str:
    """Short success line shown once results are ready (icon + words, never colour alone)."""
    return f'<div class="mz-status" role="status">{icon_svg("check_circle", 20)}<span>{html.escape(text)}</span></div>'


def empty_state(icon: str, text: str) -> str:
    return f'<div class="mz-empty">{icon_svg(icon, 40)}<p>{html.escape(text)}</p></div>'

DISCLAIMER = ("Muhafiz.sol is a student research tool and a fast first-pass triage aid. It does not replace a "
              "professional security audit, never certifies that a contract is safe, and is not affiliated with "
              "or approved by PVARA or any regulator.")


def class_title(c: str) -> str:
    return CLASS_INFO.get(c, {"title": c})["title"]


def risk_badge(level: str) -> str:
    s = RISK_STYLE[level]
    return (f'<div class="mz-badge mz-tone-{s["tone"]}" role="status">{icon_svg(s["icon"], 28)}'
            f'<div><div class="mz-badge-title">{s["word"]}</div>'
            f'<div class="mz-badge-text">{html.escape(s["text"])}</div></div></div>')


def probability_bars(result: Dict, order: Optional[List[str]] = None) -> str:
    """Horizontal bars, threshold marked with a dark tick; flagged classes labelled in words and an icon."""
    probs, thr, flags = result["probabilities"], result["thresholds"], result["flags"]
    order = order or sorted(probs, key=lambda c: -probs[c])
    rows = []
    for c in order:
        p, t, f = probs[c], thr[c], flags[c]
        name = html.escape(class_title(c))
        status = (f'<span class="mz-bar-status mz-flag">{icon_svg("warning", 14)}Flagged</span>' if f else
                  '<span class="mz-bar-status">Below alert level</span>')
        rows.append(
            f'<div class="mz-bar-row" role="group" aria-label="{name}: {p:.0%}, alert level {t:.0%}'
            f'{", flagged" if f else ""}">'
            f'<div class="mz-bar-label">{name}</div>'
            f'<div class="mz-bar-track"><div class="mz-bar-fill{" mz-flag" if f else ""}" '
            f'style="width:{p * 100:.1f}%"></div>'
            f'<div class="mz-bar-tick" style="left:calc({t * 100:.1f}% - 1px)"></div></div>'
            f'<div class="mz-bar-value"><b>{p:.0%}</b><br>{status}</div></div>')
    legend = ('<div class="mz-legend">Bar length shows how likely the model thinks this weakness is present. '
              'The dark tick marks the alert level (decision threshold); a red bar has crossed it.</div>')
    return '<div class="mz-bars">' + "".join(rows) + "</div>" + legend


def code_viewer(source: str, highlights: Dict[int, float], max_lines: int = 2500) -> str:
    """Source with line numbers; highlighted lines get a warm background and their rank."""
    lines = source.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    ranked = {ln: i + 1 for i, ln in enumerate(sorted(highlights, key=lambda k: -highlights[k]))}
    show = range(len(lines))
    note = ""
    if len(lines) > max_lines:
        keep = set()
        for ln in highlights or [1]:
            keep.update(range(max(0, ln - 40), min(len(lines), ln + 40)))
        show = sorted(keep)
        note = (f'<div class="mz-note">Long file ({len(lines):,} lines): showing the code around the '
                f'highlighted lines only.</div>')
    out, prev = [], -1
    for i in show:
        if prev != -1 and i != prev + 1:
            out.append('<div class="mz-gap">...</div>')
        prev = i
        ln = i + 1
        txt = html.escape(lines[i]) or "&nbsp;"
        if ln in ranked:
            cls, tag = "mz-line mz-hl", f'<span class="mz-rank">#{ranked[ln]}</span>'
        else:
            cls, tag = "mz-line", ""
        out.append(f'<div class="{cls}"><span class="mz-ln">{ln}</span><span>{tag}{txt}</span></div>')
    return (f'{note}<div class="mz-code" role="region" tabindex="0" aria-label="Source code with highlighted lines">'
            f'{"".join(out)}</div>')


def report_markdown(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    """Downloadable scan report (F11)."""
    s = RISK_STYLE[result["risk_level"]]
    lines = [f"# Muhafiz.sol scan report", "",
             f"- File: {source_name}", f"- Date: {datetime.now():%Y-%m-%d %H:%M}",
             f"- Model: {result['model']}", f"- Overall: **{s['word']}** - {s['text']}", "",
             "## Weakness types", "", "| Type | Probability | Alert level | Flagged |", "|---|---|---|---|"]
    for c in sorted(result["probabilities"], key=lambda k: -result["probabilities"][k]):
        lines.append(f"| {class_title(c)} | {result['probabilities'][c]:.1%} | {result['thresholds'][c]:.1%} | "
                     f"{'yes' if result['flags'][c] else 'no'} |")
    lines += ["", "## Most influential lines", ""]
    for c, items in explanation.get("lines", {}).items():
        if result["flags"].get(c) and items:
            lines.append(f"**{class_title(c)}**")
            lines += [f"- line {it['line']} (score {it['score']:.3f}): `{it['text']}`" for it in items]
            lines.append("")
    if similar:
        lines += ["## Similar known contracts (training data)", ""]
        lines += [f"- {s_['contract_name']} ({s_['address']}), similarity {s_['similarity']:.2f}, labels: "
                  f"{', '.join(s_['labels'])}" for s_ in similar]
    lines += ["", "---", DISCLAIMER]
    return "\n".join(lines)


def report_json(result: Dict, explanation: Dict, similar: List[Dict], source_name: str) -> str:
    return json.dumps({"file": source_name, "result": result, "explanation": explanation, "similar": similar,
                       "disclaimer": DISCLAIMER}, indent=2)
