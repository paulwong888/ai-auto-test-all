## Summary

<!-- What this PR does -->

## Test plan

<!-- How you verified -->

---

### ai-auto-test-playwright — Sales Portal PPD

_If this PR changes `ai-auto-test-playwright/reference-projects/sales-portal-ppd/tests/**` (or related sync docs), confirm:_

- [ ] Ran `cd ai-auto-test-playwright && ./scripts/sync-sales-portal-ppd-to-worker.sh` after test edits (before Dashboard Run or claiming E2E fixed)
- [ ] `./scripts/check-sales-portal-frozen.sh` passes — no changes under frozen `reference-projects/sales-portal/` except agreed doc-only updates
- [ ] Did not deploy or Run against `/data/projects/sales-portal` (SIT tree is read-only)

Details: `ai-auto-test-playwright/docs/SYNC-CHECKLIST.md`