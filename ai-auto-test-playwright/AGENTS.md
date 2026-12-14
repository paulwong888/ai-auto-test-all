<!-- bmad:context -->
<!-- Verified 2026-12-14 against eaf672d. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## ai-auto-test-playwright (sales-portal E2E)

Same Sales Portal POM codebase in two reference trees: **dev** (`sales-portal`, ocpuat) and **pre-production** (`sales-portal-ppd`, ocpppd). **PPD leads**; merge to dev periodically (ADR-011). Delivery: **handwritten POM + sync + Dashboard Run** (ADR-012). ADRs: `docs/adr/` (010–013). Platform server/dashboard/worker: `AGENT.md` — **do not load `PRD*.md` for sales-portal test edits.**

## Agent reading set (sales-portal)

When changing Sales Portal E2E, load **only**:

- This file (`AGENTS.md`)
- Environment README: `reference-projects/sales-portal/README.md` and/or `reference-projects/sales-portal-ppd/README.md`
- The **spec and POM files you touch** under that tree’s `tests/`
- Optional: `tests/MODULES.md` for module ↔ spec map (not the full env list)

**Forbidden by default:** `PRD*.md`, broad repo search into `docker/data/projects/`, and Pi scaffold rules unless explicitly doing platform/Pi work.

## Where things are

- Edit tests: `reference-projects/sales-portal/tests/`, `reference-projects/sales-portal-ppd/tests/`
- Worker execution (container `ai-auto-test-playwright-worker`): `/data/projects/sales-portal/tests`, `/data/projects/sales-portal-ppd/tests`
- Dashboard: one project per environment (`workspacePath` `/data/projects/sales-portal` or `sales-portal-ppd` + matching Target URL); ids are API `randomUUID()` — see `reference-projects/sales-portal-ppd/README.md`, not repo seeds
- SIM pool (git): `reference-projects/sales-portal-ppd/tests/data/sim_pool.json`; used ICCIDs on worker: `tests/.state/sim_used.json`

## Running and verifying

- After edits under `reference-projects/sales-portal/tests/**`, run `./scripts/sync-sales-portal-to-worker.sh` from this package before claiming a fix or requesting a Dashboard Run.
- After edits under `reference-projects/sales-portal-ppd/tests/**`, run `./scripts/sync-sales-portal-ppd-to-worker.sh` the same way.
- After merge windows (PPD → dev), run `./scripts/check-sales-portal-parity.sh` (ADR-011 allowlist).
- Override worker container with `SALES_PORTAL_WORKER_CONTAINER` (default `ai-auto-test-playwright-worker`).
- Do not use `./scripts/sync-reference-sales-portal.sh` as deploy — it copies worker → reference (backup only).
- PPD portal base URL (conftest default): `https://sales-portal-ogp-crm.apps.ocpppd.three.com.hk/`
- Dashboard port: `docker/.env` → `DASHBOARD_PORT` (this host **8042**; `docker/.env.example` defaults to 8040).

## Conventions that differ from defaults

- Edit **reference-projects** then sync; worker-volume-only edits are exception — use `sync-reference-sales-portal.sh` to back up to Git before treating as canonical.
- Treat logic changes as **dev + PPD pair** unless the task is explicitly single-environment; PPD payment/topup hosts may still differ from dev (`sales-portal-ppd/README.md`).
- Fortress shop IDs and SIM pool entries come from **other developers**; configure when instructed, do not fabricate values.
- Sync **preserves** worker `tests/.state/` (`sim_used.json`, `hkid_used.json`); do not wipe those files to “fix” a sync.
- PPD POS fixtures: Cashier/Online → `CRM-AUTOTEST-PREPAID001` (`logged_in_page` / simonly); Direct Sale → `CRM-AUTOTEST-SDIR` (`logged_in_page_sdir`); Fortress → `CRM-AUTOTEST-FORTRESS` (`logged_in_page_fortress`) plus `SALES_PORTAL_FORTRESS_SHOP_ID`.
- SELECT_SIM (`app-new-select-sim`): Physical SIM needs `iccid`; Direct Sale / Fortress may bypass IMEI but ICCID still applies; wait until CDK overlay / progress is idle before filling ICCID.

## Known pitfalls

- Fortress runs require `SALES_PORTAL_FORTRESS_SHOP_ID`; missing env fails in `FortressShopPage.get_fortress_shop_id()`. Validate a shop id with portal `GET /api/salesPortal/findFortressShop/SHOP/{shopId}` (or UI verify) on PPD before claiming it works — id `663` was confirmed not in the Fortress shop list.
- Step8 Fortress can fail after SIM if payment never settles (`complete_fortress_via_status_check`); check shop id and `fortressPayment` creation, not only SIM acceptance.
- Toast `Agent warehouse not contain with SIM warehouse [u9]` means agent/shop warehouse allow-list vs WMS loc — not fixed by editing `sim_pool.json` alone.
- Do not claim ICCID is “in warehouse” from `sim_pool.json` edits or SimInventory presence alone without warehouse alignment evidence.
- POM may skip an ICCID for warehouse mismatch for one run (`skip_sim_for_warehouse_mismatch`) without permanently burning it for other POS — distinct from inventory “already used”.
- Do not hard-code Dashboard project UUIDs (ADR-013); use `workspacePath` + Target URL.
- Worker needs compose `extra_hosts` for `wwwuat.three.com.hk`; other CRM/SSO hosts use normal local network reachability from the worker.

<!-- /bmad:context -->