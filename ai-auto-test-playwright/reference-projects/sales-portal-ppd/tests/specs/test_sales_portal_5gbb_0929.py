"""Sales Portal 5G BB 在线支付全流程（对齐录制 sales-portal-5GBB-0929）。

0929 模块 env 默认（可用 monkeypatch 覆盖）：
  SALES_PORTAL_CARD_EXP=1039
  SALES_PORTAL_TEST_SUGGESTION=1A YEN CHOW STREET, BLOCK A,
  SALES_PORTAL_TEST_BLOCK/FLOOR/ROOM=1/2/3
"""
import os
import re

import pytest
from playwright.sync_api import Page, expect

from data.address_factory import get_0929_defaults
from data.hkid_factory import (
    mark_hkid_deposit_conflict,
    mark_hkid_ocr_failure,
    mark_hkid_used,
    pool_remaining_count,
    release_hkid_allocation,
    should_track_hkid_usage,
)
from data.sim_factory import mark_sim_pair_used, should_track_sim_usage
from pages.activation_date_page import ActivationDatePage
from pages.address_page import AddressPage
from pages.checkout_helpers import proceed_to_sim_step
from pages.gateway_payment_page import GatewayPaymentPage
from pages.kyc_page import KycPage
from pages.order_application_page import OrderApplicationPage
from conftest import BASE_URL, _ensure_english_ui, require_english_browse_ui
from pages.checkout_helpers import _kyc_step_visible, _sim_visible
from pages.overlay_helpers import (
    DepositCartHkidRetry,
    KycOcrHkidRetry,
    can_browse_offers,
    cart_amount_looks_stale,
    check_deposit_or_raise_hkid_retry,
    clear_pending_payment_order,
    clear_stale_5g_bb_draft,
    deposit_cart_mismatch_visible,
    dismiss_shop_cart_drawer,
    force_browse_home,
    pending_payment_visible,
    resolve_deposit_cart_mismatch,
    _click_new_subscription,
)
from pages.fortress_shop_page import FortressShopPage
from pages.payment_method_page import PaymentMethodPage
from pages.payment_page import PaymentPage
from pages.payment_result_page import PaymentResultPage
from pages.phone_selection_page import PhoneSelectionPage
from pages.product_listing_page import ProductListingPage
from pages.sim_service_page import SimServicePage
from pages.step8_complete_page import Step8CompletePage
from helpers.cashier_sit_topup import install_payment_txn_capture


@pytest.fixture(autouse=True)
def sales_portal_0929_env(monkeypatch: pytest.MonkeyPatch) -> None:
    defaults = get_0929_defaults()
    monkeypatch.setenv("SALES_PORTAL_CARD_EXP", os.getenv("SALES_PORTAL_CARD_EXP", "1039"))
    monkeypatch.setenv("SALES_PORTAL_TEST_SUGGESTION", defaults["suggestion"])
    monkeypatch.setenv("SALES_PORTAL_TEST_BLOCK", defaults["block"])
    monkeypatch.setenv("SALES_PORTAL_TEST_FLOOR", defaults["floor"])
    monkeypatch.setenv("SALES_PORTAL_TEST_ROOM", defaults["room"])


class TestSalesPortal5GBB0929:
    @staticmethod
    def _advance_past_activation_date_if_present(page: Page) -> None:
        """PPD 选套餐后常有 Select Activation Date（Sim Only 同规：直点 ``>``，不选日历）。"""
        activation = ActivationDatePage(page)
        for pick in (False, True):
            for _ in range(2):
                if not activation.is_activation_step():
                    return
                activation.advance_past_activation_date(pick_first_cell=pick)
                page.wait_for_timeout(400)

    def _advance_offer_wizard_until_kyc(self, page: Page) -> None:
        """PPD：套餐 ``>`` 后可能 Activation Date → SELECT_PHONE → KYC。"""
        phone = PhoneSelectionPage(page)
        for _ in range(8):
            if _kyc_step_visible(page):
                return
            progressed = False
            if ActivationDatePage(page).is_activation_step():
                self._advance_past_activation_date_if_present(page)
                progressed = True
            elif phone.on_phone_step():
                phone.select_new_number_from_pool(finish="kyc")
                progressed = True
            if not progressed:
                break
            page.wait_for_load_state("networkidle")
            page.wait_for_timeout(400)

    def _finish_step8_online_payment(self, page: Page) -> None:
        step8 = Step8CompletePage(page)
        step8.expect_waiting_payment()
        popup = step8.obtain_gateway_popup(page.context)
        GatewayPaymentPage(popup).complete_payment()
        if not popup.is_closed():
            try:
                popup.close()
            except Exception:
                pass
        page.bring_to_front()
        page.wait_for_load_state("networkidle")
        step8.complete_online_via_status_check()
        result = PaymentResultPage(page)
        result.close_status_overlay()
        result.back_to_index()

    def _try_finish_resumed_step8(self, page: Page) -> bool:
        """SIT 无 fresh 套餐时，恢复 5G BB 草稿并完成 Step8 在线支付。"""
        if pending_payment_visible(page) and not can_browse_offers(page):
            self._finish_step8_online_payment(page)
            return True
        ProductListingPage(page).navigate_5g_bb_resume_draft()
        if pending_payment_visible(page) and not can_browse_offers(page):
            self._finish_step8_online_payment(page)
            return True
        return False

    def _reach_offer(self, listing: ProductListingPage) -> None:
        """对齐录制 sales-portal-5GBB-0929：菜单→5G BB→第3页→选套餐→chevron-right。"""
        page = listing.page
        for attempt in range(2):
            _ensure_english_ui(page)
            _click_new_subscription(page)
            require_english_browse_ui(page)
            listing.navigate_5g_bb_recorded()
            require_english_browse_ui(page)
            listing.select_offer_recorded()
            require_english_browse_ui(page)
            order = OrderApplicationPage(page)
            order.next_step()
            self._advance_offer_wizard_until_kyc(page)
            try:
                expect(page.locator("body")).to_contain_text(
                    re.compile(r"Registration Personal Information|Test ID number", re.I),
                    timeout=45_000,
                )
                if _kyc_step_visible(page):
                    return
            except AssertionError:
                self._advance_offer_wizard_until_kyc(page)
                _ensure_english_ui(page)
                require_english_browse_ui(page)
                listing._after_5g_bb_offer_selected()
                order.next_step()
                self._advance_offer_wizard_until_kyc(page)
                try:
                    expect(page.locator("body")).to_contain_text(
                        re.compile(r"Registration Personal Information|Test ID number", re.I),
                        timeout=30_000,
                    )
                    if _kyc_step_visible(page):
                        return
                except AssertionError:
                    pass
            if not _sim_visible(page):
                snippet = (page.locator("body").inner_text() or "")[:240].replace("\n", " ")
                sel = ""
                for box in page.locator("div.box").all():
                    if "selected" in (box.get_attribute("class") or ""):
                        sel = (box.inner_text() or "")[:120].replace("\n", " ")
                        break
                raise AssertionError(
                    "选套餐后未进入 KYC（Test ID）。"
                    " 请选标题不含 INBASE 的套餐；在 Dashboard 设 SALES_PORTAL_TEST_OFFER_KEY。"
                    f" 已选卡片≈{sel!r} 页面摘要: {snippet!r}"
                )
            force_browse_home(page, BASE_URL)
            clear_pending_payment_order(page, BASE_URL)
        raise AssertionError("选套餐后仍进入 SIM/激活日草稿，请 SIT 取消未完成订单后重试")

    def _kyc_address_payment(self, page: Page) -> tuple[OrderApplicationPage, KycPage]:
        """KYC → 地址 → 信用卡（含 Consent 签名前）；遇 deposit 报错由外层换 HKID 重试。"""
        order = OrderApplicationPage(page)
        kyc = KycPage(page)
        kyc.fill_hkid_and_upload()
        kyc.ensure_id_verified()
        check_deposit_or_raise_hkid_retry(page, BASE_URL)
        kyc.select_identity_method(3)
        kyc.fill_contact_mobile()
        kyc.ensure_mobile_verified()
        check_deposit_or_raise_hkid_retry(page, BASE_URL)

        address = AddressPage(page)
        address.fill_all()
        check_deposit_or_raise_hkid_retry(page, BASE_URL)

        dismiss_shop_cart_drawer(page, BASE_URL)
        payment = PaymentPage(page)
        payment.fill_card_number()
        payment.sign_card()
        payment.fill_name_on_card()
        payment.fill_expiration()
        check_deposit_or_raise_hkid_retry(page, BASE_URL)
        payment.advance_after_payment_signature()
        return order, kyc

    def _wizard_through_sim_with_hkid_retry(
        self, page: Page
    ) -> tuple[OrderApplicationPage, KycPage, SimServicePage]:
        max_hkid_retries = 15 if should_track_hkid_usage() else 3
        order: OrderApplicationPage | None = None
        kyc: KycPage | None = None
        for hkid_attempt in range(max_hkid_retries):
            try:
                if hkid_attempt > 0:
                    self._reach_offer(ProductListingPage(page))
                order, kyc = self._kyc_address_payment(page)
                check_deposit_or_raise_hkid_retry(page, BASE_URL)
                proceed_to_sim_step(page)
                check_deposit_or_raise_hkid_retry(page, BASE_URL)
                break
            except (DepositCartHkidRetry, KycOcrHkidRetry) as exc:
                bad = kyc.last_hkid if kyc else None
                print(f"[tc100] HKID retry {hkid_attempt + 1}/{max_hkid_retries}: {exc}")
                if bad:
                    if should_track_hkid_usage():
                        if isinstance(exc, KycOcrHkidRetry):
                            mark_hkid_ocr_failure(bad)
                        else:
                            mark_hkid_deposit_conflict(bad)
                    else:
                        release_hkid_allocation()
                else:
                    release_hkid_allocation()
                clear_stale_5g_bb_draft(page, BASE_URL)
                force_browse_home(page, BASE_URL)
        else:
            raise AssertionError(
                f"deposit/cart 报错已换 {max_hkid_retries} 个 HKID 仍失败；"
                f"pool 剩余≈{pool_remaining_count()}"
            )

        assert order is not None and kyc is not None
        sim = SimServicePage(page)
        sim.fill_sim_ids()
        sim.agree_terms()
        sim.sign_consent()
        return order, kyc, sim

    def _mark_pool_usage(self, kyc: KycPage, sim: SimServicePage) -> None:
        if should_track_hkid_usage() and kyc.last_hkid:
            mark_hkid_used(kyc.last_hkid, reason="order_success")
        if should_track_sim_usage() and sim.last_sim_pair:
            mark_sim_pair_used(sim.last_sim_pair[0])

    def _assert_no_gateway_popup(self, page: Page, *, wait_ms: int = 5_000) -> None:
        ctx = page.context
        count_before = len(ctx.pages)
        page.wait_for_timeout(wait_ms)
        for p in ctx.pages[count_before:]:
            if p.is_closed():
                continue
            url = p.url or ""
            if "paygwuat" in url or "checkout/transaction" in url:
                raise AssertionError(f"Cashier 路径不应打开支付网关: {url}")

    @pytest.mark.smoke
    def test_tc100_5gbb_online_payment(self, logged_in_page: Page) -> None:
        page = logged_in_page

        if self._try_finish_resumed_step8(page):
            expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
            return

        try:
            self._reach_offer(ProductListingPage(page))
        except AssertionError:
            if self._try_finish_resumed_step8(page):
                expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
                return
            raise

        order, kyc, sim = self._wizard_through_sim_with_hkid_retry(page)

        order.next_step()

        pm = PaymentMethodPage(page)
        pm.expect_on_step()
        pm.pick_online_payment()

        step8 = Step8CompletePage(page)
        popup = step8.obtain_gateway_popup(page.context, on_trigger=lambda: order.next_step())

        GatewayPaymentPage(popup).complete_payment()
        if not popup.is_closed():
            try:
                popup.close()
            except Exception:
                pass
        page.bring_to_front()
        page.wait_for_load_state("networkidle")
        step8.complete_online_via_status_check()
        result = PaymentResultPage(page)
        result.close_status_overlay()
        result.back_to_index()

        expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
        self._mark_pool_usage(kyc, sim)

    @pytest.mark.smoke
    def test_tc100_5gbb_cash_payment(self, logged_in_page: Page) -> None:
        page = logged_in_page
        install_payment_txn_capture(page)
        self._reach_offer(ProductListingPage(page))
        order, kyc, sim = self._wizard_through_sim_with_hkid_retry(page)

        order.next_step()
        pm = PaymentMethodPage(page)
        pm.expect_on_step()
        pm.pick_cashier()
        order.next_step()
        self._assert_no_gateway_popup(page)

        step8 = Step8CompletePage(page)
        step8.complete_cashier_via_status_check()
        PaymentResultPage(page).back_to_index()

        expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
        self._mark_pool_usage(kyc, sim)

    @pytest.mark.smoke
    def test_tc100_5gbb_direct_sale_payment(self, logged_in_page_sdir: Page) -> None:
        page = logged_in_page_sdir
        self._reach_offer(ProductListingPage(page))
        OrderApplicationPage(page).fill_second_agent_if_required()
        order, kyc, sim = self._wizard_through_sim_with_hkid_retry(page)

        from conftest import recover_portal_session_if_needed

        order.next_step()
        recover_portal_session_if_needed(page)
        pm = PaymentMethodPage(page)
        pm.expect_on_step()
        pm.pick_direct_sale_payment()
        order.next_step()
        self._assert_no_gateway_popup(page)

        step8 = Step8CompletePage(page)
        step8.complete_direct_sale_via_status_check()
        PaymentResultPage(page).back_to_index()

        expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
        self._mark_pool_usage(kyc, sim)

    @pytest.mark.smoke
    def test_tc100_5gbb_fortress_payment(self, logged_in_page_fortress: Page) -> None:
        page = logged_in_page_fortress
        self._reach_offer(ProductListingPage(page))
        FortressShopPage(page).prepare_after_select_offer()
        order, kyc, sim = self._wizard_through_sim_with_hkid_retry(page)

        order.next_step()
        pm = PaymentMethodPage(page)
        pm.expect_on_step()
        pm.pick_fortress_payment()
        order.next_step()
        self._assert_no_gateway_popup(page)

        step8 = Step8CompletePage(page)
        step8.complete_fortress_via_status_check()
        PaymentResultPage(page).back_to_index()

        expect(page.locator("app-new-header")).to_be_visible(timeout=30_000)
        self._mark_pool_usage(kyc, sim)
