# ADR: Sales Portal E2E — PPD single source of truth

**Status:** Accepted  
**Date:** 2026-12-14  
**Supersedes:** [ADR-011](../adr/ADR-011-sales-portal-dual-tree-ppd-leads.md) (dual-tree parity / merge-to-dev)  
**Maps:** Agent-readiness AD-2

## Context

Two reference trees (`sales-portal` for ocpuat/SIT, `sales-portal-ppd` for ocpppd/PPD) caused agent drift: editing the wrong tree, syncing the wrong worker path, and parity scripts that could not reflect how the team actually works. The active environment for delivery is **pre-production (PPD)**.

## Decision

1. **Canonical development tree:** `reference-projects/sales-portal-ppd/tests/` only. All POM, spec, data, and config changes happen here.
2. **Frozen archive:** `reference-projects/sales-portal/` is **read-only reference**. Do **not** modify, **do not** run `sync-sales-portal-to-worker.sh`, **do not** Dashboard Run against `/data/projects/sales-portal`. It remains in git as historical SIT/ocpuat material and for copying ideas into PPD.
3. **Reusing dev-tree steps:** When a flow exists only in the frozen `sales-portal` tree, **copy the relevant files or hunks into PPD** and **adapt** for PPD: SSO hosts, English UI helpers, manual KYC, payment/topup URLs, `conftest.py` / factories — **never** paste verbatim and claim done.
4. **Deploy and Run:** Only `scripts/sync-sales-portal-ppd-to-worker.sh` → worker `/data/projects/sales-portal-ppd/tests/`. Dashboard project `workspacePath` must be `/data/projects/sales-portal-ppd` with PPD Target URL.
5. **Guardrail:** `scripts/check-sales-portal-frozen.sh` fails if git shows changes under `reference-projects/sales-portal/` (unless explicitly overridden for archival emergencies — not for feature work).

## Consequences

- ADR-011 parity script and merge-to-dev policy are **retired**; do not run `check-sales-portal-parity.sh`.
- Agents load `AGENTS.md` + `reference-projects/sales-portal-ppd/README.md` for E2E work; frozen tree is optional archaeology only.
- Root / cursor sync rules apply **only** to PPD (remediation **S3**).