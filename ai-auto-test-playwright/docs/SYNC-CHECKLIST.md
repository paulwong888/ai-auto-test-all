# Sales Portal PPD — sync checklist (S3)

Canonical policy: [`decisions/adr-ppd-single-source.md`](decisions/adr-ppd-single-source.md).  
Agent summary: [`../AGENTS.md`](../AGENTS.md).

Use this when you change anything under `reference-projects/sales-portal-ppd/tests/**`.

## Before you claim “fixed” or ask for a Dashboard Run

- [ ] Edits are only under `reference-projects/sales-portal-ppd/` (not frozen `sales-portal/`).
- [ ] From `ai-auto-test-playwright/`: `./scripts/sync-sales-portal-ppd-to-worker.sh` completed successfully.
- [ ] `./scripts/check-sales-portal-frozen.sh` passes (no git changes under `reference-projects/sales-portal/`).
- [ ] Dashboard Run targets **PPD** project: `workspacePath` `/data/projects/sales-portal-ppd`, PPD Target URL.
- [ ] You did **not** run `sync-sales-portal-to-worker.sh` or Run on `/data/projects/sales-portal`.

## Agents (same chat / same turn)

After the last edit to `sales-portal-ppd/tests/**`, run sync in **this** conversation before:

- saying the fix is ready,
- asking the user to click Run,
- or closing the task.

Worker container default: `ai-auto-test-playwright-worker` (`SALES_PORTAL_WORKER_CONTAINER` to override).

## Humans (PR)

Copy the checkboxes from [`.github/pull_request_template.md`](../../.github/pull_request_template.md) when the PR touches PPD tests.