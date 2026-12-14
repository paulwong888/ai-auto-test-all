"""Billing Address（5G BB SIT）+ 旧版 DOM fallback。"""
import re

from playwright.sync_api import Locator, Page, expect

from data.address_factory import (
    get_autocomplete_suggestion,
    get_flat,
    get_street_search_query,
    get_street_text,
)

BILLING_SECTION_RE = re.compile(r"Billing Address", re.I)
CONTACT_SECTION_RE = re.compile(r"Contact Information", re.I)
STREET_NAME_SEARCH_RE = re.compile(r"Street name to search", re.I)
CHECK_ZONE_RE = re.compile(r"Check\s*Zone|检查区域|檢查區域", re.I)


class AddressPage:
    def __init__(self, page: Page) -> None:
        self.page = page

    def _billing_region(self) -> Locator:
        return self.page.get_by_role("region", name=BILLING_SECTION_RE).first

    def _has_billing_street_ui(self) -> bool:
        region = self.page.get_by_role("region", name=BILLING_SECTION_RE)
        if region.count() == 0:
            return False
        return region.first.get_by_role("textbox", name="Street/Estate").count() > 0

    def _address_root(self) -> Locator:
        for region_name in (BILLING_SECTION_RE, CONTACT_SECTION_RE):
            region = self.page.get_by_role("region", name=region_name)
            if region.count() > 0:
                return region.first
        return self.page.locator(".flex-body").first

    def _street_name_search_input(self) -> Locator | None:
        """Street name to search / 录制 undefined 联想输入。"""
        for loc in (
            self.page.get_by_placeholder(STREET_NAME_SEARCH_RE),
            self.page.get_by_role("textbox", name=STREET_NAME_SEARCH_RE),
        ):
            if loc.count() > 0:
                try:
                    if loc.first.is_visible():
                        return loc.first
                except Exception:
                    return loc.first

        root = self._address_root()
        for inp in root.locator("p-autocomplete input, .p-autocomplete input").all():
            try:
                if not inp.is_visible():
                    continue
                ph = (inp.get_attribute("placeholder") or "").lower()
                aria = (inp.get_attribute("aria-label") or "").lower()
                if "street" in ph and "search" in ph:
                    return inp
                if "street" in aria and "search" in aria:
                    return inp
            except Exception:
                continue

        undefined = self.page.locator('input[name="undefined"]:visible')
        if undefined.count() > 0:
            return undefined.first
        return None

    def _has_street_name_search_ui(self) -> bool:
        inp = self._street_name_search_input()
        if inp is None:
            return False
        try:
            return inp.is_visible()
        except Exception:
            return True

    def _pick_first_autocomplete_option(self, root: Locator) -> None:
        panel_selectors = (
            ".p-autocomplete-panel:visible",
            "[role='listbox']:visible",
            ".p-autocomplete-items:visible",
        )
        for sel in panel_selectors:
            panel = self.page.locator(sel)
            if panel.count() == 0:
                continue
            for opt_sel in (
                "[role='option']",
                ".p-autocomplete-item",
                "li",
            ):
                opts = panel.first.locator(opt_sel)
                for i in range(min(opts.count(), 12)):
                    item = opts.nth(i)
                    try:
                        if item.is_visible():
                            item.click(timeout=3_000)
                            self.page.wait_for_load_state("networkidle")
                            return
                    except Exception:
                        continue

        opts = self.page.get_by_role("option")
        if opts.count() > 0:
            opts.first.click(timeout=3_000)
            self.page.wait_for_load_state("networkidle")
            return

        self._pick_address_suggestion(root)

    def fill_street_name_to_search(self) -> None:
        """Contact Mobile 后：Street name to search 填 1（可 env）+ 联想第一项。"""
        self._expand_billing_accordion()
        search = self._street_name_search_input()
        if search is None:
            raise AssertionError("未找到 Street name to search 地址联想输入框")
        query = get_street_search_query()
        search.scroll_into_view_if_needed()
        search.click()
        search.fill("")
        search.fill(query)
        self.page.wait_for_timeout(600)
        root = self._address_root()
        self._pick_first_autocomplete_option(root)
        print(f"[address] street search query={query!r} picked first suggestion")

    def _fill_block_floor_room(self, root: Locator | None = None) -> None:
        flat = get_flat()
        scope = root if root is not None and root.count() > 0 else self._address_root()
        building = scope.get_by_role("textbox", name="Building")
        if building.count() > 0 and building.first.is_visible():
            if not (building.first.input_value() or "").strip():
                building.first.fill("BLOCK A")
        for label, key in (("Block", "block"), ("Floor", "floor"), ("Room", "room")):
            box = scope.get_by_role("textbox", name=label)
            if box.count() == 0:
                continue
            expect(box.first).to_be_visible(timeout=10_000)
            box.first.click()
            box.first.fill(flat[key])

    def _expand_billing_accordion(self) -> None:
        btn = self.page.get_by_role("button", name=BILLING_SECTION_RE)
        if btn.count() > 0:
            try:
                if btn.first.get_attribute("aria-expanded") == "false":
                    btn.first.click()
                    self.page.wait_for_timeout(400)
            except Exception:
                btn.first.click(force=True)
                self.page.wait_for_timeout(400)
        region = self.page.get_by_role("region", name=BILLING_SECTION_RE)
        if region.count() > 0:
            region.first.scroll_into_view_if_needed()

    def _pick_address_suggestion(self, root: Locator) -> None:
        """录制：点联想项；SIT 文案可能与 0929 略有差异。"""
        suggestion = get_autocomplete_suggestion()
        candidates = (
            suggestion,
            "1A YEN CHOW STREET",
            "YEN CHOW STREET",
            "12 ON YU ROAD",
        )
        for text in candidates:
            loc = self.page.get_by_text(text, exact=False)
            if loc.count() == 0:
                loc = root.get_by_text(text, exact=False)
            if loc.count() > 0:
                try:
                    loc.first.click(timeout=3_000)
                    self.page.wait_for_load_state("networkidle")
                    return
                except Exception:
                    continue
        opts = self.page.get_by_role("option").filter(
            has_text=re.compile(r"YEN CHOW|ON YU ROAD", re.I)
        )
        if opts.count() > 0:
            opts.first.click()
            self.page.wait_for_load_state("networkidle")

    def fill_billing_address_recorded(self) -> None:
        """Billing Address — SIT 新 UI（region 内 Street/Estate）或录制 nth 路径。"""
        self._expand_billing_accordion()
        root = self._billing_region()
        flat = get_flat()

        if self._has_billing_street_ui():
            search = root.locator("p-autocomplete input, .p-autocomplete input").first
            if search.count() > 0:
                search.click()
                search.fill(get_street_text())
                self.page.wait_for_timeout(600)
                self._pick_address_suggestion(root)

            street = root.get_by_role("textbox", name="Street/Estate")
            if street.count() > 0 and not (street.input_value() or "").strip():
                street.fill("YEN CHOW ST")
            building = root.get_by_role("textbox", name="Building")
            if building.count() > 0:
                building.fill("BLOCK A")

            kowloon = root.get_by_role("combobox", name=re.compile(r"Kowloon", re.I))
            if kowloon.count() > 0 and kowloon.first.is_visible():
                kowloon.first.click()
                self.page.wait_for_timeout(300)
                opt = self.page.get_by_role("option", name=re.compile(r"Kowloon", re.I))
                if opt.count() > 0:
                    opt.first.click()

            for label, key in (("Block", "block"), ("Floor", "floor"), ("Room", "room")):
                box = root.get_by_role("textbox", name=label)
                expect(box.first).to_be_visible(timeout=10_000)
                box.first.click()
                box.first.fill(flat[key])
            return

        self._fill_address_legacy_nth(field_set_index=0)

    def _fill_address_legacy_nth(self, field_set_index: int = 0) -> None:
        """旧版 undefined 联想字段 fallback。"""
        flat = get_flat()
        textboxes = self.page.locator('input[type="text"]')
        for base in (3, 4, 5):
            idx = base + field_set_index * 3
            if idx < textboxes.count():
                textboxes.nth(idx).fill("a")

        undefined = self.page.locator('input[name="undefined"]')
        if undefined.count() > field_set_index:
            undefined.nth(field_set_index).click()
            undefined.nth(field_set_index).fill("1")
        elif undefined.count() > 0:
            undefined.first.click()
            undefined.first.fill("1")

        self._pick_address_suggestion(self.page.locator("body"))

        for label, key in (("Block", "block"), ("Floor", "floor"), ("Room", "room")):
            fields = self.page.get_by_role("textbox", name=label)
            idx = field_set_index if fields.count() > field_set_index else 0
            fields.nth(idx).click()
            fields.nth(idx).fill(flat[key])

    def fill_contact_address_recorded(self) -> None:
        """旧版联系地址区（若存在则填；5G BB 现多为仅 Billing）。"""
        if self._has_billing_street_ui():
            return
        self._fill_address_legacy_nth(field_set_index=0)

    def click_check_zone(self) -> None:
        """PPD：地址（Street/Block 等）填完后点 Check zone。"""
        self._expand_billing_accordion()
        root = self._address_root()
        btn = root.get_by_role("button", name=CHECK_ZONE_RE)
        if btn.count() == 0:
            btn = self.page.get_by_role("button", name=CHECK_ZONE_RE)
        if btn.count() == 0:
            clickable = root.locator("button, [role='button']").filter(
                has_text=CHECK_ZONE_RE
            )
            if clickable.count() == 0:
                clickable = self.page.locator("button, [role='button']").filter(
                    has_text=CHECK_ZONE_RE
                )
            if clickable.count() > 0:
                btn = clickable
        expect(btn.first).to_be_visible(timeout=15_000)
        btn.first.scroll_into_view_if_needed()
        btn.first.click(force=True)
        self.page.wait_for_load_state("networkidle")
        self.page.wait_for_timeout(500)

    def fill_all(self) -> None:
        """Billing / Street search + Block/Floor/Room + Check zone + No Address Proof。"""
        if self._has_street_name_search_ui():
            self.fill_street_name_to_search()
            self._fill_block_floor_room()
            self.click_check_zone()
            self.pick_no_address_proof()
            return
        self.fill_billing_address_recorded()
        self.click_check_zone()
        self.pick_no_address_proof()

    def fill_pre_street_fields(self) -> None:
        if self._has_billing_street_ui():
            search = self._billing_region().locator("p-autocomplete input").first
            if search.count() > 0:
                search.fill(get_street_text())
            return
        textboxes = self.page.locator('input[type="text"]')
        for idx in (3, 4, 5):
            if idx < textboxes.count():
                textboxes.nth(idx).fill("a")

    def pick_autocomplete(self) -> None:
        root = self._billing_region() if self._has_billing_street_ui() else self.page.locator("body")
        self._pick_address_suggestion(root)

    def fill_flat(self) -> None:
        flat = get_flat()
        root = self._billing_region() if self._has_billing_street_ui() else self.page.locator("body")
        for label, key in (("Block", "block"), ("Floor", "floor"), ("Room", "room")):
            box = root.get_by_role("textbox", name=label).first
            box.click()
            box.fill(flat[key])

    def _no_address_proof_hidden(self, root: Locator) -> Locator:
        return root.locator("#NoAddressProof")

    def _no_address_proof_visible_box(self, root: Locator) -> Locator:
        """PrimeNG 真实可点的是 .p-radiobutton-box；hidden input 在视口外。"""
        return self._no_address_proof_hidden(root).locator(
            "xpath=ancestor::*[contains(@class,'p-radiobutton')][1]"
        ).locator(".p-radiobutton-box")

    def _no_address_proof_checked(self, hidden: Locator, root: Locator) -> bool:
        """PPD 环境 hidden input 可能没有 #NoAddressProof id，退回 aria radio。"""
        if hidden.count() > 0:
            return hidden.first.is_checked()
        scope = root if root.count() > 0 else self.page
        radio = scope.get_by_role("radio", name=re.compile(r"^No Address Proof$", re.I))
        return radio.count() > 0 and radio.first.is_checked()

    def pick_no_address_proof(self) -> None:
        """Billing 区内选 No Address Proof（录制 L40 / 0929 plan）。"""
        self._expand_billing_accordion()
        root = self._billing_region()
        no_proof_re = re.compile(r"^No Address Proof$", re.I)
        hidden = self._no_address_proof_hidden(root) if root.count() > 0 else self.page.locator("#NoAddressProof")

        if self._no_address_proof_checked(hidden, root):
            return

        def _try_click_box(box: Locator) -> None:
            box.first.evaluate("el => el.scrollIntoView({block: 'center', inline: 'nearest'})")
            self.page.wait_for_timeout(250)
            box.first.click(force=True)

        if root.count() > 0:
            box = self._no_address_proof_visible_box(root)
            if box.count() > 0:
                _try_click_box(box)
                if self._no_address_proof_checked(hidden, root):
                    return

            label = root.get_by_text(no_proof_re)
            if label.count() > 0:
                _try_click_box(label)
                if self._no_address_proof_checked(hidden, root):
                    return

        recorded = self.page.locator(
            "div:nth-child(9) > .form-group > .form-field > "
            "p-radiobutton:nth-child(3) > .p-radiobutton > .p-radiobutton-box"
        )
        if recorded.count() > 0:
            _try_click_box(recorded)

        if hidden.count() == 0:
            hidden = self.page.locator("#NoAddressProof")
        if hidden.count() == 0:
            # PPD：input 无 #NoAddressProof id，用 aria radio 验证选中状态。
            scope = root if root.count() > 0 else self.page
            radio = scope.get_by_role("radio", name=no_proof_re)
            if radio.count() == 0:
                radio = self.page.get_by_role("radio", name=no_proof_re)
            expect(radio.first).to_be_checked(timeout=5_000)
        else:
            expect(hidden.first).to_be_checked(timeout=5_000)

    def pick_domicile_type(self, index: int = 3) -> None:
        self.pick_no_address_proof()
