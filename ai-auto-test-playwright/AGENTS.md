<!-- bmad:context -->
<!-- Verified 2026-12-14 against adr-ppd-single-source. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## ai-auto-test-playwright (sales-portal E2E)

Sales Portal E2E has **one** editable reference tree: **pre-production** `reference-projects/sales-portal-ppd/` (ocpppd). Delivery: **handwritten POM + sync + Dashboard Run** (ADR-012). **`reference-projects/sales-portal/` is frozen** — read-only SIT archive; no edits, no sync, no Run (adr-ppd-single-source). Platform code: `AGENT.md` — **do not load `PRD*.md` for sales-portal test edits.**

## Agent reading set (sales-portal)

When changing Sales Portal E2E, load **only**:

- This file (`AGENTS.md`)
- [`reference-projects/sales-portal-ppd/README.md`](reference-projects/sales-portal-ppd/README.md)
- The **spec and POM files you touch** under `reference-projects/sales-portal-ppd/tests/`
- Optional: `reference-projects/sales-portal-ppd/tests/MODULES.md` for module ↔ spec map

**Forbidden by default:** `PRD*.md`, editing `reference-projects/sales-portal/**`, `docker/data/projects/sales-portal/`, Pi scaffold unless doing platform/Pi work.

**Porting from frozen SIT:** copy into `sales-portal-ppd` and adapt PPD behavior (SSO, English UI, manual KYC, payment/topup) — never paste verbatim.

## Where things are

- **Edit tests:** `reference-projects/sales-portal-ppd/tests/` only
- **Worker execution:** `/data/projects/sales-portal-ppd/tests` (container `ai-auto-test-playwright-worker`)
- **Frozen (do not use for Run):** `reference-projects/sales-portal/`, worker `/data/projects/sales-portal/tests`
- Dashboard: project with `workspacePath` `/data/projects/sales-portal-ppd` + PPD Target URL (ADR-013)
- SIM pool (git): `reference-projects/sales-portal-ppd/tests/data/sim_pool.json`; used ICCIDs on worker: `tests/.state/sim_used.json`

## Running and verifying

- After edits under `reference-projects/sales-portal-ppd/tests/**`, run `./scripts/sync-sales-portal-ppd-to-worker.sh` before claiming a fix or requesting a Dashboard Run.
- Run `./scripts/check-sales-portal-frozen.sh` before commit/PR; do not modify `reference-projects/sales-portal/`.
- Do **not** run `sync-sales-portal-to-worker.sh` or Dashboard Run against `/data/projects/sales-portal`.
- Override worker container: `SALES_PORTAL_WORKER_CONTAINER` (default `ai-auto-test-playwright-worker`).
- PPD portal base URL (conftest default): `https://sales-portal-ogp-crm.apps.ocpppd.three.com.hk/`
- Dashboard port: `docker/.env` → `DASHBOARD_PORT` (this host **8042**; `docker/.env.example` defaults to 8040).

## Conventions that differ from defaults

- Sync **preserves** worker `tests/.state/` (`sim_used.json`, `hkid_used.json`); do not wipe those to “fix” a sync.
- Worker-volume hotfixes on PPD path only; back up to git in `sales-portal-ppd`, never in frozen `sales-portal`.
- Fortress shop IDs and SIM pool entries come from **other developers**; configure when instructed, do not fabricate values.
- PPD POS fixtures: Cashier/Online → `CRM-AUTOTEST-PREPAID001`; Direct Sale → `CRM-AUTOTEST-SDIR`; Fortress → `CRM-AUTOTEST-FORTRESS` + `SALES_PORTAL_FORTRESS_SHOP_ID`.
- SELECT_SIM: wait until CDK overlay / progress is idle before filling ICCID.

## Known pitfalls

- Fortress: validate `SALES_PORTAL_FORTRESS_SHOP_ID` on PPD before claiming it works.
- Do not hard-code Dashboard project UUIDs (ADR-013).
- Worker needs compose `extra_hosts` for `wwwuat.three.com.hk`.

<!-- /bmad:context -->