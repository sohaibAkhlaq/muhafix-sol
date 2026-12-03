"""Unit tests for UI HTML escaping helpers and semantic risk mapping in app/components.py."""

from __future__ import annotations

import pytest

from app import components as ui


@pytest.mark.parametrize(
    "level, expected_hex",
    [
        ("low", "#22C55E"),
        ("Low", "#22C55E"),
        ("medium", "#F59E0B"),
        ("high", "#F97316"),
        ("critical", "#EF4444"),
        ("unknown-tier", "#22C55E"),
    ],
)
def test_risk_to_color_mapping(level: str, expected_hex: str) -> None:
    assert ui.risk_to_color(level) == expected_hex


def test_display_risk_tier_does_not_mutate_and_upgrades_critical() -> None:
    high_single = {
        "risk_level": "high",
        "probabilities": {"reentrancy": 0.65, "other": 0.02},
        "high_cutoffs": {"reentrancy": 0.44, "other": 0.32},
        "flags": {"reentrancy": True, "other": False},
    }
    assert ui.display_risk_tier(high_single) == "high"
    assert high_single["risk_level"] == "high"

    high_extreme = {
        "risk_level": "high",
        "probabilities": {"reentrancy": 0.96, "other": 0.02},
        "high_cutoffs": {"reentrancy": 0.44, "other": 0.32},
        "flags": {"reentrancy": True, "other": False},
    }
    assert ui.display_risk_tier(high_extreme) == "critical"
    assert high_extreme["risk_level"] == "high"

    high_multi = {
        "risk_level": "high",
        "probabilities": {"reentrancy": 0.70, "unchecked-calls": 0.70},
        "high_cutoffs": {"reentrancy": 0.44, "unchecked-calls": 0.33},
        "flags": {"reentrancy": True, "unchecked-calls": True},
    }
    assert ui.display_risk_tier(high_multi) == "critical"


def test_html_escaping_prevents_xss_in_code_viewer_and_cards() -> None:
    malicious_code = (
        '// <script>alert("xss")</script>\n'
        'contract Evil { string s = "<img src=x onerror=alert(1)>"; }\n'
    )
    rendered = ui.code_viewer(malicious_code, {2: 0.42}, family_name='<script>bad</script>')
    assert "<script>" not in rendered
    assert "<img " not in rendered
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in rendered
    assert "&lt;img src=x onerror=alert(1)&gt;" in rendered

    bad_sim = ui.similar_card_html(
        {
            "contract_name": '<script>evil()</script>',
            "similarity": 0.88,
            "labels": ['<b onclick=x>reentrancy</b>'],
            "etherscan_url": "javascript:alert(1)",
        }
    )
    assert "<script>" not in bad_sim
    assert "javascript:alert" not in bad_sim
    assert 'href="#"' in bad_sim

    bad_err = ui.error_state("<script>t</script>", "<img src=x>", "<svg onload=x>")
    assert "<script>" not in bad_err
    assert "<img " not in bad_err
    assert "<svg onload" not in bad_err

    meta_bar = ui.editor_meta_bar("contract A {}", "<script>bad.sol</script>", "text", 1500000)
    assert "<script>" not in meta_bar
