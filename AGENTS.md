<!-- bmad:context -->
<!-- Verified 2026-12-14 against eaf672d. Managed by bmad-project-context; edits inside this block are replaced on refresh. Keep anything you want preserved outside the markers. -->

## ai-auto-test-all

One git monorepo holding **independent** auto-test platforms that solve similar product needs with **different tech stacks**. Do not treat them as layers of one app; pick the package that matches the task. BMad planning output: `_bmad-output/`.

## Where things are

- `ai-auto-test-playwright/` — Web pytest-playwright E2E platform (server/Dashboard/worker). Read `ai-auto-test-playwright/AGENT.md` before platform code changes. Sales-portal E2E edit/sync, Fortress/SIM pitfalls: `ai-auto-test-playwright/AGENTS.md`. Git test trees: `reference-projects/sales-portal/` and `reference-projects/sales-portal-ppd/`. Worker execution volume: `ai-auto-test-playwright-worker` → `/data/projects/sales-portal/tests` and `/data/projects/sales-portal-ppd/tests`.
- `ai-auto-test-platform/` — Pi Agent + Gherkin exploratory Web automation. Docker under `ai-auto-test-platform/docker/` (Dashboard example port 8036).
- `ai-auto-test-monday/` — Temporal director / component-aware generation. Docker under `ai-auto-test-monday/docker/` (API 3010, Dashboard default 8040).
- `api-test-platform-python/` — Enterprise API auto-test (DeepAgents + CodeGraph + LangGraph). See its `README.md`.

## Running and verifying

- After editing `reference-projects/sales-portal/tests/**`, run `ai-auto-test-playwright/scripts/sync-sales-portal-to-worker.sh` in the same turn before claiming a fix or asking for a Dashboard Run.
- After editing `reference-projects/sales-portal-ppd/tests/**`, run `ai-auto-test-playwright/scripts/sync-sales-portal-ppd-to-worker.sh` the same way.
- Do not use `sync-reference-sales-portal.sh` as deploy: that copies worker → reference (backup only).
- Host Dashboard port for the playwright stack: read `ai-auto-test-playwright/docker/.env` `DASHBOARD_PORT` (this machine uses 8042; `.env.example` defaults to 8040).

## Conventions that differ from defaults

- In `ai-auto-test-playwright/reference-projects/sales-portal*/tests/`: treat the Docker worker volume as the execution tree; editing only the git reference without sync leaves Runs on stale code.
- Keep package-local Docker/env/ports; do not assume one Dashboard URL serves all four platforms.

## Known pitfalls

- Sync scripts preserve worker `tests/.state/` (e.g. `sim_used.json`, `hkid_used.json`); do not wipe those files to “fix” a sync.

<!-- /bmad:context -->
