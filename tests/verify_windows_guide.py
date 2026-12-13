"""Offline regression tests for the real Windows tutorial and its overlay geometry.

Run with Python and Playwright Chromium. AUDIT_BROWSER can select a local
executable. Only mock EventSource and callApi are installed on the page.
"""
import hashlib
import json
import os
from pathlib import Path
import re
import sys
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "windows"
HERE = ROOT / "reports" / "windows-guide"
SIZES = [(1060, 680), (1240, 798), (1920, 1080)]
DIALOG = "#desktopWalkthrough"
GUIDED = DIALOG + ".guided[open]"
EPS = 1.25

SETUP = """() => {
  window.testRequests = [];
  window.EventSource = class {
    constructor() { window.testEvents = this; }
    close() {}
  };
  window.fetch = async () => {
    testRequests.push("unexpected fetch");
    throw Error("Networking disabled");
  };
}"""
MOCK_API = """() => {
  window.callApi = async name => {
    testRequests.push(name);
    return {ok: name === 'finish_guide'};
  };
}"""
STATE = """() => {
  const all = s => Array.from(document.querySelectorAll(s));
  return {
    tabs: all('.app .tab.on').map(e => e.dataset.tab),
    sections: all('.app [aria-expanded]').map(e => [e.id || e.getAttribute('aria-controls'), e.getAttribute('aria-expanded')]),
    panels: all('.app .du-panel').map(e => [e.id, e.hidden]),
    mode: all('.app .mode.on').map(e => e.dataset.mode),
    form: all('.app input, .app select').map(e => [e.id, e.value, e.checked, e.disabled]),
    timing: all('.app .du-options button').map(e => e.getAttribute('aria-pressed')),
    tasks: all('#gbody tr').map(e => [e.dataset.batch, e.dataset.id, e.innerText]),
    scroll: all('.app .left, .app .tablewrap, #logbox').map(e => Math.round(e.scrollTop)),
    status: all('#status,#cnt,#qstatus').map(e => e.textContent)
  };
}"""
# Wait for the next layout, then for any finite overlay transitions and scrolling.
SETTLE = """async () => {
  const frame = () => new Promise(resolve => requestAnimationFrame(resolve));
  await frame(); await frame();
  const d = document.querySelector('#desktopWalkthrough');
  const anims = d.getAnimations({subtree:true}).filter(
    a => a.playState === 'running' && a.effect.getTiming().iterations !== Infinity);
  await Promise.race([Promise.allSettled(anims.map(a=>a.finished)),
                      new Promise(resolve=>setTimeout(resolve, 650))]);
  let prev = '', stable = 0;
  for (let i=0; i<45 && stable<2; ++i) {
    await frame();
    const next = JSON.stringify(['.left','#walkFocus','#walkCard'].map(s=>{
      const e = document.querySelector(s);
      return [e?.scrollTop, e?.getBoundingClientRect()];
    }));
    stable = next===prev ? stable+1 : 0;
    prev = next;
  }
}"""
RECTANGLES = """() => {
  const box = el => {
    if (!el || getComputedStyle(el).visibility === 'hidden') return null;
    const {left, top, right, bottom} = el.getBoundingClientRect();
    return [left, top, right, bottom].map(x => Math.round(x*100)/100);
  };
  const focus = document.querySelector('#walkFocus');
  const selector = focus.dataset.target;
  const target = selector && document.querySelector(selector);
  const card = document.querySelector('#walkCard');
  const rect = box(focus);
  const hit = document.elementFromPoint((rect[0]+rect[2])/2, (rect[1]+rect[3])/2);
  return {selector, target:box(target), focus:rect, card:box(card),
          centerClickable: !!hit && focus.contains(hit),
          viewport:[innerWidth,innerHeight], label:document.querySelector('#walkStep').innerText};
}"""


def require(condition, reason):
    if not condition:
        raise AssertionError(reason)


def snapshot(page):
    page.evaluate(SETTLE)
    return page.evaluate(STATE)


def restored(page, before, action):
    expect(page.locator(DIALOG)).to_be_hidden()
    after = snapshot(page)
    # Compare in memory. Never write input values or fixture credentials to the report.
    changed = [key for key in before if before[key] != after[key]]
    require(not changed, f"{action}: settings changed in {changed}")


def measure(page, index):
    expect(page.locator(GUIDED)).to_be_visible()
    label = page.locator("#walkStep")
    expect(label).to_have_text(re.compile(rf"^\s*{index}\s*/\s*\d+"))
    page.evaluate(SETTLE)
    data = page.evaluate(RECTANGLES)
    total = int(re.search(r"/\s*(\d+)", data["label"])[1])
    require(1 <= index <= total <= 50, f"Invalid progress indicator: {data['label']}")
    width, height = data["viewport"]
    reason = f"{index} {data.get('selector')}"
    for key in ("focus", "card", "target"):
        box = data.get(key)
        require(box, f"{reason}: missing {key}")
        x1, y1, x2, y2 = box
        require(x2>x1 and y2>y1, f"{reason}: empty {key}: {box}")
        require(x1 >= -EPS and y1 >= -EPS and x2 <= width+EPS and y2 <= height+EPS,
                f"{reason}: {key} outside window: {box}")
    f, c, t = data["focus"], data["card"], data["target"]
    require(f[0] <= t[0]+EPS and f[1] <= t[1]+EPS and f[2] >= t[2]-EPS and f[3] >= t[3]-EPS,
            f"{reason}: highlight {f} does not cover {t}")
    gap = max(c[0]-f[2], f[0]-c[2], c[1]-f[3], f[1]-c[3])
    require(gap >= 0, f"{reason}: tutorial overlaps the highlight by {-gap}px")
    require(data["centerClickable"], f"{reason}: center is not clickable")
    data["gap_px"] = round(gap, 2)
    return data, total


def replay(page):
    page.click("#desktopGuide")
    expect(page.locator(DIALOG + "[open]")).to_be_visible()
    expect(page.locator("#walkBack")).to_contain_text("重看")
    page.click("#walkBack")
    expect(page.locator(GUIDED)).to_be_visible()


def customize(page):
    page.click('[data-tab="grab"]')
    page.fill("#mName", "示例课程")
    page.fill("#mId", "LOCAL-ONLY")
    page.click('#desktop-timing-panel .du-options button:last-child')
    page.fill("#startAt", "2099-01-02T13:45")
    page.click('[data-mode="custom"]')
    page.fill("#csalvo", "2")
    page.fill("#cinterval", "1.5")
    page.check("#peakEn")
    page.fill("#peakStart", "58")
    page.fill("#peakEnd", "02")
    page.fill("#email", "demo@example.invalid")
    page.fill("#eauth", "FAKE-ONLY")
    page.click('[aria-controls="desktopAuthNote"]')
    for key in ("config", "peak"):
        header = page.locator("#desktop-" + key)
        if header.get_attribute("aria-expanded") == "true":
            header.click()
    page.locator(".left").evaluate("el => { el.scrollTop = Math.min(45, el.scrollHeight); }")


def exercise(browser, size, first, returning, record):
    width, height = size
    context = browser.new_context(viewport=dict(width=width, height=height), locale="zh-CN",
                                  offline=True, service_workers="block")
    blocked, errors, dialogs = [], [], []

    def reject(route):
        blocked.append(route.request.resource_type)
        route.abort()

    def load(html):
        page = context.new_page()
        page.set_default_timeout(3000)
        page.on("pageerror", lambda exc: errors.append(exc.name))
        page.on("dialog", lambda d: (dialogs.append(d.type), d.dismiss()))
        page.evaluate(SETUP)
        page.set_content(html)
        page.evaluate(MOCK_API)
        return page

    context.route("**/*", reject)
    page = None
    try:
        baseline = load(returning)
        expect(baseline.locator(DIALOG)).to_be_hidden()
        initial_state = snapshot(baseline)
        require(not baseline.evaluate("testRequests.length"), "Returning visit made an API call")
        baseline.close()
        page = load(first)
        expect(page.locator(GUIDED)).to_be_visible()
        steps = record["steps"] = []
        index, total = 1, None
        while True:
            data, count = measure(page, index)
            if total is None:
                total = count
                require(total >= 2, "Expected multiple tutorial steps")
            require(total == count, "Total steps changed during tour")
            steps.append(data)
            if ((width == 1060 and index in (1, 4, 6, total)) or
                (width == 1240 and index in (2, 5, 7, 8, 9, 10)) or
                (width == 1920 and index == 3)):
                page.screenshot(path=str(HERE / f"spot-{width}-{index:02}.png"))
            # A physical click must advance through the overlay, never the actual underlying control.
            left, top, right, bottom = data["focus"]
            page.mouse.click((left+right)/2, (top+bottom)/2)
            if index == total:
                break
            require(not page.evaluate("testRequests.length"), "Highlight invoked a real action")
            index += 1
        restored(page, initial_state, "Completed first visit")
        require(page.evaluate("testRequests") == ["finish_guide"], "Missing or unexpected tutorial marker")
        record["first_complete"] = True

        customize(page)
        configured = snapshot(page)
        require(configured["tabs"] == ["grab"] and configured["mode"] == ["custom"],
                "Fixture did not create a non-default interface state")
        record["initial_sidebar_scroll"] = configured["scroll"][0]
        replay(page)
        measure(page, 1)
        page.click("#walkNext")
        measure(page, 2)
        page.click("#walkBack")
        measure(page, 1)
        page.keyboard.press("Escape")
        restored(page, configured, "Escape")
        record["escape_and_back"] = True

        replay(page)
        page.click("#walkNext")
        measure(page, 2)
        page.click("#walkExit")
        restored(page, configured, "Skip")
        record["skip"] = True

        replay(page)
        for index in range(1, total+1):
            data, count = measure(page, index)
            require(total == count, "Replay step count changed")
            page.click("#walkNext")
        restored(page, configured, "Completed replay")
        record["replayed_steps"] = total
        record["settings_restored"] = True
        require(page.evaluate("testRequests") == ["finish_guide"], "Unexpected API or repeated marker")
        require(not blocked and not errors and not dialogs, "Unexpected network or native dialog")
        record["passed"] = True
    except Exception:
        if page and not page.is_closed():
            page.screenshot(path=str(HERE / f"spot-{width}-error.png"))
        raise
    finally:
        if page and not page.is_closed():
            record["api_calls"] = page.evaluate("testRequests")
        record.update(blocked=len(blocked), page_errors=errors, dialogs=dialogs)
        context.close()


def main():
    HERE.mkdir(exist_ok=True, parents=True)
    sys.dont_write_bytecode = True
    sys.path.insert(0, str(SOURCE))
    with patch.dict(sys.modules, {name: None for name in ("requests", "lite_ocr", "webview", "yagmail")}):
        import qiangke_web as desktop
        with patch.object(desktop, "_guide_completed", return_value=False):
            first = desktop.build_html()
        with patch.object(desktop, "_guide_completed", return_value=True):
            returning = desktop.build_html()
    require(first != returning, "Windows tutorial was not injected")
    report = {"scope": "Embedded Windows HTML, offline Chromium, mocked API and SSE",
              "page_sha256": hashlib.sha256(first.encode("utf-8")).hexdigest(), "cases": []}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True, executable_path=os.getenv("AUDIT_BROWSER") or None)
        try:
            for width, height in SIZES:
                case = {"viewport": f"{width}x{height}", "passed": False}
                report["cases"].append(case)
                try:
                    exercise(browser, (width, height), first, returning, case)
                except Exception as exc:
                    print(case["viewport"], str(exc), flush=True)
                    case["failure"] = type(exc).__name__
                print(case["viewport"], "PASS" if case["passed"] else "FAIL", flush=True)
        finally:
            browser.close()
    report["passed"] = all(case["passed"] for case in report["cases"])
    (HERE / "spotlight.json").write_text(json.dumps(report, ensure_ascii=False, indent=2)+"\n", encoding="utf-8")
    return int(not report["passed"])


if __name__ == "__main__":
    raise SystemExit(main())
