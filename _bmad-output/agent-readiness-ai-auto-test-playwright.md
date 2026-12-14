# Agent readiness — ai-auto-test-playwright

**Status:** Accepted (updated 2026-12-14)  
**Assessor:** Winston (`bmad-agent-architect` / `agent-readiness`)  
**Scope:** Platform package + Sales Portal E2E (`reference-projects/sales-portal-ppd`)

## Executive scorecard

**Overall:** **Adequate**, trending **Friction** for Sales Portal agent work without the guardrails below.

| Dimension | Score |
|-----------|--------|
| Repository baseline | Adequate |
| Pattern consistency | Adequate (after AD-2 revision) |
| Attention & doc hygiene | Friction |
| Comment hygiene | Adequate |
| Modularity & context fit | Friction |
| Feedback loops & guardrails | Broken (Sales Portal E2E) / Adequate (server vitest) |

**Top attention leaks:** (1) `AGENT.md` + `PRD*.md` vs handwritten POM reality, (2) frozen SIT tree still visible in search paths, (3) giant POM files.

**Settled decisions:** ADR-010, **adr-ppd-single-source (AD-2)**, ADR-012–013; default reading set in `ai-auto-test-playwright/AGENTS.md`.

## Pattern consistency (ADR summary)

| ID | Title | Doc |
|----|--------|-----|
| ADR-010 | E2E git reference + sync (PPD path only) | `docs/adr/ADR-010-e2e-reference-source-of-truth.md` |
| **AD-2** | **PPD single source; SIT tree frozen** | `docs/decisions/adr-ppd-single-source.md` |
| ADR-011 | ~~Dual tree parity~~ | **Superseded** by adr-ppd-single-source |
| ADR-012 | Handwritten POM delivery | `docs/adr/ADR-012-handwritten-pom-delivery-path.md` |
| ADR-013 | Dashboard project identity | `docs/adr/ADR-013-dashboard-project-identity.md` |

### AD-2 (current)

- **Edit / sync / Run:** only `reference-projects/sales-portal-ppd/` → `sync-sales-portal-ppd-to-worker.sh` → `/data/projects/sales-portal-ppd/tests/`.
- **Frozen:** `reference-projects/sales-portal/` — read-only archive; no sync, no Run on `/data/projects/sales-portal`.
- **Porting:** copy flows from frozen SIT into PPD and adapt (SSO, English UI, manual KYC, payment APIs) — not verbatim.

## Remediation backlog

| Slice | Status / intent |
|-------|------------------|
| S1 Doc scissors (`AGENT.md`, `MODULES.md`) | **Done** (`4187db6`) |
| S2 | **Replaced:** ~~dual-tree parity~~ → `scripts/check-sales-portal-frozen.sh` (block edits to `sales-portal/`); `check-sales-portal-parity.sh` retired |
| S3 | **Pending:** sync checklist / cursor rule — **PPD only** (`sync-sales-portal-ppd-to-worker.sh` after every `sales-portal-ppd/tests/**` edit) |
| S4 Split `sim_service_page` | Deferred |
| S5 More server vitest + CI | Deferred |

## Maintainer decisions

1. **Single editing tree (2026-12-14):** PPD only; SIT reference frozen — see `docs/decisions/adr-ppd-single-source.md`.
2. **Reading set:** `AGENTS.md` + `sales-portal-ppd/README.md` + touched spec/POM — **no default `PRD*.md`**.

## Historical note (2026-12-14 morning)

Earlier text assumed **PPD leads + periodic merge to dev** and `check-sales-portal-parity.sh`. That policy is **withdrawn** in favor of AD-2 above.