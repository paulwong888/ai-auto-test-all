# ADR-010: E2E tests — git reference as source of truth

**Status:** Accepted  
**Date:** 2026-12-14  
**Maps:** Agent-readiness AD-1

## Context

Dashboard Run executes pytest from the Docker worker volume (`/data/projects/.../tests`), not from `reference-projects/` directly. Agents often edit only one copy and claim fixes without syncing.

## Decision

- **Canonical source for versioned test code:** `reference-projects/sales-portal/tests/` and `reference-projects/sales-portal-ppd/tests/`.
- **Deploy to Run:** after edits, run `scripts/sync-sales-portal-to-worker.sh` or `scripts/sync-sales-portal-ppd-to-worker.sh` before Dashboard Run or declaring success.
- **Worker-volume-only edits** are an exception (hotfix); back up with `scripts/sync-reference-sales-portal.sh` (worker → reference) before treating Git as authoritative.
- Sync scripts **preserve** worker `tests/.state/` (`sim_used.json`, `hkid_used.json`).

## Consequences

- Agents must treat unsynced reference edits as **not deployed**.
- No code-level block prevents editing the volume; enforcement is process + docs + cursor rules.