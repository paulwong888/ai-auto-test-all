"""支付网关弹窗：SIT wwwuat/paygwuat；PPD 可能跳 CyberSource Secure Acceptance。"""
import re

from playwright.sync_api import BrowserContext, Frame, Page, expect

from data.credit_card_factory import get_gateway_card

# 选 Online Payment 后 popup / 手动打开网关：不可达时秒级失败，避免 90s+180s 空等
PREFLIGHT_TIMEOUT_MS = 8_000
GATEWAY_GOTO_TIMEOUT_MS = 20_000
GATEWAY_DOM_TIMEOUT_MS = 10_000
GATEWAY_READY_TIMEOUT_MS = 15_000

GATEWAY_URL_HINT = re.compile(
    r"paygwuat|checkout/transaction|three\.com\.hk|cybersource\.com", re.I
)
CYBERSOURCE_URL_HINT = re.compile(r"cybersource\.com", re.I)
CYBERSOURCE_PAY_BTN_RE = re.compile(r"^(Pay|Submit|Review|Continue)$", re.I)
CONN_ERR_RE = re.compile(
    r"can't be reached|ERR_CONNECTION|took too long|DNS_PROBE|NET::ERR|chrome-error",
    re.I,
)

GATEWAY_HOST = "wwwuat.three.com.hk"


def gateway_connection_error(page: Page) -> str | None:
    try:
        url = page.url or ""
    except Exception:
        return "page closed"
    if "chrome-error" in url.lower():
        return f"browser error page ({url})"
    try:
        body = page.locator("body").inner_text()
    except Exception:
        return None
    if CONN_ERR_RE.search(body):
        return body[:400]
    if CONN_ERR_RE.search(url):
        return url
    return None


def preflight_payment_gateway(ctx: BrowserContext, *, host: str = GATEWAY_HOST) -> None:
    """Worker 到 wwwuat 不通时在选 Online Payment 后立刻失败。"""
    probe = f"https://{host}/"
    try:
        ctx.request.get(probe, timeout=PREFLIGHT_TIMEOUT_MS, fail_on_status_code=False)
    except Exception as exc:
        raise AssertionError(
            "支付网关 host 不可达（worker 无法访问 wwwuat.three.com.hk）。"
            "请为 ai-auto-test-playwright-worker 配置内网 DNS/路由后再 Run。"
            f" probe={probe!r} err={exc!r}"
        ) from exc


def _is_cybersource_gateway(page: Page) -> bool:
    return bool(CYBERSOURCE_URL_HINT.search(page.url or ""))


def _roots_for_gateway(page: Page) -> list[Page | Frame]:
    roots: list[Page | Frame] = [page]
    for frame in page.frames:
        if frame.url and frame.url != "about:blank":
            roots.append(frame)
    return roots


def _cybersource_form_visible(page: Page) -> bool:
    name_sel = (
        'input[name="bill_to_forename"], input[name="bill_to_surname"], '
        'input[name="first_name"], input[name="last_name"]'
    )
    card_sel = (
        'input[name="card_number"], input[id*="card"], input[autocomplete="cc-number"]'
    )
    for root in _roots_for_gateway(page):
        for sel in (name_sel, card_sel):
            if root.locator(sel).count() > 0:
                try:
                    if root.locator(sel).first.is_visible():
                        return True
                except Exception:
                    pass
        for label in (
            re.compile(r"first\s*name", re.I),
            re.compile(r"card\s*number", re.I),
            re.compile(r"信用卡", re.I),
        ):
            loc = root.get_by_label(label)
            if loc.count() > 0:
                try:
                    if loc.first.is_visible():
                        return True
                except Exception:
                    pass
    for root in _roots_for_gateway(page):
        btn = root.get_by_role("button", name=CYBERSOURCE_PAY_BTN_RE)
        if btn.count() > 0:
            try:
                if btn.first.is_visible():
                    return True
            except Exception:
                pass
    return False


def _legacy_gateway_ready(page: Page) -> bool:
    pay_btn = page.get_by_role("button", name="付款")
    if pay_btn.count() > 0:
        try:
            if pay_btn.first.is_visible():
                return True
        except Exception:
            pass
    url = page.url or ""
    if GATEWAY_URL_HINT.search(url) and not _is_cybersource_gateway(page):
        return True
    return False


def _gateway_ui_ready(page: Page) -> bool:
    if _is_cybersource_gateway(page) and _cybersource_form_visible(page):
        return True
    return _legacy_gateway_ready(page)


def assert_gateway_reachable(page: Page, *, context: str = "") -> None:
    """popup / 新 tab 打开后快速判定是否为 Chrome 网络错误页。"""
    suffix = f" {context}" if context else ""
    try:
        page.wait_for_load_state("domcontentloaded", timeout=GATEWAY_DOM_TIMEOUT_MS)
    except Exception:
        pass

    conn_err = gateway_connection_error(page)
    if conn_err:
        raise AssertionError(
            "支付网关页无法访问"
            f"{suffix}。请检查 worker 到支付网关的路由。"
            f" URL={page.url!r} 页面={conn_err[:200]}"
        )

    if _gateway_ui_ready(page):
        return

    attempts = max(6, GATEWAY_READY_TIMEOUT_MS // 500)
    for _ in range(attempts):
        conn_err = gateway_connection_error(page)
        if conn_err:
            raise AssertionError(
                f"支付网关页无法访问{suffix}。URL={page.url!r} 页面={conn_err[:200]}"
            )
        if _gateway_ui_ready(page):
            return
        page.wait_for_timeout(500)

    kind = "CyberSource 卡号区或 Pay" if _is_cybersource_gateway(page) else "「付款」"
    raise AssertionError(
        f"支付网关页无响应{suffix}（{GATEWAY_READY_TIMEOUT_MS}ms 内未见 {kind}）。"
        f" URL={page.url!r}"
    )


def gateway_page_usable(page: Page) -> bool:
    try:
        assert_gateway_reachable(page)
        return True
    except AssertionError:
        return False


class GatewayPaymentPage:
    _NAME_FIELD_RE = re.compile(r"名字\s*\*?")
    _SURNAME_FIELD_RE = re.compile(r"姓氏\s*\*?")

    def __init__(self, page: Page) -> None:
        self.page = page

    def wait_ready(self) -> None:
        assert_gateway_reachable(self.page, context="（wait_ready）")
        if _is_cybersource_gateway(self.page):
            return
        expect(self.page.get_by_role("button", name="付款").first).to_be_visible(
            timeout=GATEWAY_READY_TIMEOUT_MS
        )

    def _raise_if_payment_alert(self) -> None:
        alert = self.page.get_by_role("alert")
        if alert.count() == 0:
            return
        try:
            if not alert.first.is_visible():
                return
            txt = (alert.first.inner_text() or "").strip()
        except Exception:
            return
        if txt:
            raise AssertionError(f"支付页 alert 阻止继续：{txt[:400]}")

    def _name_field(self):
        for root in (self.page, *self.page.frames):
            loc = root.get_by_role("textbox", name=self._NAME_FIELD_RE)
            if loc.count() > 0:
                return loc.first
        return self.page.get_by_role("textbox", name=self._NAME_FIELD_RE).first

    def _surname_field(self):
        for root in (self.page, *self.page.frames):
            loc = root.get_by_role("textbox", name=self._SURNAME_FIELD_RE)
            if loc.count() > 0:
                return loc.first
        return self.page.get_by_role("textbox", name=self._SURNAME_FIELD_RE).first

    def _name_field_visible(self) -> bool:
        try:
            field = self._name_field()
            return field.count() > 0 and field.is_visible()
        except Exception:
            return False

    def _enter_card_form(self) -> None:
        """wwwuat 汇总页只有金额+付款；paygwuat 需先点 Visa / 付款 才出现填卡区。"""
        if self._name_field_visible():
            return

        self._raise_if_payment_alert()

        visa = self.page.get_by_role("img", name=re.compile(r"^Visa$", re.I))
        if visa.count() > 0:
            try:
                visa.first.click()
                self.page.wait_for_timeout(600)
            except Exception:
                pass
        if self._name_field_visible():
            return

        section = self.page.locator(".d-flex.py-4").first
        if section.count() > 0:
            try:
                if section.is_visible():
                    section.click()
                    self.page.wait_for_timeout(600)
            except Exception:
                pass
        if self._name_field_visible():
            return

        pay = self.page.get_by_role("button", name="付款").first
        expect(pay).to_be_visible(timeout=10_000)
        pay.scroll_into_view_if_needed()
        try:
            with self.page.expect_navigation(timeout=20_000, wait_until="domcontentloaded"):
                pay.click(force=True)
        except Exception:
            pay.click(force=True)
            self.page.wait_for_load_state("domcontentloaded")

        for _ in range(40):
            self._raise_if_payment_alert()
            if self._name_field_visible():
                return
            if re.search(r"paygwuat", self.page.url or "", re.I):
                break
            self.page.wait_for_timeout(500)

        expect(self._name_field()).to_be_visible(timeout=15_000)

    def fill_payer(self) -> None:
        card = get_gateway_card()
        self._enter_card_form()
        first = self._name_field()
        expect(first).to_be_visible(timeout=15_000)
        first.fill(card["first_name"])
        self._surname_field().fill(card["last_name"])

    def _loc_in_form(self, factory):
        for root in (self.page, *self.page.frames):
            loc = factory(root)
            if loc.count() > 0:
                return loc.first
        return factory(self.page).first

    def fill_card(self) -> None:
        card = get_gateway_card()
        visa = self._loc_in_form(lambda r: r.get_by_role("radio", name="Visa"))
        if visa.count() > 0:
            visa.check(force=True)
        self._loc_in_form(
            lambda r: r.get_by_role("textbox", name=re.compile(r"信用卡號碼\s*\*?"))
        ).fill(card["number"])
        self._loc_in_form(lambda r: r.get_by_label(re.compile(r"到期月份\s*\*?"))).select_option(
            card["month"]
        )
        self._loc_in_form(lambda r: r.get_by_label(re.compile(r"到期年份\s*\*?"))).select_option(
            card["year"]
        )
        self._loc_in_form(
            lambda r: r.get_by_role("textbox", name=re.compile(r"CVN\s*\*?"))
        ).fill(card["cvn"])

    def submit_pay(self) -> None:
        pay_btn = self.page.get_by_role("button", name="付款").last
        expect(pay_btn).to_be_enabled(timeout=15_000)
        pay_btn.click()
        self.page.wait_for_url(
            re.compile(
                r"purchaseStatus=SUCCESS|checkout/transaction|redirectView|three\.com\.hk|cybersource\.com",
            ),
            timeout=120_000,
        )

    def _fill_in_roots(self, factory, value: str) -> bool:
        for root in _roots_for_gateway(self.page):
            loc = factory(root)
            if loc.count() == 0:
                continue
            field = loc.first
            try:
                if not field.is_visible():
                    continue
                field.fill("")
                field.fill(value)
                return True
            except Exception:
                continue
        return False

    def _select_in_roots(self, factory, value: str) -> bool:
        for root in _roots_for_gateway(self.page):
            loc = factory(root)
            if loc.count() == 0:
                continue
            try:
                loc.first.select_option(value)
                return True
            except Exception:
                continue
        return False

    def _click_cybersource_pay(self) -> None:
        for root in _roots_for_gateway(self.page):
            for name in (CYBERSOURCE_PAY_BTN_RE, re.compile(r"^Pay$", re.I)):
                btn = root.get_by_role("button", name=name)
                if btn.count() == 0:
                    continue
                candidate = btn.last
                try:
                    expect(candidate).to_be_enabled(timeout=15_000)
                    candidate.click()
                    return
                except Exception:
                    continue
        raise AssertionError("CyberSource 页未找到可点击的 Pay/Submit 按钮")

    def _cybersource_fill_payer(self, card: dict[str, str]) -> None:
        """PPD CyberSource：先 First / Last name，再 Card type。"""
        first_ok = self._fill_in_roots(
            lambda r: r.locator('input[name="bill_to_forename"]'),
            card["first_name"],
        ) or self._fill_in_roots(
            lambda r: r.get_by_label(re.compile(r"first\s*name", re.I)),
            card["first_name"],
        ) or self._fill_in_roots(
            lambda r: r.get_by_placeholder(re.compile(r"first\s*name", re.I)),
            card["first_name"],
        )
        last_ok = self._fill_in_roots(
            lambda r: r.locator('input[name="bill_to_surname"]'),
            card["last_name"],
        ) or self._fill_in_roots(
            lambda r: r.get_by_label(re.compile(r"last\s*name", re.I)),
            card["last_name"],
        ) or self._fill_in_roots(
            lambda r: r.get_by_placeholder(re.compile(r"last\s*name", re.I)),
            card["last_name"],
        )
        if not first_ok or not last_ok:
            raise AssertionError(
                "CyberSource 页未找到 First name / Last name 输入框。"
                f" first_ok={first_ok} last_ok={last_ok} url={self.page.url!r}"
            )

    def _cybersource_select_visa(self) -> None:
        for root in _roots_for_gateway(self.page):
            visa_radio = root.get_by_role("radio", name=re.compile(r"^Visa$", re.I))
            if visa_radio.count() > 0:
                try:
                    visa_radio.first.check(force=True)
                    self.page.wait_for_timeout(300)
                    return
                except Exception:
                    pass
            visa_labeled = root.locator("label").filter(has_text=re.compile(r"^Visa$", re.I))
            if visa_labeled.count() > 0:
                try:
                    visa_labeled.first.click(force=True)
                    self.page.wait_for_timeout(300)
                    return
                except Exception:
                    pass
            card_type = root.locator('select[name="card_type"]')
            if card_type.count() > 0:
                try:
                    card_type.first.select_option(label="Visa")
                    self.page.wait_for_timeout(300)
                    return
                except Exception:
                    try:
                        card_type.first.select_option(value="001")
                        self.page.wait_for_timeout(300)
                        return
                    except Exception:
                        pass
        raise AssertionError(
            "CyberSource 页未找到 Card type = Visa（radio / label / select）。"
            f" url={self.page.url!r}"
        )

    def _complete_cybersource(self) -> None:
        """PPD Secure Acceptance：First/Last → Visa → 卡号/有效期/CVN → Pay。"""
        self.wait_ready()
        card = get_gateway_card()
        self._cybersource_fill_payer(card)
        self._cybersource_select_visa()
        number = card["number"].replace(" ", "")
        if not self._fill_in_roots(
            lambda r: r.locator('input[name="card_number"]'),
            number,
        ) and not self._fill_in_roots(
            lambda r: r.get_by_label(re.compile(r"card\s*number", re.I)),
            number,
        ):
            self._fill_in_roots(
                lambda r: r.get_by_placeholder(re.compile(r"card", re.I)),
                number,
            )

        exp_combo = f"{card['month']}/{card['year'][-2:]}"
        if not self._fill_in_roots(
            lambda r: r.locator('input[name="card_expiry_date"]'),
            exp_combo,
        ):
            self._fill_in_roots(
                lambda r: r.get_by_placeholder(re.compile(r"expir", re.I)),
                exp_combo,
            )
            self._select_in_roots(
                lambda r: r.get_by_label(re.compile(r"expir.*month", re.I)),
                card["month"],
            )
            self._select_in_roots(
                lambda r: r.get_by_label(re.compile(r"expir.*year", re.I)),
                card["year"],
            )

        self._fill_in_roots(
            lambda r: r.locator('input[name="card_cvn"]'),
            card["cvn"],
        ) or self._fill_in_roots(
            lambda r: r.get_by_label(re.compile(r"cvn|cvv|cvc", re.I)),
            card["cvn"],
        )

        self._click_cybersource_pay()
        self._wait_cybersource_processing_done()

    def _wait_cybersource_processing_done(self, timeout_ms: int = 120_000) -> None:
        """PPD：Pay 后网关自行处理并关闭弹窗；主页面再点 Check Payment Status。"""
        self.page.wait_for_timeout(500)
        if self.page.is_closed():
            return
        try:
            self.page.wait_for_event("close", timeout=timeout_ms)
            return
        except Exception:
            pass
        if self.page.is_closed():
            return
        try:
            self.page.wait_for_load_state("networkidle", timeout=min(60_000, timeout_ms))
        except Exception:
            pass
        if self.page.is_closed():
            return
        print(
            "[gateway] CyberSource popup still open after Pay; "
            f"url={self.page.url!r} — continue on portal Check Payment Status"
        )

    def complete_payment(self) -> None:
        """进入填卡页 → 填表 → 付款 → 等待成功回跳。"""
        if _is_cybersource_gateway(self.page):
            self._complete_cybersource()
            return
        self.wait_ready()
        self.fill_payer()
        self.fill_card()
        self.submit_pay()
