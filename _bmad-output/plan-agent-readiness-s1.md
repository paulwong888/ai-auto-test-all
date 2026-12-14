---
status: done
baseline_revision: 765adf1
ticket: agent-readiness-s1
context:
  - ai-auto-test-playwright/AGENT.md
  - ai-auto-test-playwright/reference-projects/sales-portal/tests/MODULES.md
  - ai-auto-test-playwright/reference-projects/sales-portal-ppd/tests/MODULES.md
  - ai-auto-test-playwright/AGENTS.md
  - _bmad-output/agent-readiness-ai-auto-test-playwright.md
---

# S1 — Doc scissors (agent-readiness)

## Goal

Trim platform agent docs so Sales Portal work does not load PRD bloat or MODULES env encyclopedia. Source: `_bmad-output/agent-readiness-ai-auto-test-playwright.md` remediation slice S1.

## Acceptance

1. **AGENT.md** opens with Sales Portal redirect to `AGENTS.md`, explicit ban on default `PRD*.md` for E2E, Pi marked non-primary.
2. **AGENT.md** has §0 current delivery path (handwritten POM + sync + Run).
3. **AGENT.md** §2 is a short PRD pointer list, not a full milestone table as the primary navigation.
4. **MODULES.md** (both `reference-projects/sales-portal/tests/` and `sales-portal-ppd/tests/`) **环境** section is ≤8 bullets, pointing to `AGENTS.md`, environment README, `conftest.py`/Dashboard env — no long env variable catalog.

## Code Map

| File | Action |
|------|--------|
| `ai-auto-test-playwright/AGENT.md` | Verify or apply trims |
| `reference-projects/sales-portal/tests/MODULES.md` | Verify or apply trims |
| `reference-projects/sales-portal-ppd/tests/MODULES.md` | Verify or apply trims |

## Tasks

- [x] Task 1: Verified at commit `4187db6` — all acceptance met; no edits needed.
- [x] Task 2: N/A (no gaps).
- [x] Task 3: Unrelated files untouched.

## Verification

```bash
cd ai-auto-test-playwright
grep -q '不要默认打开' AGENT.md
grep -q '当前交付路径' AGENT.md
grep -q 'ai-auto-test-playwright/AGENTS.md' reference-projects/sales-portal/tests/MODULES.md
grep -q 'ai-auto-test-playwright/AGENTS.md' reference-projects/sales-portal-ppd/tests/MODULES.md
! grep -q 'SALES_PORTAL_TOPUP_MERCHANT_TRAN_ID' reference-projects/sales-portal/tests/MODULES.md
wc -l reference-projects/sales-portal/tests/MODULES.md reference-projects/sales-portal-ppd/tests/MODULES.md
```

All grep checks must succeed; each MODULES.md should be ≤45 lines total.