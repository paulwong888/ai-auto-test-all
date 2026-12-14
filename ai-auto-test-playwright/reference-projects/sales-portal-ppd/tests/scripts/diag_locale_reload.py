"""Diagnose PPD locale flip after page.goto / sessionStorage.clear."""
from __future__ import annotations

import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from conftest import (  # noqa: E402
    BASE_URL,
    _ensure_portal_session,
    _ensure_english_ui,
    _portal_body_text,
)

with sync_playwright() as p:
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(
        ignore_https_errors=True,
        base_url=BASE_URL,
        storage_state=str(ROOT / "fixtures" / "auth.json"),
        viewport={"width": 1280, "height": 720},
    )
    page = context.new_page()
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=120_000)
    _ensure_portal_session(context, page)
    _ensure_english_ui(page)
    print("after login EN:", "PLAN" in _portal_body_text(page))

    page.goto(BASE_URL, wait_until="networkidle", timeout=120_000)
    body = _portal_body_text(page)
    print("after goto:", "PLAN" in body, "計劃" in body)

    page.get_by_role("radio", name="中文").click(force=True)
    page.wait_for_timeout(500)
    page.get_by_role("radio", name="English").click(force=True)
    page.wait_for_timeout(800)
    body = _portal_body_text(page)
    print("after zh->en:", "PLAN" in body, "計劃" in body)

    page.evaluate(
        """() => {
          sessionStorage.setItem('locale', JSON.stringify('en'));
        }"""
    )
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1000)
    loc = page.evaluate("() => sessionStorage.getItem('locale')")
    body = _portal_body_text(page)
    print("after reload+locale en:", loc, "PLAN" in body, "計劃" in body)

    page.evaluate("() => sessionStorage.clear()")
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(1000)
    body = _portal_body_text(page)
    loc = page.evaluate("() => sessionStorage.getItem('locale')")
    print("after sessionStorage.clear:", loc, "PLAN" in body, "計劃" in body)

    context.close()
    browser.close()
