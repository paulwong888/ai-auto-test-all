# ADR-010: E2E tests — git reference as source of truth

**Status:** Accepted (amended 2026-12-14)  
**Date:** 2026-12-14  
**Maps:** Agent-readiness AD-1  
**See also:** [adr-ppd-single-source.md](../decisions/adr-ppd-single-source.md)

## Context

Dashboard Run executes pytest from the Docker worker volume (`/data/projects/.../tests`), not from `reference-projects/` directly.

## Decision

- **Canonical source for versioned Sales Portal test code:** `reference-projects/sales-portal-ppd/tests/` only.
- **Deploy to Run:** after edits, run `scripts/sync-sales-portal-ppd-to-worker.sh` before Dashboard Run or declaring success.
- **`reference-projects/sales-portal/`** is frozen (no sync, no Run); not a deploy source.
- Sync script **preserves** worker `tests/.state/` (`sim_used.json`, `hkid_used.json`).

## Consequences

- Unsynced PPD reference edits are **not deployed**.
- Enforcement: `check-sales-portal-frozen.sh`, docs, cursor rules (S3).