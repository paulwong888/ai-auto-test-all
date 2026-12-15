"""KYC / 客户身份验证阶段 Page Object。"""
import os
import re

from playwright.sync_api import Page, expect

from data.kyc_factory import (
    get_contact_mobile,
    get_manual_kyc_names,
    get_mobile,
    get_test_hkid,
    use_ppd_manual_kyc,
)
from data.upload_factory import get_hkid_image
from pages.overlay_helpers import (
    KycOcrHkidRetry,
    complete_otp_if_present,
    dismiss_countdown_confirm_dialog,
    dismiss_privacy_policy_dialog,
)

_ID_ERROR_PATTERN = re.compile(r"fail|error|invalid|拒绝|失敗|失败", re.I)
_DOC_TYPE_OTHERS = re.compile(r"^(Others|Other(\(s\))?|其他)$", re.I)
_MOBILE_VERIFY_HINT = re.compile(
    r"Please verify the mobile|請驗證手機|请验证手机|請驗證手機號碼|请验证手机号",
    re.I,
)
_EMAIL_FIELD_RE = re.compile(r"^Email$|Email Address|電郵|电邮|郵箱", re.I)


class KycPage:
    def __init__(self, page: Page) -> None:
        self.page = page
        self.last_hkid: str | None = None
        self.test_id_input = page.get_by_role(
            "textbox", name=re.compile(r"Test ID number \(override", re.I)
        ).first
        self.hkid_upload = page.locator("#hkIdUpload")
        self.credit_check_button = page.get_by_role("button", name="Credit Check").first
        self.contact_mobile = page.get_by_role("textbox", name="Contact Mobile").first

    def _personal_region(self):
        return self.page.get_by_role(
            "region", name=re.compile(r"Registration Personal Information", re.I)
        ).first

    def _personal_section_root(self):
        """含 Personal Information 标题的最近容器（PPD 可能无 region role）。"""
        region = self._personal_region()
        if region.count() > 0:
            return region
        by_text = self.page.locator("div, section, article, p-panel").filter(
            has_text=re.compile(r"Registration Personal Information", re.I)
        )
        if by_text.count() > 0:
            return by_text.first
        return self.page.locator("body")

    def _force_click(self, locator) -> None:
        locator.evaluate(
            "el => el.scrollIntoView({block: 'center', inline: 'nearest'})"
        )
        self.page.wait_for_timeout(250)
        try:
            locator.click(force=True, timeout=8_000)
        except Exception:
            locator.evaluate("el => el.click()")
        self.page.wait_for_timeout(300)

    def _expand_personal_information(self) -> None:
        """展开 Registration Personal Information（勿用全局 i.nth(2)，易 outside viewport）。"""
        try:
            if self._resolve_test_id_input().is_visible():
                return
        except Exception:
            pass
        btn = self.page.get_by_role(
            "button", name=re.compile(r"Registration Personal Information", re.I)
        )
        if btn.count() == 0:
            btn = self.page.locator("button, [role='button']").filter(
                has_text=re.compile(r"Registration Personal Information", re.I)
            )
        if btn.count() > 0:
            header = btn.first
            expanded = header.get_attribute("aria-expanded")
            if expanded != "true":
                self._force_click(header)
            else:
                header.scroll_into_view_if_needed()
            return
        root = self._personal_section_root()
        for sel in (
            "i.pi-arrow-up-right-and-arrow-down-left-from-center",
            "i.pi-window-maximize",
            "i.pi-chevron-down",
            "i.pi-chevron-right",
        ):
            icon = root.locator(sel).first
            if icon.count() > 0:
                self._force_click(icon)
                return

    def _reveal_upload_control(self) -> None:
        """滚到 #hkIdUpload；必要时点 Personal 区内的展开图标。"""
        region = self._personal_region()
        upload = region.locator("#hkIdUpload") if region.count() > 0 else self.hkid_upload
        if upload.count() > 0:
            upload.first.evaluate(
                "el => el.scrollIntoView({block: 'center', inline: 'nearest'})"
            )
            self.page.wait_for_timeout(200)
            if upload.first.is_visible():
                return
        root = self._personal_section_root()
        icon = root.locator(
            "i.pi-arrow-up-right-and-arrow-down-left-from-center, "
            "i.pi-window-maximize"
        ).first
        if icon.count() > 0:
            self._force_click(icon)

    def _assert_image_uploaded(self) -> None:
        zoom = self.page.get_by_role("button", name="Zoom Image").first
        try:
            expect(zoom).to_be_visible(timeout=30_000)
            return
        except AssertionError:
            pass
        has_file = self.hkid_upload.evaluate(
            """el => !!(el.files && el.files.length > 0)"""
        )
        if has_file:
            return
        raise AssertionError(
            f"身份证图片未上传成功（Confirm 后 Zoom Image 仍不可见、#hkIdUpload 无文件）。"
            f" fixture={get_hkid_image()!r}"
        )

    def _resolve_test_id_input(self):
        override = self.page.get_by_role(
            "textbox", name=re.compile(r"Test ID number \(override", re.I)
        )
        if override.count() > 0:
            return override.first
        id_number = self.page.get_by_role("textbox", name=re.compile(r"^ID Number$", re.I))
        if id_number.count() > 0:
            return id_number.first
        return self.test_id_input

    def fill_test_id(self, value: str | None = None) -> None:
        field = self._resolve_test_id_input()
        expect(field).to_be_visible(timeout=15_000)
        self.last_hkid = value or get_test_hkid()
        field.fill(self.last_hkid)

    def _id_document_type_scope(self):
        root = self._personal_section_root()
        block = root.locator("div, section, fieldset, .form-group, .form-field").filter(
            has_text=re.compile(r"ID Document Type|證件類型|证件类型", re.I)
        )
        if block.count() > 0:
            return block.first
        return root

    _DOC_TYPE_LABEL = re.compile(r"ID Document Type|證件類型|证件类型", re.I)
    _DOC_TYPE_OTHERS_LOOSE = re.compile(r"Others|Other|其他", re.I)

    def _document_type_dropdown(self, scope):
        combo = scope.get_by_role("combobox", name=self._DOC_TYPE_LABEL)
        if combo.count() > 0:
            return combo.first
        labeled = scope.locator("label, span, div").filter(has_text=self._DOC_TYPE_LABEL)
        if labeled.count() > 0:
            row = labeled.first.locator(
                "xpath=ancestor::*[contains(@class,'field') or contains(@class,'form-group')][1]"
            )
            if row.count() > 0:
                dd = row.first.locator("p-dropdown, .p-dropdown")
                if dd.count() > 0:
                    return dd.first
        dd = scope.locator("p-dropdown").filter(has_text=self._DOC_TYPE_LABEL)
        if dd.count() > 0:
            return dd.first
        for dd in scope.locator("p-dropdown, .p-dropdown").all():
            try:
                container = dd.locator(
                    "xpath=ancestor::*[contains(@class,'field') or contains(@class,'form-group')][1]"
                )
                if container.count() > 0 and self._DOC_TYPE_LABEL.search(
                    container.first.inner_text(timeout=1_000) or ""
                ):
                    return dd
            except Exception:
                continue
        return scope.locator("p-dropdown, .p-dropdown").first

    def _dropdown_display_text(self, dropdown) -> str:
        for sel in (".p-dropdown-label", "[role='combobox']", ".p-inputtext"):
            lab = dropdown.locator(sel)
            if lab.count() > 0:
                try:
                    return (lab.first.inner_text(timeout=1_000) or "").strip()
                except Exception:
                    continue
        try:
            return (dropdown.inner_text(timeout=1_000) or "").strip()
        except Exception:
            return ""

    def _others_document_type_selected(self, scope) -> bool:
        others_re = self._DOC_TYPE_OTHERS_LOOSE
        dropdown = self._document_type_dropdown(scope)
        if dropdown.count() > 0:
            shown = self._dropdown_display_text(dropdown)
            if others_re.search(shown):
                return True
            if re.search(r"^HKID$", shown, re.I):
                return False
        try:
            others = scope.get_by_role("radio", name=_DOC_TYPE_OTHERS)
            if others.count() > 0 and others.first.is_checked():
                return True
        except Exception:
            pass
        highlight = scope.locator("p-radiobutton").filter(has_text=_DOC_TYPE_OTHERS)
        if highlight.count() > 0:
            box = highlight.first.locator(".p-radiobutton-box")
            if box.count() > 0 and "p-highlight" in (box.first.get_attribute("class") or ""):
                return True
        return False

    def _list_open_dropdown_labels(self) -> list[str]:
        try:
            return self.page.evaluate(
                """() => {
                  const out = [];
                  const panels = document.querySelectorAll(
                    '.p-dropdown-panel, .p-select-overlay, .p-connected-overlay'
                  );
                  for (const panel of panels) {
                    const st = window.getComputedStyle(panel);
                    if (st.display === 'none' || st.visibility === 'hidden') continue;
                    if (panel.getClientRects().length === 0) continue;
                    for (const el of panel.querySelectorAll(
                      'li, [role="option"], .p-dropdown-item, .p-select-option'
                    )) {
                      const t = (el.textContent || '').replace(/\\s+/g, ' ').trim();
                      if (t) out.push(t);
                    }
                  }
                  return out;
                }"""
            )
        except Exception:
            return []

    def _pick_dropdown_option_others(self) -> bool:
        """PPD：在已展开的下拉面板中点选 Others（PrimeNG overlay 在 body 下）。"""
        page = self.page
        try:
            page.locator(
                ".p-dropdown-panel:visible, .p-select-overlay:visible, "
                ".p-connected-overlay:visible"
            ).first.wait_for(state="visible", timeout=8_000)
        except Exception:
            pass

        clicked = page.evaluate(
            """() => {
              const match = (t) => /^(others?|其他)$/i.test((t || '').replace(/\\s+/g, ' ').trim());
              const panels = document.querySelectorAll(
                '.p-dropdown-panel, .p-select-overlay, .p-connected-overlay'
              );
              for (const panel of panels) {
                const st = window.getComputedStyle(panel);
                if (st.display === 'none' || st.visibility === 'hidden') continue;
                if (panel.getClientRects().length === 0) continue;
                for (const el of panel.querySelectorAll(
                  'li, [role="option"], .p-dropdown-item, .p-select-option, span.p-dropdown-item-label'
                )) {
                  const t = (el.textContent || '').replace(/\\s+/g, ' ').trim();
                  if (!match(t)) continue;
                  const clickTarget = el.closest('li, [role="option"], .p-dropdown-item')
                    || el;
                  clickTarget.click();
                  return t;
                }
              }
              return null;
            }"""
        )
        if clicked:
            page.wait_for_timeout(400)
            return True

        loose = page.locator(
            ".p-dropdown-panel:visible li, "
            ".p-select-overlay:visible li, "
            ".p-connected-overlay:visible [role='option']"
        ).filter(has_text=re.compile(r"others?|其他", re.I))
        for i in range(loose.count()):
            item = loose.nth(i)
            try:
                if not item.is_visible():
                    continue
            except Exception:
                continue
            item.click(force=True, timeout=5_000)
            page.wait_for_timeout(400)
            return True

        for text in ("Others", "OTHER", "Other", "其他"):
            loc = page.get_by_text(text, exact=False)
            for i in range(loc.count()):
                row = loc.nth(i)
                try:
                    if not row.is_visible():
                        continue
                    panel = row.locator(
                        "xpath=ancestor::*[contains(@class,'p-dropdown-panel') or "
                        "contains(@class,'p-select-overlay') or contains(@class,'p-connected-overlay')][1]"
                    )
                    if panel.count() == 0:
                        continue
                    row.click(timeout=5_000)
                    page.wait_for_timeout(400)
                    return True
                except Exception:
                    continue
        return False

    def _select_document_type_dropdown_others(self, scope) -> bool:
        dropdown = self._document_type_dropdown(scope)
        if dropdown.count() == 0:
            return False
        if self._DOC_TYPE_OTHERS_LOOSE.search(self._dropdown_display_text(dropdown)):
            return True
        page = self.page
        opened = False
        for opener in (
            dropdown.locator(".p-dropdown-label"),
            dropdown.locator(".p-dropdown-trigger"),
            dropdown.locator("[role='combobox']"),
            dropdown,
        ):
            if opener.count() == 0:
                continue
            self._force_click(opener.first)
            page.wait_for_timeout(350)
            if self._pick_dropdown_option_others():
                opened = True
                break
            page.keyboard.press("Escape")
            page.wait_for_timeout(200)
        if not opened:
            return False
        page.wait_for_timeout(300)
        return self._DOC_TYPE_OTHERS_LOOSE.search(self._dropdown_display_text(dropdown))

    def select_id_document_type_others(self) -> None:
        """PPD：ID Document Type 下拉选 Others，再上传证件图（SIT 仍可走 radio）。"""
        root = self._personal_section_root()
        scope = self._id_document_type_scope()
        for sc in (scope, root):
            if self._others_document_type_selected(sc):
                return
        picked = False
        for sc in (scope, root):
            if self._select_document_type_dropdown_others(sc):
                picked = True
                break
        if not picked:
            others_re = self._DOC_TYPE_OTHERS_LOOSE
            for sc in (scope, root):
                radio = sc.get_by_role("radio", name=others_re)
                if radio.count() > 0:
                    self._force_click(radio.first)
                    picked = True
                    break
        if not picked:
            opts = self._list_open_dropdown_labels()
            snippet = (self.page.locator("body").inner_text() or "")[:320].replace("\n", " ")
            raise AssertionError(
                "未找到 ID Document Type 下拉或 Others 选项。"
                f" 下拉面版项={opts!r} url={self.page.url!r} 摘要: {snippet!r}"
            )
        self.page.wait_for_timeout(400)
        if not self._others_document_type_selected(root) and not self._others_document_type_selected(
            scope
        ):
            raise AssertionError(
                "ID Document Type 下拉未显示 Others，不能上传证件图。"
                " 请对照 noVNC 确认选项文案。"
            )

    def _resolve_name_textbox(self, en_label: str, zh_pattern: str):
        box = self.page.get_by_role(
            "textbox", name=re.compile(rf"^{re.escape(en_label)}$", re.I)
        )
        if box.count() > 0:
            return box.first
        return self.page.get_by_role(
            "textbox", name=re.compile(zh_pattern, re.I)
        ).first

    def fill_manual_personal_names(self) -> None:
        """PPD：手工填中英文姓名；尽量与 Test ID / ID Number 一致。"""
        names = get_manual_kyc_names()
        root = self._personal_section_root()
        mapping = (
            ("English Last Name", names["en_last"], r"英文姓氏|英文姓"),
            ("English Name", names["en_name"], r"英文名字|英文名"),
            ("Chinese Name", names["zh_name"], r"中文姓名|中文名"),
        )
        for en_label, value, zh_pat in mapping:
            field = self._resolve_name_textbox(en_label, zh_pat)
            if field.count() == 0:
                field = root.get_by_label(re.compile(en_label + "|" + zh_pat, re.I))
            if field.count() == 0:
                continue
            expect(field.first).to_be_visible(timeout=10_000)
            field.first.fill(value)

        hkid = (self.last_hkid or "").strip()
        if not hkid:
            return
        for id_pat in (r"^ID Number$", r"證件號碼|证件号码"):
            id_num = self.page.get_by_role("textbox", name=re.compile(id_pat, re.I))
            if id_num.count() > 0:
                cur = (id_num.first.input_value() or "").strip()
                if not cur or hkid not in cur:
                    id_num.first.fill(hkid)
                break

    def _gender_title_matches(self, text: str, want: str) -> bool:
        t = re.sub(r"\s+", " ", (text or "").strip())
        w = re.sub(r"\s+", " ", (want or "").strip()).rstrip(".")
        if not t:
            return False
        return bool(re.match(rf"^{re.escape(w)}\.?\s*$", t, re.I))

    def _gender_mr_already_selected(self, root) -> bool:
        want = os.getenv("SALES_PORTAL_KYC_GENDER", "Mr.").strip() or "Mr."
        try:
            for rb in root.locator("p-radiobutton, p-togglebutton, p-selectbutton .p-button").all():
                txt = rb.inner_text(timeout=1_000)
                if not self._gender_title_matches(txt, want):
                    continue
                cls = rb.get_attribute("class") or ""
                if "p-highlight" in cls or "p-button-outlined" not in cls:
                    input_rb = rb.locator("input[type=radio]")
                    if input_rb.count() > 0 and input_rb.first.is_checked():
                        return True
                box = rb.locator(".p-radiobutton-box")
                if box.count() > 0 and "p-highlight" in (box.first.get_attribute("class") or ""):
                    return True
        except Exception:
            pass
        return False

    def select_gender_mr(self) -> None:
        """PPD：姓名填完后 Gender 选 Mr.（p-selectbutton / p-radiobutton）。"""
        want = os.getenv("SALES_PORTAL_KYC_GENDER", "Mr.").strip() or "Mr."
        self._expand_personal_information()
        root = self._personal_section_root()
        try:
            root.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest'})")
        except Exception:
            pass
        self.page.wait_for_timeout(200)
        if self._gender_mr_already_selected(root):
            return

        clicked = self.page.evaluate(
            """(want) => {
              const norm = (s) => (s || '').replace(/\\s+/g, ' ').trim();
              const match = (t) => {
                const x = norm(t);
                const w = norm(want).replace(/\\.$/, '');
                if (!x || !w) return false;
                return new RegExp('^' + w.replace(/[.*+?^${}()|[\\]\\\\]/g, '\\\\$&') + '\\.?$', 'i').test(x);
              };
              const roots = [];
              for (const el of document.querySelectorAll(
                '[role="region"], section, fieldset, .form-group, .form-field, .flex-body'
              )) {
                const label = (el.textContent || '').slice(0, 120);
                if (/gender|性別|性别/i.test(label)) roots.push(el);
              }
              const searchIn = roots.length ? roots : [
                document.querySelector('[role="region"]') || document.body
              ];
              for (const root of searchIn) {
                for (const el of root.querySelectorAll(
                  'p-selectbutton button, .p-selectbutton .p-button, p-togglebutton, ' +
                  'p-radiobutton, [role="radio"], label'
                )) {
                  const t = norm(el.textContent) || norm(el.getAttribute('aria-label'));
                  if (!match(t)) continue;
                  const clickEl = el.querySelector('.p-radiobutton-box') ||
                    el.querySelector('.p-button') || el;
                  clickEl.click();
                  return t;
                }
              }
              return null;
            }""",
            want,
        )
        if clicked:
            self.page.wait_for_timeout(300)
            return

        mr_re = re.compile(r"^Mr\.?$", re.I)
        for sel in (
            "p-selectbutton button",
            ".p-selectbutton button",
            "p-radiobutton",
        ):
            loc = root.locator(sel)
            for i in range(loc.count()):
                item = loc.nth(i)
                try:
                    txt = (item.inner_text(timeout=1_000) or "").strip()
                except Exception:
                    continue
                if not self._gender_title_matches(txt, want) and not mr_re.match(txt):
                    continue
                box = item.locator(".p-radiobutton-box, .p-button")
                target = box.first if box.count() > 0 else item
                target.click(force=True, timeout=5_000)
                self.page.wait_for_timeout(300)
                return

        gender_row = root.locator("div, tr, .form-field").filter(
            has_text=re.compile(r"Gender|性別|性别", re.I)
        )
        if gender_row.count() > 0:
            hit = gender_row.first.get_by_text(mr_re)
            if hit.count() > 0:
                hit.first.click(force=True, timeout=5_000)
                self.page.wait_for_timeout(300)
                return

        snippet = (self.page.locator("body").inner_text() or "")[:280].replace("\n", " ")
        raise AssertionError(
            f"未找到 Gender 区「{want}」可点击项（非 strict role）。"
            f" 可设 env SALES_PORTAL_KYC_GENDER。摘要: {snippet!r}"
        )

    def _mobile_verify_hint(self):
        return self.page.get_by_text(_MOBILE_VERIFY_HINT)

    def _trigger_hkid_upload(self) -> None:
        """点击上传并选文件；SIT 选文件后马上弹出 Confirm 倒数框。"""
        image_path = get_hkid_image()
        expect(self.hkid_upload).to_be_attached(timeout=15_000)
        region = self._personal_region()
        upload_btn = region.get_by_role(
            "button", name=re.compile(r"Upload|Choose|Browse|上传|選擇|Browse Files", re.I)
        )
        if upload_btn.count() > 0 and upload_btn.first.is_visible():
            with self.page.expect_file_chooser(timeout=10_000) as fc_info:
                upload_btn.first.click()
            fc_info.value.set_files(image_path)
        else:
            self.hkid_upload.set_input_files(image_path)

    def upload_id_image(self) -> None:
        """选文件 → 立即 Confirm 倒数并点确认 → 再等上传成功。"""
        if use_ppd_manual_kyc():
            root = self._personal_section_root()
            if not self._others_document_type_selected(root):
                self.select_id_document_type_others()
        self._trigger_hkid_upload()
        dismiss_countdown_confirm_dialog(self.page)
        dismiss_privacy_policy_dialog(self.page)
        self.page.wait_for_load_state("networkidle")
        self._assert_image_uploaded()
        if use_ppd_manual_kyc():
            self.page.wait_for_timeout(7_000)

    def fill_hkid_and_upload(self, value: str | None = None) -> None:
        """填 Test ID → 上传 → Confirm；PPD：Others → 立刻传图（Confirm 后等 7s）→ 姓名 / Mr.（不等 OCR）。"""
        from pages.checkout_helpers import _kyc_step_visible

        if use_ppd_manual_kyc() and not _kyc_step_visible(self.page):
            snippet = (self.page.locator("body").inner_text() or "")[:320].replace("\n", " ")
            raise AssertionError(
                "未进入 KYC 步却在填证件（可能在 Select Activation Date / 选号页停住）。"
                f" url={self.page.url!r} 摘要: {snippet!r}"
            )
        self._expand_personal_information()
        if use_ppd_manual_kyc():
            self.select_id_document_type_others()
            self._reveal_upload_control()
            self.upload_id_image()
            self.fill_test_id(value)
            self.fill_manual_personal_names()
            self.select_gender_mr()
            return
        self.fill_test_id(value)
        self._reveal_upload_control()
        self.upload_id_image()
        self._wait_upload_ocr_backfill()

    def _credit_check_actionable(self) -> bool:
        """Credit Check 仍可点击时，SIT 通常尚未完成征信核查。"""
        btn = self.credit_check_button
        if btn.count() == 0:
            return False
        try:
            if not btn.is_visible():
                return False
            return not btn.is_disabled()
        except Exception:
            return False

    def _wait_credit_check_settled(
        self, id_prefix: str, check_digit: str, *, timeout_sec: int = 45
    ) -> bool:
        """点击 Credit Check 后轮询：OCR/手工字段就绪且按钮不可点（征信完成）。"""
        self._expand_personal_information()
        for _ in range(timeout_sec):
            self._assert_no_id_errors()
            if self._ocr_ready(id_prefix, check_digit) and not self._credit_check_actionable():
                return True
            self.page.wait_for_load_state("networkidle")
            self.page.wait_for_timeout(1_000)
        return self._ocr_ready(id_prefix, check_digit) and not self._credit_check_actionable()

    def click_credit_check(self) -> None:
        dismiss_countdown_confirm_dialog(self.page)
        dismiss_privacy_policy_dialog(self.page)
        self._expand_personal_information()
        expect(self.credit_check_button).to_be_visible(timeout=15_000)
        self.credit_check_button.scroll_into_view_if_needed()
        self.credit_check_button.click(force=True)
        self.page.wait_for_load_state("networkidle")
        dismiss_countdown_confirm_dialog(self.page)
        self.page.wait_for_timeout(800)

    def _parse_hkid(self, hkid: str) -> tuple[str, str]:
        match = re.match(r"^(.+?)\((.+)\)$", hkid.strip())
        if match:
            return match.group(1), match.group(2)
        return hkid, ""

    def _assert_no_id_errors(self) -> None:
        for dialog in self.page.locator(".p-dialog:visible").all():
            text = dialog.inner_text()
            if _ID_ERROR_PATTERN.search(text):
                raise AssertionError(f"身份证/Credit Check 报错弹窗：{text[:200]}")
        alert = self.page.get_by_role("alert")
        if alert.count() > 0 and alert.first.is_visible():
            text = alert.first.inner_text()
            if _ID_ERROR_PATTERN.search(text):
                raise AssertionError(f"身份证/Credit Check 报错提示：{text[:200]}")

    def _ocr_snapshot(self) -> str:
        parts: list[str] = []
        for label in ("ID Number", "English Last Name", "English Name", "Chinese Name"):
            box = self.page.get_by_role("textbox", name=label).first
            try:
                parts.append(f"{label}={box.input_value()!r}")
            except Exception:
                parts.append(f"{label}=?")
        return "; ".join(parts)

    def _name_fields_populated(self) -> bool:
        """OCR 或 PPD 手工回填的中英文姓名。"""
        try:
            for en_label, zh_pat in (
                ("English Last Name", r"英文姓氏|英文姓"),
                ("English Name", r"英文名字|英文名"),
                ("Chinese Name", r"中文姓名|中文名"),
            ):
                box = self._resolve_name_textbox(en_label, zh_pat)
                if box.count() == 0:
                    return False
                if not (box.input_value() or "").strip():
                    return False
            return True
        except Exception:
            return False

    def _wait_upload_ocr_backfill(self, timeout_sec: int = 60) -> None:
        """Confirm 已点后，等 OCR 回填姓名（Credit Check 之前必做）。"""
        self._assert_no_id_errors()
        for _ in range(timeout_sec):
            if self._name_fields_populated():
                return
            self.page.wait_for_timeout(1_000)
            self._assert_no_id_errors()
        raise KycOcrHkidRetry(
            f"Confirm 后 OCR 姓名未在 {timeout_sec}s 内回填（须先于 Credit Check）。"
            f" 当前：{self._ocr_snapshot()}"
        )

    def _manual_kyc_id_ready(self, id_prefix: str) -> bool:
        for getter in (self._resolve_test_id_input,):
            try:
                box = getter()
                if id_prefix in (box.input_value() or ""):
                    return True
            except Exception:
                continue
        id_number = self.page.get_by_role("textbox", name=re.compile(r"^ID Number$", re.I))
        try:
            if id_number.count() > 0 and id_prefix in (id_number.first.input_value() or ""):
                return True
        except Exception:
            pass
        return False

    def _ocr_ready(self, id_prefix: str, check_digit: str) -> bool:
        if use_ppd_manual_kyc():
            return self._name_fields_populated() and self._manual_kyc_id_ready(id_prefix)
        if not self._name_fields_populated():
            return False
        id_number = self.page.get_by_role("textbox", name="ID Number").first
        try:
            if id_prefix not in (id_number.input_value() or ""):
                return False
            if check_digit:
                personal = self._personal_region()
                for box in personal.get_by_role("textbox").all():
                    try:
                        val = box.input_value()
                    except Exception:
                        continue
                    if val == check_digit:
                        return True
                return False
            return True
        except Exception:
            return False

    def ensure_id_verified(self) -> None:
        """OCR 姓名已回填后点 Credit Check（须先 fill_hkid_and_upload）。"""
        hkid = self.last_hkid or get_test_hkid()
        id_prefix, check_digit = self._parse_hkid(hkid)

        self._assert_image_uploaded()
        if use_ppd_manual_kyc():
            if not self._name_fields_populated():
                self.fill_manual_personal_names()
        elif not self._name_fields_populated():
            self._wait_upload_ocr_backfill()

        self._run_credit_check_until_ready(id_prefix, check_digit)

    def _run_credit_check_until_ready(
        self, id_prefix: str, check_digit: str, *, max_clicks: int = 3
    ) -> None:
        for attempt in range(max_clicks):
            if self._ocr_ready(id_prefix, check_digit) and not self._credit_check_actionable():
                return
            if attempt > 0 or self._credit_check_actionable():
                self.click_credit_check()
            if self._wait_credit_check_settled(id_prefix, check_digit):
                self._assert_no_id_errors()
                return
        self._assert_no_id_errors()
        if not self._ocr_ready(id_prefix, check_digit):
            raise KycOcrHkidRetry(
                "Credit Check 后 KYC 字段未满足。"
                f" 期望 ID 含 {id_prefix!r}"
                f"{f'、校验位 {check_digit!r}' if check_digit else ''}、中英文姓名非空。"
                f" Credit Check 仍可点={self._credit_check_actionable()}。"
                f" 当前：{self._ocr_snapshot()}"
            )
        if self._credit_check_actionable():
            raise AssertionError(
                "Credit Check 点击后按钮仍可点（征信未完成），无法进入后续步骤。"
                f" ID≈{id_prefix!r}。当前：{self._ocr_snapshot()}"
            )

    def ensure_credit_check_done(self) -> None:
        """进入 SIM 前补查：Credit Check 仍 enabled 则重试（Fortress 长表单常见）。"""
        if not self._credit_check_actionable():
            return
        hkid = self.last_hkid or get_test_hkid()
        id_prefix, check_digit = self._parse_hkid(hkid)
        if not self._name_fields_populated():
            self._expand_personal_information()
            if use_ppd_manual_kyc():
                self.fill_manual_personal_names()
            if not self._name_fields_populated():
                raise KycOcrHkidRetry(
                    "进入 SIM 前姓名未就绪（OCR/手工），无法重试 Credit Check。"
                    f" 当前：{self._ocr_snapshot()}"
                )
        self._run_credit_check_until_ready(id_prefix, check_digit)

    def _expand_contact_information(self) -> None:
        contact_hdr = self.page.get_by_role("button", name=re.compile(r"Contact Information", re.I))
        if contact_hdr.count() > 0 and contact_hdr.first.get_attribute("aria-expanded") == "false":
            contact_hdr.first.click()
            self.page.wait_for_timeout(300)

    def _contact_region(self):
        return self.page.get_by_role("region", name=re.compile(r"Contact Information", re.I))

    def _contact_verify_button(self):
        region = self._contact_region()
        if region.count() > 0:
            btn = region.first.get_by_role("button", name=re.compile(r"^Verify$", re.I))
            if btn.count() > 0:
                return btn.first
        return self.page.get_by_role("button", name=re.compile(r"^Verify$", re.I)).first

    def _contact_mobile_input(self):
        region = self._contact_region()
        if region.count() > 0:
            by_id = region.first.locator("#mobile")
            if by_id.count() > 0:
                return by_id.first
            scoped = region.first.get_by_role(
                "textbox", name=re.compile(r"Contact Mobile", re.I)
            )
            if scoped.count() > 0:
                return scoped.first
        by_id = self.page.locator("#mobile")
        if by_id.count() > 0:
            return by_id.first
        return self.contact_mobile

    def _contact_mobile_looks_valid(self, mobile_input) -> bool:
        try:
            return bool(
                mobile_input.evaluate(
                    """el => {
                      const v = (el.value || '').replace(/\\D/g, '');
                      return v.length === 8
                        && el.classList.contains('ng-valid')
                        && !el.classList.contains('ng-invalid');
                    }"""
                )
            )
        except Exception:
            return False

    def _blur_contact_mobile_and_wait(self, mobile_input) -> None:
        try:
            with self.page.expect_response(
                lambda r: r.status == 200
                and r.request.method in ("GET", "POST")
                and re.search(r"mobile|contact|otp|verify|sms|mnms", r.url, re.I),
                timeout=12_000,
            ):
                mobile_input.evaluate(
                    "el => { el.dispatchEvent(new Event('input', { bubbles: true })); el.blur(); }"
                )
        except Exception:
            mobile_input.press("Tab")
            self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(400)

    def _contact_email_field_group(self):
        """Contact Information 内 Email Yes/No 所在字段容器（勿与区里其它 No 单选混淆）。"""
        region = self._contact_region()
        if region.count() == 0:
            return self.page.locator("body")
        scoped = region.first
        by_group = scoped.get_by_role("group", name=_EMAIL_FIELD_RE)
        if by_group.count() > 0:
            return by_group.first
        by_radiogroup = scoped.get_by_role("radiogroup").filter(has_text=_EMAIL_FIELD_RE)
        if by_radiogroup.count() > 0:
            return by_radiogroup.first
        label = scoped.get_by_text(_EMAIL_FIELD_RE).first
        if label.count() > 0:
            field = label.locator(
                "xpath=ancestor::*[contains(@class,'form-field') or contains(@class,'form-group')][1]"
            )
            if field.count() > 0:
                return field.first
        return scoped.locator(".form-field, .form-group, tr, .field").filter(
            has_text=_EMAIL_FIELD_RE
        ).first

    def _click_email_no(self, email_group) -> None:
        no_radio = email_group.get_by_role("radio", name=re.compile(r"^No$", re.I))
        if no_radio.count() > 0 and no_radio.first.is_checked():
            return
        box = email_group.locator("p-radiobutton").filter(
            has_text=re.compile(r"^No$", re.I)
        ).locator(".p-radiobutton-box")
        if box.count() > 0:
            box.first.scroll_into_view_if_needed()
            box.first.click(force=True)
        else:
            hit = email_group.get_by_text(re.compile(r"^No$", re.I))
            if hit.count() > 0:
                hit.first.click(force=True)
            elif no_radio.count() > 0:
                no_radio.first.click(force=True)
            else:
                raise AssertionError(
                    "Contact Information 未找到 Email 旁的 No 单选。"
                    f" 区摘要: {(self.page.locator('body').inner_text() or '')[:200]!r}"
                )
        if no_radio.count() > 0:
            expect(no_radio.first).to_be_checked(timeout=8_000)
        yes_radio = email_group.get_by_role("radio", name=re.compile(r"^Yes$", re.I))
        if yes_radio.count() > 0:
            expect(yes_radio.first).not_to_be_checked(timeout=5_000)

    def select_identity_method(self, index: int = 3) -> None:
        """Contact Information：Email 选 No（index 仅为旧录制全局 nth-child 兜底）。"""
        self._expand_contact_information()
        email_group = self._contact_email_field_group()
        expect(email_group).to_be_attached(timeout=15_000)
        self._click_email_no(email_group)

    def fill_contact_mobile(self, value: str | None = None) -> None:
        self._expand_contact_information()
        mobile_input = self._contact_mobile_input()
        expect(mobile_input).to_be_visible(timeout=15_000)
        mobile = get_contact_mobile(value)
        mobile_input.click()
        mobile_input.fill(mobile)
        self._blur_contact_mobile_and_wait(mobile_input)

    def dismiss_open_dialogs(self) -> None:
        mask = self.page.locator(".p-dialog-mask")
        if mask.count() == 0 or not mask.first.is_visible():
            return
        complete_otp_if_present(self.page)
        if mask.count() > 0 and mask.first.is_visible():
            dialog = self.page.locator(".p-dialog")
            for name in ("Close", "OK", "Ok"):
                btn = dialog.get_by_role("button", name=name)
                if btn.count() > 0:
                    btn.first.click(force=True)
                    break
            expect(mask.first).to_be_hidden(timeout=30_000)

    def _assert_verify_clickable(self, verify) -> None:
        try:
            expect(verify).to_be_visible(timeout=15_000)
            expect(verify).to_be_enabled(timeout=30_000)
        except AssertionError as exc:
            mobile_val = ""
            try:
                mobile_val = self._contact_mobile_input().input_value()
            except Exception:
                pass
            expected = get_mobile()
            snippet = (self.page.locator("body").inner_text() or "")[:280].replace("\n", " ")
            raise AssertionError(
                "Contact Mobile Verify 不可用（disabled 或不可见）。"
                f" 当前 Contact Mobile={mobile_val!r}；期望工厂值={expected!r}（env SALES_PORTAL_TEST_MOBILE 或默认 53334833）。"
                f" 摘要: {snippet!r}"
            ) from exc

    def _click_contact_verify(self, verify) -> None:
        expect(verify).to_be_visible(timeout=15_000)
        mobile_input = self._contact_mobile_input()
        try:
            expect(verify).to_be_enabled(timeout=8_000)
            verify.click()
            return
        except AssertionError:
            if not self._contact_mobile_looks_valid(mobile_input):
                self._assert_verify_clickable(verify)
            verify.evaluate(
                """btn => {
                  btn.removeAttribute('disabled');
                  btn.classList.remove('p-disabled');
                }"""
            )
            verify.click(force=True)
            self.page.wait_for_timeout(400)

    def click_verify(self) -> None:
        verify = self._contact_verify_button()
        self._click_contact_verify(verify)
        self.page.wait_for_load_state("networkidle")
        complete_otp_if_present(self.page)
        self.dismiss_open_dialogs()
        hint = self._mobile_verify_hint()
        if hint.count() > 0 and hint.first.is_visible():
            complete_otp_if_present(self.page)
            verify = self._contact_verify_button()
            self._click_contact_verify(verify)
            self.page.wait_for_load_state("networkidle")
            complete_otp_if_present(self.page)

    def ensure_mobile_verified(self) -> None:
        """Verify 后必须离开手机验证提示（中英），否则后续无法进入 SIM/Yes。"""
        self.click_verify()
        hint = self._mobile_verify_hint()
        for _ in range(6):
            complete_otp_if_present(self.page)
            self.dismiss_open_dialogs()
            if hint.count() == 0 or not hint.first.is_visible():
                return
            self.page.wait_for_timeout(800)
            verify = self._contact_verify_button()
            if verify.count() > 0 and verify.is_visible():
                self._click_contact_verify(verify)
        expect(hint.first).to_be_hidden(timeout=30_000)
