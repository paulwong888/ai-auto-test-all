import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright

from conftest import BASE_URL, _ensure_portal_session, _portal_body_text

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    ctx = browser.new_context(
        ignore_https_errors=True,
        base_url=BASE_URL,
        storage_state=str(Path(__file__).resolve().parents[1] / "fixtures" / "auth.json"),
        viewport={"width": 1280, "height": 720},
    )
    page = ctx.new_page()
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=120_000)
    _ensure_portal_session(ctx, page)
    header = page.locator("app-new-header")
    sbs = header.locator("p-selectbutton")
    print("selectbutton count", sbs.count())
    for i in range(sbs.count()):
        btns = sbs.nth(i).locator("button")
        labels = [btns.nth(j).inner_text() for j in range(btns.count())]
        print(" sb", i, labels)
    lang = sbs.first
    lang.locator("button").filter(has_text="中文").first.click(force=True)
    page.wait_for_timeout(500)
    print("after zh", _portal_body_text(page)[:120])
    lang.locator("button").filter(has_text="English").first.click(force=True)
    page.wait_for_timeout(800)
    print("after en", "PLAN" in _portal_body_text(page), _portal_body_text(page)[:120])
    ctx.close()
    browser.close()
