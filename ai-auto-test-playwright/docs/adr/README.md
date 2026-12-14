# Architecture decision records (ai-auto-test-playwright)

Product-wide ADRs also appear in [PRD.md](../../PRD.md) (ADR-001–009). Agent-readiness and Sales Portal delivery ADRs:

| ADR | Title |
|-----|--------|
| [ADR-010](ADR-010-e2e-reference-source-of-truth.md) | E2E tests: git reference + worker sync |
| [ADR-011](ADR-011-sales-portal-dual-tree-ppd-leads.md) | ~~Dual tree parity~~ **Superseded** |
| [adr-ppd-single-source](../decisions/adr-ppd-single-source.md) | **PPD single source; SIT tree frozen (AD-2)** |
| [ADR-012](ADR-012-handwritten-pom-delivery-path.md) | Handwritten POM + Dashboard Run (Pi pipeline deferred) |
| [ADR-013](ADR-013-dashboard-project-identity.md) | Dashboard project id vs workspace path |

Frozen SIT guard: `scripts/check-sales-portal-frozen.sh` (adr-ppd-single-source).