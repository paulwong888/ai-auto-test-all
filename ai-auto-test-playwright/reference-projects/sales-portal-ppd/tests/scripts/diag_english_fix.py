import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright

from conftest import (
    BASE_URL,
    _ensure_portal_session,
    _english_ui_active,
    _persist_portal_locale_en,
    _portal_body_text,
)
from pages.overlay_helpers import ensure_fresh_5g_bb_browse_after_pos
from pages.user_selection_page import UserSelectionPage


def click_header_english(page) -> str:
    return page.evaluate(
        """() => {
          const h = document.querySelector('app-new-header');
          if (!h) return 'no header';
          for (const b of h.querySelectorAll('button, [role="radio"]')) {
            const t = (b.textContent || '').trim();
            if (t === 'English') {
              b.click();
              return 'clicked English';
            }
          }
          return 'no English control';
        }"""
    )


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
    UserSelectionPage(page).ensure_pos_account()
    ensure_fresh_5g_bb_browse_after_pos(page, BASE_URL)
    _persist_portal_locale_en(page)
    print("locale", page.evaluate("() => sessionStorage.getItem('locale')"))
    page.reload(wait_until="networkidle", timeout=120_000)
    page.wait_for_timeout(1500)
    print("after reload", _english_ui_active(page), _portal_body_text(page)[:100])
    # zh then en toggle
    page.get_by_text("中文", exact=True).first.click(force=True)
    page.wait_for_timeout(400)
    print(click_header_english(page))
    page.wait_for_timeout(1200)
    print("toggle", _english_ui_active(page), _portal_body_text(page)[:100])
    bb = BASE_URL.rstrip("/") + "/sales/5g-bb/select-plan?subModule=primary&flowType=BrowseOffer"
    page.goto(bb, wait_until="networkidle", timeout=120_000)
    _persist_portal_locale_en(page)
    page.get_by_text("中文", exact=True).first.click(force=True)
    page.wait_for_timeout(300)
    print(click_header_english(page))
    page.wait_for_timeout(1200)
    print("on 5g-bb", _english_ui_active(page), _portal_body_text(page)[:120])
    ctx.close()
    browser.close()
