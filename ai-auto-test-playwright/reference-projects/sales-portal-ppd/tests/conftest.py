import os
import re
from pathlib import Path
from urllib.parse import urlparse

import pytest
from playwright.sync_api import Browser, BrowserContext, Page, expect

BASE_URL = os.environ.get(
    "PYTEST_BASE_URL",
    "https://sales-portal-ogp-crm.apps.ocpppd.three.com.hk/",
).rstrip("/") + "/"
FIXTURES_DIR = Path(__file__).parent / "fixtures"
AUTH_FILE = FIXTURES_DIR / "auth.json"


@pytest.fixture(scope="session", autouse=True)
def configure_test_id_attribute(playwright) -> None:
    playwright.selectors.set_test_id_attribute("data-test")


@pytest.fixture(autouse=True)
def reset_sim_data_allocation():
    from data.sim_factory import consume_allocated_sim_pair, reset_sim_allocation

    reset_sim_allocation()
    yield
    consume_allocated_sim_pair(reason="test_run")
    reset_sim_allocation()


@pytest.fixture(autouse=True)
def reset_hkid_data_allocation():
    from data.hkid_factory import consume_allocated_hkid, reset_hkid_allocation

    reset_hkid_allocation()
    yield
    consume_allocated_hkid(reason="test_run")
    reset_hkid_allocation()


@pytest.fixture(scope="session")
def browser_context_args(browser_context_args: dict) -> dict:
    return {
        **browser_context_args,
        "base_url": BASE_URL,
        # 自签证书环境
        "ignore_https_errors": True,
        # 对齐 Worker noVNC 1280×900 虚拟屏；viewport 720 + 窗口 900 时底部购物车条仍在画面内
        "viewport": {"width": 1280, "height": 720},
    }


@pytest.fixture(scope="session")
def browser_type_launch_args(browser_type_launch_args: dict) -> dict:
    w = os.environ.get("WORKER_DISPLAY_WIDTH", "1280")
    h = os.environ.get("WORKER_DISPLAY_HEIGHT", "900")
    existing = [
        a
        for a in (browser_type_launch_args.get("args") or [])
        if not a.startswith("--window-size=") and a != "--start-maximized"
    ]
    existing.extend([f"--window-size={w},{h}", "--window-position=0,0"])
    return {**browser_type_launch_args, "args": existing}


def _portal_home_visible(page: Page, timeout_ms: int = 3_000) -> bool:
    try:
        expect(page.locator("app-new-header")).to_be_visible(timeout=timeout_ms)
        return True
    except AssertionError:
        return False


def _sso_login_visible(page: Page, timeout_ms: int = 15_000) -> bool:
    try:
        expect(page.get_by_role("textbox", name="Username or email")).to_be_visible(
            timeout=timeout_ms
        )
        return True
    except AssertionError:
        return False


def _looks_like_sso_url(page: Page) -> bool:
    u = (page.url or "").lower()
    return (
        "rhsso" in u
        or "/auth/realms/" in u
        or "openid-connect/auth" in u
        or "/login/oauth2" in u
    )


def _on_portal_origin(page: Page) -> bool:
    base_host = urlparse(BASE_URL).netloc.lower()
    page_host = urlparse(page.url or "").netloc.lower()
    return bool(base_host) and page_host == base_host


def _trigger_oauth_login_redirect(page: Page) -> None:
    """根路径常只返回 SPA 壳而不跳 RHSSO；走 Spring OAuth2 入口拉起重定向。"""
    if not _on_portal_origin(page):
        return
    oidc = BASE_URL.rstrip("/") + "/oauth2/authorization/oidc"
    page.goto(oidc, wait_until="domcontentloaded", timeout=120_000)


def complete_portal_login(page: Page) -> None:
    """SSO 之后：POS → 清待付款/草稿回 Browse → English（与人工操作顺序一致）。"""
    from pages.user_selection_page import UserSelectionPage
    from pages.overlay_helpers import ensure_fresh_5g_bb_browse_after_pos

    UserSelectionPage(page).ensure_pos_account()
    ensure_fresh_5g_bb_browse_after_pos(page, BASE_URL)
    _ensure_english_ui(page)


def recover_portal_session_if_needed(page: Page) -> bool:
    """向导中途跳 Keycloak 时重新 SSO 并恢复 SALES_PORTAL_POS_ACCOUNT 子账号。"""
    if not (_looks_like_sso_url(page) or _sso_login_visible(page, timeout_ms=2_000)):
        return False
    _sso_login(page.context, page, save_auth=False)
    return True


def _sso_login(context: BrowserContext, page: Page, *, save_auth: bool = False) -> None:
    from pages.sso_login_page import SsoLoginPage

    sso = SsoLoginPage(page)
    sso.login()
    complete_portal_login(page)
    if save_auth:
        AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
        context.storage_state(path=str(AUTH_FILE))


def _create_auth_file(browser: Browser) -> None:
    """供 scripts/refresh_sso_login 等离线刷新 auth.json 使用。"""
    context = browser.new_context(ignore_https_errors=True, base_url=BASE_URL)
    page = context.new_page()
    try:
        page.goto(BASE_URL, wait_until="domcontentloaded", timeout=120_000)
        _ensure_portal_session(context, page, save_auth=True)
    finally:
        context.close()


def _ensure_portal_session(
    context: BrowserContext, page: Page, *, save_auth: bool = False
) -> None:
    from pages.user_selection_page import UserSelectionPage

    # Keycloak 重定向页：不要先等门户顶栏 / Choose account（各白等数秒）
    if _looks_like_sso_url(page):
        _sso_login(context, page, save_auth=save_auth)
        return
    if _sso_login_visible(page, timeout_ms=2_000):
        _sso_login(context, page, save_auth=save_auth)
        return

    if _portal_home_visible(page, timeout_ms=2_000):
        return
    if UserSelectionPage(page).is_choose_account_visible(timeout_ms=3_000):
        complete_portal_login(page)
        if save_auth:
            AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
            context.storage_state(path=str(AUTH_FILE))
        return
    if _on_portal_origin(page) and not _looks_like_sso_url(page):
        _trigger_oauth_login_redirect(page)
        if _looks_like_sso_url(page) or _sso_login_visible(page, timeout_ms=5_000):
            _sso_login(context, page, save_auth=save_auth)
            return
        if _portal_home_visible(page, timeout_ms=3_000):
            return
        if UserSelectionPage(page).is_choose_account_visible(timeout_ms=3_000):
            complete_portal_login(page)
            if save_auth:
                AUTH_FILE.parent.mkdir(parents=True, exist_ok=True)
                context.storage_state(path=str(AUTH_FILE))
            return
    if _sso_login_visible(page, timeout_ms=15_000):
        _sso_login(context, page, save_auth=save_auth)
        return
    if _portal_home_visible(page, timeout_ms=5_000):
        return
    _sso_login(context, page, save_auth=save_auth)


_ENGLISH_CHROME_RE = re.compile(
    r"PLAN CATALOGUE|Featured Monthly Plans|New Subscription|Existing Subscription",
    re.I,
)
_CHINESE_BROWSE_CHROME_RE = re.compile(r"計劃目錄|新增訂閱|現有訂閱")


def _portal_body_text(page: Page) -> str:
    try:
        return page.locator("body").inner_text(timeout=2_000)
    except Exception:
        return ""


def _english_ui_active(page: Page) -> bool:
    """English 单选≠英文界面：必须可见英文 Browse 顶栏/目录文案且非中文目录 chrome。"""
    body = _portal_body_text(page)
    if _CHINESE_BROWSE_CHROME_RE.search(body):
        return False
    return bool(_ENGLISH_CHROME_RE.search(body))


def _persist_portal_locale_en(page: Page) -> None:
    """对齐 ngx-webstorage / account.identity：sessionStorage['locale'] = \"en\"。"""
    page.evaluate(
        """() => {
          sessionStorage.setItem('locale', JSON.stringify('en'));
        }"""
    )


def _click_english_language(page: Page) -> bool:
    """点 English（PrimeNG SelectButton 暴露为 role=radio）；中文 chrome 时先 中文 再 English。"""
    _persist_portal_locale_en(page)
    if _CHINESE_BROWSE_CHROME_RE.search(_portal_body_text(page)):
        zh = page.get_by_role("radio", name=re.compile(r"^中文$"))
        if zh.count() > 0:
            try:
                zh.first.click(force=True)
                page.wait_for_timeout(350)
            except Exception:
                pass
    for locator in (
        page.get_by_role("radio", name=re.compile(r"^English$", re.I)),
        page.locator("p-selectbutton").first.get_by_text("English", exact=True),
        page.get_by_text("English", exact=True),
    ):
        if locator.count() == 0:
            continue
        target = locator.first
        try:
            target.scroll_into_view_if_needed()
        except Exception:
            pass
        try:
            if target.get_attribute("role") == "radio":
                target.check()
            else:
                target.click(force=True)
        except Exception:
            target.click(force=True)
        page.wait_for_load_state("networkidle")
        page.wait_for_timeout(400)
        _persist_portal_locale_en(page)
        return True
    return False


def _ensure_english_ui(page: Page) -> None:
    """登录/重登后切 English，并等到 PLAN CATALOGUE 等英文 Browse chrome（PPD 勿停留在中文目录）。"""
    for attempt in range(3):
        if _english_ui_active(page):
            return
        if not _click_english_language(page):
            break
        try:
            expect(page.locator("body")).to_contain_text(
                _ENGLISH_CHROME_RE, timeout=8_000
            )
        except AssertionError:
            continue
        if _english_ui_active(page):
            return
    page.wait_for_timeout(200)


def require_english_browse_ui(page: Page) -> None:
    """Browse 选套餐前断言：界面须为英文（非仅 English 单选选中）。"""
    _ensure_english_ui(page)
    body = _portal_body_text(page)
    if _CHINESE_BROWSE_CHROME_RE.search(body) or not _ENGLISH_CHROME_RE.search(body):
        snippet = body[:220].replace("\n", " ")
        raise AssertionError(
            "门户 Browse 界面不是英文：请确认 English 切换生效（应为 PLAN CATALOGUE / New Subscription）。"
            f" 页面摘要: {snippet!r}"
        )


def _open_logged_in_page(context: BrowserContext) -> Page:
    """登录 → POS → 清草稿回 Browse → English（再选用例内 5G BB 等步骤）。"""
    page = context.new_page()
    page.goto(BASE_URL, wait_until="domcontentloaded", timeout=120_000)
    _ensure_portal_session(context, page, save_auth=False)
    from pages.user_selection_page import UserSelectionPage
    from pages.overlay_helpers import ensure_fresh_5g_bb_browse_after_pos

    UserSelectionPage(page).ensure_pos_account()
    ensure_fresh_5g_bb_browse_after_pos(page, BASE_URL)
    _ensure_english_ui(page)
    return page


@pytest.fixture()
def logged_in_page(context: BrowserContext):
    """每次用例新建 context（走 pytest-playwright `context`，与 `--video` / trace 一致）。"""
    page = _open_logged_in_page(context)
    yield page
    page.close()


@pytest.fixture()
def logged_in_page_sdir(context: BrowserContext, monkeypatch: pytest.MonkeyPatch):
    """登录并在 Choose user account 选择 CRM-AUTOTEST-SDIR（Direct Sale）。"""
    from data.account_factory import POS_ACCOUNT_DIRECT_SALES

    monkeypatch.setenv("SALES_PORTAL_POS_ACCOUNT", POS_ACCOUNT_DIRECT_SALES)
    page = _open_logged_in_page(context)
    yield page
    page.close()


@pytest.fixture()
def logged_in_page_fortress(context: BrowserContext, monkeypatch: pytest.MonkeyPatch):
    """登录并在 Choose user account 选择 CRM-AUTOTEST-FORTRESS（Fortress Payment）。"""
    from data.account_factory import POS_ACCOUNT_FORTRESS

    monkeypatch.setenv("SALES_PORTAL_POS_ACCOUNT", POS_ACCOUNT_FORTRESS)
    page = _open_logged_in_page(context)
    yield page
    page.close()


@pytest.fixture()
def logged_in_page_simonly(context: BrowserContext, monkeypatch: pytest.MonkeyPatch):
    """登录并在 Choose user account 选择 CRM-AUTOTEST-PREPAID001（Sim Only TC-100）。"""
    from data.account_factory import POS_ACCOUNT_SIM_ONLY

    monkeypatch.setenv("SALES_PORTAL_POS_ACCOUNT", POS_ACCOUNT_SIM_ONLY)
    page = _open_logged_in_page(context)
    yield page
    page.close()
