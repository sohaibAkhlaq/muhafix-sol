"""Record the live Muhafiz.sol app for the implementation video (Act 6).

Drives the real Streamlit app at 1920x1080 (dark theme) with a visible cursor,
records a WebM, and logs every value the app displays plus the time (seconds
from the start of the recording) of each step, so the edit can cut on real
events and never alters a number.

usage: python capture_demo.py <app_url> <out_dir>
"""

import json
import sys
import time
from pathlib import Path

from playwright.sync_api import sync_playwright

URL = sys.argv[1].rstrip("/")
OUT = Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)

PASTED = """// Pasted during the demo (not one of the six samples).
pragma solidity ^0.4.24;

contract SharedWallet {
    address public owner;
    mapping(address => uint256) public balances;

    constructor() public { owner = msg.sender; }

    function deposit() public payable {
        balances[msg.sender] += msg.value;
    }

    function withdraw(uint256 amount) public {
        require(balances[msg.sender] >= amount);
        msg.sender.call.value(amount)();
        balances[msg.sender] -= amount;
    }

    function sweep(address to) public {
        require(tx.origin == owner);
        to.transfer(address(this).balance);
    }
}
"""

CURSOR_JS = r"""
window.addEventListener('DOMContentLoaded', () => {
  const c = document.createElement('div');
  c.id = '__cursor';
  c.style.cssText = 'position:fixed;left:0;top:0;width:22px;height:22px;margin:-3px 0 0 -3px;z-index:2147483647;pointer-events:none;transition:transform 80ms ease-out';
  c.innerHTML = '<svg width="22" height="22" viewBox="0 0 24 24"><path d="M3 2l7 19 2.6-7.6L20 11z" fill="#F8FAFC" stroke="#0B0F14" stroke-width="1.6" stroke-linejoin="round"/></svg>';
  const ring = document.createElement('div');
  ring.style.cssText = 'position:fixed;width:34px;height:34px;margin:-17px 0 0 -17px;border:3px solid #38BDF8;border-radius:50%;z-index:2147483646;pointer-events:none;opacity:0;transition:opacity 250ms, transform 250ms';
  document.body.appendChild(ring); document.body.appendChild(c);
  document.addEventListener('mousemove', e => { c.style.left = e.clientX + 'px'; c.style.top = e.clientY + 'px'; }, true);
  document.addEventListener('mousedown', e => { ring.style.left = e.clientX + 'px'; ring.style.top = e.clientY + 'px'; ring.style.opacity = '1'; ring.style.transform = 'scale(1.3)'; setTimeout(() => { ring.style.opacity = '0'; ring.style.transform = 'scale(1)'; }, 350); }, true);
});
"""

events = []
log = {}
T0 = None


def mark(name: str) -> None:
    events.append({"t": round(time.monotonic() - T0, 2), "event": name})
    print(f"{events[-1]['t']:7.2f}s  {name}", flush=True)


def glide(page, x, y, steps=28):
    page.mouse.move(x, y, steps=steps)


def click_at(page, locator, pause=0.4):
    box = locator.bounding_box()
    glide(page, box["x"] + box["width"] / 2, box["y"] + box["height"] / 2)
    time.sleep(pause)
    locator.click()


def scroll(page, total, step=60, delay=0.03):
    page.mouse.move(1150, 600)
    for _ in range(int(abs(total) / step)):
        page.mouse.wheel(0, step if total > 0 else -step)
        time.sleep(delay)


def scroll_to(page, selector, offset=72, step=55):
    """Smoothly wheel until the element's top is `offset` px below the viewport top.

    The wheel is sent over the right margin so nested scroll areas (the code viewer) do not catch it.
    """
    glide(page, 1885, 640, 12)
    for _ in range(400):
        top = page.locator(selector).first.evaluate("e => e.getBoundingClientRect().top")
        delta = top - offset
        if abs(delta) < step:
            page.mouse.wheel(0, delta)
            break
        page.mouse.wheel(0, step if delta > 0 else -step)
        time.sleep(0.025)
    time.sleep(0.3)


def read_results(page) -> dict:
    return page.evaluate("""() => {
      const q = s => document.querySelector(s);
      const cards = [...document.querySelectorAll('.muhafiz-family-card')].map(c => ({
        family: c.querySelector('.muhafiz-family-name').innerText,
        status: c.querySelector('.muhafiz-chip').innerText.trim(),
        metrics: [...c.querySelectorAll('.muhafiz-metric')].map(m => m.querySelector('dt').innerText + ': ' + m.querySelector('dd').innerText)
      }));
      const sims = [...document.querySelectorAll('.muhafiz-sim-card')].map(s => s.innerText.replace(/\\n+/g, ' | '));
      const pills = [...document.querySelectorAll('.muhafiz-line-pill')].map(p => p.innerText);
      return {
        banner: q('.muhafiz-status-banner') && q('.muhafiz-status-banner').innerText,
        risk: q('.muhafiz-risk-title') && q('.muhafiz-risk-title').innerText,
        summary_cells: [...document.querySelectorAll('.muhafiz-cell')].map(c => c.innerText.replace(/\\n+/g, ' | ')),
        families: cards, line_pills: pills, similar: sims,
        disclaimer_visible: !!q('.muhafiz-disclaimer')
      };
    }""")


with sync_playwright() as p:
    browser = p.chromium.launch()
    ctx = browser.new_context(
        viewport={"width": 1920, "height": 1080},
        device_scale_factor=1,
        color_scheme="dark",
        record_video_dir=str(OUT),
        record_video_size={"width": 1920, "height": 1080},
    )
    ctx.add_init_script(CURSOR_JS)
    page = ctx.new_page()
    T0 = time.monotonic()
    page.goto(URL)
    page.wait_for_selector(".muhafiz-hero", timeout=180000)
    page.wait_for_selector("text=How it works", timeout=60000)
    time.sleep(1.0)
    glide(page, 960, 520, 10)
    mark("empty_state_ready")
    time.sleep(3.0)

    # --- Run 1: sample contract chosen from the sidebar -------------------------
    sel = page.locator('[data-testid="stSidebar"] [data-testid="stSelectbox"]').first
    click_at(page, sel.locator('input[role=combobox]'))
    time.sleep(0.8)
    opt = page.get_by_role("option", name="BlockLottery - Bad randomness")
    click_at(page, opt, 0.5)
    page.wait_for_function("() => document.querySelector('textarea') && document.querySelector('textarea').value.includes('BlockLottery')", timeout=30000)
    mark("sample_loaded")
    time.sleep(2.0)
    click_at(page, page.get_by_role("button", name="Analyse contract"), 0.6)
    mark("analyse_clicked_1")
    page.wait_for_selector(".muhafiz-family-card", timeout=120000)
    mark("results_ready_1")
    time.sleep(1.5)
    scroll_to(page, ".muhafiz-status-banner", offset=64)
    mark("summary_in_view_1")
    time.sleep(4.0)
    scroll_to(page, ".st-key-muhafiz_card_families", offset=64)
    mark("families_in_view_1")
    time.sleep(3.0)
    glide(page, 1500, 420, 20)  # hover first family card
    time.sleep(2.5)
    scroll_to(page, ".st-key-muhafiz_card_where", offset=64)
    mark("lines_in_view_1")
    time.sleep(2.5)
    scroll_to(page, ".muhafiz-code-wrap", offset=120)
    mark("code_in_view_1")
    time.sleep(4.0)
    scroll_to(page, ".st-key-muhafiz_card_similar", offset=64)
    mark("similar_in_view_1")
    time.sleep(3.5)
    scroll_to(page, ".st-key-muhafiz_card_download", offset=200)
    mark("export_in_view_1")
    time.sleep(3.0)
    log["run1_sample_04_weak_randomness_lottery.sol"] = read_results(page)

    # --- Run 2: a contract pasted into the editor -------------------------------
    scroll_to(page, ".st-key-muhafiz_card_input", offset=64, step=90)
    mark("back_to_editor")
    ta = page.locator("textarea").first
    click_at(page, ta, 0.4)
    page.keyboard.press("Control+A")
    time.sleep(0.4)
    ta.fill(PASTED)
    mark("contract_pasted")
    time.sleep(0.6)
    page.keyboard.press("Control+Enter")
    time.sleep(2.5)
    click_at(page, page.get_by_role("button", name="Analyse contract"), 0.6)
    mark("analyse_clicked_2")
    page.wait_for_function(
        "() => [...document.querySelectorAll('.muhafiz-file')].some(e => e.innerText.includes('pasted-contract'))",
        timeout=120000)
    mark("results_ready_2")
    time.sleep(1.0)
    scroll_to(page, ".muhafiz-status-banner", offset=64)
    mark("summary_in_view_2")
    time.sleep(4.0)
    scroll_to(page, ".st-key-muhafiz_card_families", offset=64)
    mark("families_in_view_2")
    time.sleep(4.0)
    scroll_to(page, ".muhafiz-code-wrap", offset=120)
    mark("code_in_view_2")
    time.sleep(4.0)
    scroll_to(page, ".muhafiz-disclaimer", offset=760)
    mark("disclaimer_in_view_2")
    time.sleep(3.0)
    log["run2_pasted_SharedWallet"] = read_results(page)
    mark("end")

    video_path = page.video.path()
    ctx.close()
    browser.close()

(OUT / "events.json").write_text(json.dumps(events, indent=1), encoding="utf-8")
(OUT / "displayed_values.json").write_text(json.dumps(log, indent=1), encoding="utf-8")
(OUT / "pasted_contract.sol").write_text(PASTED, encoding="utf-8")
print("VIDEO", video_path)
