"""Unit tests for the presentation helpers in app/components.py and app/styles.py."""

from __future__ import annotations

import math
import re

import pytest

from app import components as ui
from app import styles


# --------------------------------------------------------------------- colour --
@pytest.mark.parametrize(
    "level, key",
    [
        ("low", "low"),
        ("Low", "low"),
        (" MEDIUM ", "medium"),
        ("high", "high"),
        ("critical", "critical"),
        ("neutral", "neutral"),
        ("threshold", "threshold"),
        ("unknown-tier", "neutral"),  # never shown as "safe" green
        ("", "neutral"),
    ],
)
def test_risk_colour_single_mapping(level: str, key: str) -> None:
    assert ui.risk_colour(level) == styles.STATUS_HEX[key]
    assert ui.risk_to_color(level) == ui.risk_colour(level)  # alias kept


def test_risk_colours_are_distinct_hex() -> None:
    tiers = [ui.risk_colour(t) for t in ("low", "medium", "high", "critical", "neutral")]
    assert len(set(tiers)) == 5
    assert all(re.fullmatch(r"#[0-9A-F]{6}", c) for c in tiers)


def _luminance(hex_colour: str) -> float:
    def ch(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_colour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def _contrast(a: str, b: str) -> float:
    la, lb = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


@pytest.mark.parametrize("key", ["low", "medium", "high", "critical", "neutral", "threshold"])
def test_status_colours_meet_graphic_contrast_on_both_themes(key: str) -> None:
    """WCAG 1.4.11: marks need >= 3:1 against the dark and the light card surface."""
    dark_surface, light_surface = styles.TOKENS["surface"]
    assert _contrast(styles.STATUS_HEX[key], dark_surface) >= 3.0
    assert _contrast(styles.STATUS_HEX[key], light_surface) >= 3.0


@pytest.mark.parametrize("tone", ["low", "medium", "high", "critical"])
def test_status_text_meets_aa_on_tinted_light_background(tone: str) -> None:
    text_light = styles.TOKENS[f"{tone}-text"][1]
    bg_light = styles.TOKENS[f"{tone}-bg"][1]
    assert _contrast(text_light, bg_light) >= 4.5


def test_css_uses_light_dark_tokens_and_is_scoped() -> None:
    css = ui.get_css()
    assert css.startswith("<style>") and css.endswith("</style>")
    assert "light-dark(" in css
    heads = [h.strip() for h in re.findall(r"([^{}]+)\{", css[len("<style>"):])]
    for head in heads:
        for part in head.split(","):
            assert not part.strip().startswith(".muhafiz"), f"unscoped selector: {part}"


# ------------------------------------------------------------------ formatting --
@pytest.mark.parametrize(
    "value, expected",
    [
        (0.0, "0.0%"),
        (0.003, "0.3%"),
        (0.5678, "56.8%"),
        (1.0, "100.0%"),
        (1.7, "100.0%"),
        (-0.2, "0.0%"),
        ("0.25", "25.0%"),
        (None, "–"),
        (math.nan, "–"),
        ("abc", "–"),
    ],
)
def test_fmt_pct(value, expected: str) -> None:
    assert ui.fmt_pct(value) == expected


@pytest.mark.parametrize(
    "prob, thr, expected",
    [
        (1.0, 0.28, "72.0 above"),
        (0.096, 0.09, "0.6 above"),  # was shown as "+0%" before
        (0.003, 0.25, "24.7 below"),
        (0.30, 0.30, "at alert"),
    ],
)
def test_fmt_margin(prob: float, thr: float, expected: str) -> None:
    assert ui.fmt_margin(prob, thr) == expected


# -------------------------------------------------------------------- escaping --
def test_esc_escapes_markup_and_quotes() -> None:
    assert ui.esc('<a href="x">\'&') == "&lt;a href=&quot;x&quot;&gt;&#x27;&amp;"
    assert ui.esc(None) == ""
    assert ui.esc(3.5) == "3.5"


def test_html_escaping_prevents_xss_in_code_viewer_and_cards() -> None:
    malicious_code = (
        '// <script>alert("xss")</script>\n'
        'contract Evil { string s = "<img src=x onerror=alert(1)>"; }\n'
    )
    rendered = ui.code_viewer(malicious_code, {2: 0.42}, family_name="<script>bad</script>")
    assert "<script>" not in rendered
    assert "<img " not in rendered
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in rendered
    assert "&lt;img src=x onerror=alert(1)&gt;" in rendered

    bad_sim = ui.similar_card_html({
        "contract_name": "<script>evil()</script>",
        "similarity": 0.88,
        "labels": ["<b onclick=x>reentrancy</b>"],
        "etherscan_url": "javascript:alert(1)",
    })
    assert "<script>" not in bad_sim
    assert "javascript:alert" not in bad_sim
    assert 'href="#"' in bad_sim

    bad_err = ui.error_state("<script>t</script>", "<img src=x>", "<svg onload=x>")
    assert "<script>" not in bad_err and "<img " not in bad_err and "<svg onload" not in bad_err

    meta_bar = ui.editor_meta_bar("contract A {}", "<script>bad.sol</script>", "text", 1500000)
    assert "<script>" not in meta_bar


def test_family_card_and_summary_escape_inputs() -> None:
    card = ui.family_card('<img src=x onerror="1">', 0.5, 0.3, 0.8, True, "<script>x</script>")
    assert "<img " not in card and "<script>" not in card
    summary = ui.summary_card("critical", '"><script>x</script>.sol', "<b>", 0.9, 1, 7, 12.0, "<i>m</i>")
    assert "<script>" not in summary and "<b>" not in summary and "<i>" not in summary


# ------------------------------------------------------------------ components --
def test_family_card_shows_labelled_values_and_status() -> None:
    flagged = ui.family_card("Bad randomness", 1.0, 0.276, 0.86, True, "desc")
    assert "100.0%" in flagged and "27.6%" in flagged and "72.4 above" in flagged and "0.86" in flagged
    assert "Flagged" in flagged and "is-flagged" in flagged
    below = ui.family_card("Reentrancy", 0.003, 0.248, None, False, "desc")
    assert "Below alert" in below and "is-flagged" not in below and "24.5 below" in below
    assert "–" in below  # missing PR-AUC shown as a dash, not "None"


def test_status_never_relies_on_colour_alone() -> None:
    for flagged, word in ((True, "Flagged"), (False, "Below alert")):
        chip = ui.status_chip(flagged)
        assert word in chip and "<svg" in chip
    for tier in ui.RISK_LEVELS:
        badge = ui.risk_badge(tier)
        assert ui.RISK_STYLE[tier]["word"] in badge and "<svg" in badge


def test_gauge_svg_fits_its_viewbox() -> None:
    svg = ui.gauge_svg(150, "#DC2626")
    assert 'viewBox="0 0 120 120"' in svg and "100%" in svg
    r = float(re.search(r'r="(\d+)"', svg).group(1))
    assert 60 - r - 5 >= 0  # ring (radius + half stroke) stays inside the box


def test_display_risk_tier_does_not_mutate_and_upgrades_critical() -> None:
    high_single = {
        "risk_level": "high",
        "probabilities": {"reentrancy": 0.65, "other": 0.02},
        "high_cutoffs": {"reentrancy": 0.44, "other": 0.32},
        "flags": {"reentrancy": True, "other": False},
    }
    assert ui.display_risk_tier(high_single) == "high"
    assert high_single["risk_level"] == "high"

    high_extreme = dict(high_single, probabilities={"reentrancy": 0.96, "other": 0.02})
    assert ui.display_risk_tier(high_extreme) == "critical"

    high_multi = {
        "risk_level": "high",
        "probabilities": {"reentrancy": 0.70, "unchecked-calls": 0.70},
        "high_cutoffs": {"reentrancy": 0.44, "unchecked-calls": 0.33},
        "flags": {"reentrancy": True, "unchecked-calls": True},
    }
    assert ui.display_risk_tier(high_multi) == "critical"


def test_plotly_chart_axis_colours_and_labels() -> None:
    pytest.importorskip("plotly")
    result = {
        "probabilities": {"bad-randomness": 1.0, "reentrancy": 0.003, "other": 0.0},
        "thresholds": {"bad-randomness": 0.28, "reentrancy": 0.25, "other": 0.09},
        "flags": {"bad-randomness": True, "reentrancy": False, "other": False},
    }
    fig = ui.build_plotly_probability_chart(result)
    assert list(fig.layout.xaxis.range) == [0, 100] and fig.layout.xaxis.dtick == 20
    bar = fig.data[0]
    assert list(bar.y) == ["Other weaknesses", "Reentrancy", "Bad randomness"]  # full names
    assert list(bar.text) == ["0.0%", "0.3%", "100.0%"]
    assert min(bar.x) > 0  # near-zero scores keep a visible sliver
    assert list(bar.marker.color) == [ui.risk_colour("neutral")] * 2 + [ui.risk_colour("critical")]
    assert len(fig.layout.shapes) == 3 and all(s.line.dash == "dash" for s in fig.layout.shapes)


def test_reports_carry_timestamp_and_disclaimer() -> None:
    result = {
        "model": "mlp", "risk_level": "medium",
        "probabilities": {"reentrancy": 0.6}, "thresholds": {"reentrancy": 0.25},
        "flags": {"reentrancy": True}, "high_cutoffs": {"reentrancy": 0.9},
    }
    md = ui.report_markdown(result, {"lines": {}}, [], "a.sol")
    js = ui.report_json(result, {"lines": {}}, [], "a.sol")
    assert ui.DISCLAIMER in md and ui.DISCLAIMER in js
    assert "Generated:" in md and "generated_at_utc" in js
    assert "60.0%" in md and "35.0 above" in md
