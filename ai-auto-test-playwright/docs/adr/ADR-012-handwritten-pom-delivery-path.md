# ADR-012: Handwritten POM + Dashboard Run (active delivery path)

**Status:** Accepted  
**Date:** 2026-12-14  
**Maps:** Agent-readiness AD-3

## Context

The platform PRD and `AGENT.md` describe Pi codegen → plan → code → fix. That pipeline is **not production-ready** for Sales Portal. The team needs results via manual POM maintenance and Dashboard Run.

## Decision

- **Active path for Sales Portal E2E:** handwritten POM/spec under `reference-projects/sales-portal*` → sync scripts → Dashboard Run / worker pytest.
- **Deferred:** Pi skills (`docker/skills/playwright-*`), plan/code/fix UI flows as **default** work — no agent task should assume codegen is available unless explicitly scoped.
- **Platform code changes** still use `AGENT.md` and PRD when touching server/dashboard/worker APIs.

## Consequences

- Agent reading set for sales-portal edits excludes `PRD*.md` by default (see `AGENTS.md`).
- Investment in Pi integration is a **future** track, not parallel to smoke stabilization.