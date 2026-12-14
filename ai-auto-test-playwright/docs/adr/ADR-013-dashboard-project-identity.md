# ADR-013: Dashboard project identity

**Status:** Accepted  
**Date:** 2026-12-14  
**Maps:** Agent-readiness AD-4

## Context

Dashboard projects are created via API. Agents and docs sometimes treat a host-specific UUID as a global constant.

## Decision

- Project ids are **`randomUUID()`** at create time (`ProjectService.create`); not seeded in repo migrations.
- Identify **dev vs PPD** projects by:
  - `workspacePath`: `/data/projects/sales-portal` or `/data/projects/sales-portal-ppd`
  - **Target URL** matching the environment portal host
- See `reference-projects/sales-portal-ppd/README.md` for PPD project setup.
- **Do not** hard-code project UUIDs in scripts or committed docs except as labeled **single-host examples**.

## Consequences

- CI/webhook and demos must take `project_id` from configuration, not from git.