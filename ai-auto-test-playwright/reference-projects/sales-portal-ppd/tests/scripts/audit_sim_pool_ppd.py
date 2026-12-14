"""对比 sim_pool 中未在 sim_used 的 ICCID 与 PPD valid-iccid-in-sim-inventory API。"""
import json
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from playwright.sync_api import sync_playwright

from conftest import BASE_URL, _open_logged_in_page

_TESTS = Path(__file__).resolve().parents[1]
_POOL = _TESTS / "data" / "sim_pool.json"
_USED = _TESTS / ".state" / "sim_used.json"
_REPORT = _TESTS / "scripts" / "iccid_ppd_audit.json"


def main() -> None:
    pool = json.loads(_POOL.read_text(encoding="utf-8"))["pairs"]
    used = set()
    if _USED.is_file():
        used = set(json.loads(_USED.read_text(encoding="utf-8")).get("used_iccids", []))
    candidates = [p for p in pool if str(p.get("iccid", "")).strip() not in used]
    print(f"local_unused={len(candidates)} pool={len(pool)} sim_used={len(used)}")

    api_base = BASE_URL.rstrip("/")
    results: list[dict] = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        ctx = browser.new_context(
            ignore_https_errors=True,
            base_url=api_base,
            storage_state=str(_TESTS / "fixtures" / "auth.json"),
        )
        page = _open_logged_in_page(ctx)
        rq = ctx.request
        for pair in candidates:
            iccid = str(pair["iccid"]).strip()
            url = f"{api_base}/api/valid-iccid-in-sim-inventory/{iccid}"
            resp = rq.get(url, timeout=90_000)
            try:
                body = resp.json()
            except Exception:
                body = {"code": -1, "message": (resp.text() or "")[:200]}
            ok = body.get("code") == 0
            results.append(
                {
                    "iccid": iccid,
                    "imei": pair.get("imei"),
                    "ok": ok,
                    "message": str(body.get("message", "")),
                }
            )
        page.close()
        ctx.close()
        browser.close()

    active = [r for r in results if r["ok"]]
    inactive = [r for r in results if not r["ok"]]
    print(f"PPD ACTIVE={len(active)} / {len(results)}")
    reasons = Counter()
    for r in inactive:
        msg = (r["message"] or "").lower()
        if "not found" in msg:
            reasons["not_found"] += 1
        elif "already" in msg:
            reasons["already_consumed"] += 1
        else:
            reasons[r["message"][:40] or "unknown"] += 1
    print("inactive_reasons:", dict(reasons))
    print("== usable ICCIDs ==")
    for r in active:
        print(f"  {r['iccid']}  IMEI={r['imei']}")
    _REPORT.write_text(
        json.dumps({"active": active, "inactive": inactive}, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print(f"report: {_REPORT}")


if __name__ == "__main__":
    main()
