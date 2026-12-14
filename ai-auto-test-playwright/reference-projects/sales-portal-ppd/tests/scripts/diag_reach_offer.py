"""One-off: reproduce 5G BB select offer → next_step on PPD (headed optional)."""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from conftest import (  # noqa: E402
    BASE_URL,
    _ensure_english_ui,
    _ensure_portal_session,
    _open_logged_in_page,
)
from pages.checkout_helpers import _kyc_step_visible  # noqa: E402
from pages.order_application_page import OrderApplicationPage  # noqa: E402
from pages.overlay_helpers import _click_new_subscription, bb_browse_listing_visible  # noqa: E402
from pages.product_listing_page import ProductListingPage  # noqa: E402

OUT = ROOT / ".diag_reach_offer"


def snap(page, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    path = OUT / f"{name}.png"
    page.screenshot(path=str(path), full_page=True)
    body = (page.locator("body").inner_text() or "")[:500]
    meta = {"url": page.url, "body_head": body.replace("\n", " | ")}
    (OUT / f"{name}.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"[snap] {name}: {page.url}")
    print(f"  body≈ {meta['body_head'][:200]}...")


def main() -> None:
    headed = "--headed" in sys.argv
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=not headed)
        auth = ROOT / "fixtures" / "auth.json"
        ctx_kwargs = {
            "ignore_https_errors": True,
            "base_url": BASE_URL,
            "viewport": {"width": 1280, "height": 720},
        }
        if auth.is_file():
            ctx_kwargs["storage_state"] = str(auth)
        context = browser.new_context(**ctx_kwargs)
        page = context.new_page()
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=120_000)
        _ensure_portal_session(context, page, save_auth=False)
        if "--no-force-english" not in sys.argv:
            _ensure_english_ui(page)
        snap(page, "00_home")

        if "--chinese" in sys.argv:
            zh = page.get_by_role("radio", name=re.compile(r"^中文$"))
            if zh.count():
                zh.first.check()
            else:
                page.get_by_text("中文", exact=True).first.click(force=True)
            page.wait_for_load_state("networkidle")
            snap(page, "00b_chinese_ui")

        _click_new_subscription(page)
        listing = ProductListingPage(page)
        listing.navigate_5g_bb_recorded()
        snap(page, "01_5gbb_listing")

        listing.select_offer_recorded()
        snap(page, "02_offer_selected")

        if "--chinese-after-offer" in sys.argv:
            page.get_by_text("中文", exact=True).first.click(force=True)
            page.wait_for_load_state("networkidle")
            snap(page, "02b_chinese_after_offer")

        chev_count = page.locator(".pi.pi-chevron-right:visible").count()
        cart_chev = page.locator("div, footer").filter(
            has=page.locator(".pi-shopping-cart")
        ).filter(has=page.locator(".pi-chevron-right")).count()
        print(f"[info] visible chevrons={chev_count} cart_rows_with_chev={cart_chev}")
        print(f"[info] bb_browse_listing_visible={bb_browse_listing_visible(page)}")

        OrderApplicationPage(page).next_step()
        page.wait_for_timeout(1500)
        snap(page, "03_after_next_step")

        _ensure_english_ui(page)
        snap(page, "04_after_ensure_english")

        print(f"[info] kyc_visible={_kyc_step_visible(page)}")
        print(f"[info] bb_browse_after={bb_browse_listing_visible(page)}")

        errors = page.get_by_text(re.compile(r"required|必須|请选择|請選擇", re.I))
        if errors.count():
            for i in range(min(errors.count(), 5)):
                try:
                    if errors.nth(i).is_visible():
                        print(f"[warn] hint: {errors.nth(i).inner_text()[:80]}")
                except Exception:
                    pass

        context.close()
        browser.close()
    print(f"Artifacts: {OUT}")


if __name__ == "__main__":
    main()
