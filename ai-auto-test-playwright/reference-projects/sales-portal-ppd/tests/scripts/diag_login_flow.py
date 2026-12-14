"""Diagnose login → POS → fresh browse → English."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright

from conftest import (
    BASE_URL,
    _ensure_portal_session,
    _english_ui_active,
    _open_logged_in_page,
    _portal_body_text,
)


def main() -> None:
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            base_url=BASE_URL,
            storage_state=str(Path(__file__).resolve().parents[1] / "fixtures" / "auth.json"),
            viewport={"width": 1280, "height": 720},
        )
        page = _open_logged_in_page(context)
        body = _portal_body_text(page)[:280].replace("\n", " | ")
        header = page.locator("app-new-header").count()
        menu = page.locator("app-new-header").get_by_role("button").count()
        print("english_active", _english_ui_active(page))
        print("app-new-header", header, "header_buttons", menu)
        print("url", page.url)
        print("body", body)
        context.close()
        browser.close()


if __name__ == "__main__":
    main()
