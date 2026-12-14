# Agent readiness — ai-auto-test-playwright

**Status:** Accepted (2026-12-14)  
**Assessor:** Winston (`bmad-agent-architect` / `agent-readiness`)  
**Scope:** Platform package + `reference-projects/sales-portal*` (active delivery path)

## Executive scorecard

**Overall:** **Adequate**, trending **Friction** for Sales Portal agent work without the guardrails below.

| Dimension | Score |
|-----------|--------|
| Repository baseline | Adequate |
| Pattern consistency | Friction |
| Attention & doc hygiene | Friction |
| Comment hygiene | Adequate |
| Modularity & context fit | Friction |
| Feedback loops & guardrails | Broken (Sales Portal E2E) / Adequate (server vitest) |

**Top attention leaks:** (1) `AGENT.md` + `PRD*.md` vs handwritten POM reality, (2) `MODULES.md` env encyclopedia, (3) dual reference trees without parity check.

**Settled decisions:** ADR-010–013; dual-tree policy in ADR-011; default reading set in `ai-auto-test-playwright/AGENTS.md`.

## Repository baseline

- **Stack:** TS (server, dashboard, temporal-worker), Python (worker + E2E), Docker Compose.
- **6-month churn hotspots:** `run-service.ts`, `run.ts`, `conftest.py`, `RunPage.tsx`, sales-portal `pages/*`.
- **Large hot files:** PPD `sim_service_page.py` ~1224 lines / ~50KB; `kyc_page.py` ~42KB; `run-service.ts` ~22KB.
- **Instruction footprint:** root `AGENTS.md` ~285 words; package `AGENTS.md` ~517; `AGENT.md` ~802; `MODULES.md` ~610; `PRD*.md` ×8 ~17k words.
- **Worker volume:** `docker/data/projects` ~1.5GB (gitignored); Git truth for tests is `reference-projects/`.

## Pattern consistency (ADR summary)

| ID | Title | Doc |
|----|--------|-----|
| ADR-010 | E2E git reference + sync | `docs/adr/ADR-010-e2e-reference-source-of-truth.md` |
| ADR-011 | Dual tree: PPD leads dev + parity allowlist | `docs/adr/ADR-011-sales-portal-dual-tree-ppd-leads.md` |
| ADR-012 | Handwritten POM delivery | `docs/adr/ADR-012-handwritten-pom-delivery-path.md` |
| ADR-013 | Dashboard project identity | `docs/adr/ADR-013-dashboard-project-identity.md` |

## Attention and doc hygiene (actions)

| File | Action |
|------|--------|
| `AGENTS.md` | Keep; add reading set + ADR pointers (done) |
| `AGENT.md` | Trim — current path first; PRD index collapsed (S1) |
| `PRD*.md` | Do not load for sales-portal edits |
| `MODULES.md` | Trim env blob; point to AGENTS + Dashboard (S1) |
| `.cursor/rules/sales-portal-test-sync.mdc` | Keep |

## Modularity (deferred)

- Split giant POMs after **S4** (`sim_service_page`, etc.); evaluate single-directory + env epic after S4.

## Feedback loops

- Server: `npm test -w server` (3 vitest files).
- Sales Portal: external env + sync; **S2** adds `scripts/check-sales-portal-parity.sh`.
- Future: CI `npm test -w server`; optional pre-PR parity.

## Remediation backlog

| Slice | Status |
|-------|--------|
| S1 Doc scissors (`AGENT.md`, `MODULES.md`) | Done in commit `S1` |
| S2 Parity script + allowlist in ADR-011 | Done in commit `S2` |
| S3 Sync checklist in PR/cursor | Deferred |
| S4 Split `sim_service_page` | Deferred (post-S4 epic gate) |
| S5 More server vitest + CI | Deferred |

## Maintainer decisions (2026-12-14)

1. **Dual tree:** Short term **PPD leads, periodic merge to dev** + parity script; allowed diffs in ADR-011. Single tree + env is a **later epic** after S4.
2. **Reading set:** Sales-portal work loads only `AGENTS.md`, environment `README.md`, and touched spec/POM — **no default `PRD*.md`**.