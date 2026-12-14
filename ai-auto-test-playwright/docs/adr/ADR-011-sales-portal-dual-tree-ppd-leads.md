# ADR-011: Sales Portal dual tree — PPD leads, merge to dev

**Status:** Superseded by [adr-ppd-single-source.md](../decisions/adr-ppd-single-source.md) (2026-12-14)  
**Date:** 2026-12-14  
**Maps:** Agent-readiness AD-2 (historical)

## Context

The same Sales Portal POM suite targets **dev** (`reference-projects/sales-portal`, ocpuat) and **pre-production** (`reference-projects/sales-portal-ppd`, ocpppd). The trees diverge in many files. Agents need a merge policy and a mechanical drift check.

## Decision

1. **Short term:** **PPD tree leads**; periodically **merge PPD → dev** (sales-portal-ppd → sales-portal) so dev catches up on shared logic.
2. **Verification:** `scripts/check-sales-portal-parity.sh` compares both `tests/` trees. Any file pair that differs and is **not** on the allowlist below fails the check (expected to fail until the next merge window).
3. **Long term (deferred):** “Single directory + env only” is a **separate epic**, to be evaluated **after remediation S4** (POM split), not in this ADR.

## Parity allowlist

These paths (relative to each tree’s `tests/` root) **may differ** between dev and PPD without failing parity:

```
conftest.py
pytest.ini
MODULES.md
data/sim_pool.json
data/hkid_pool.json
helpers/cashier_sit_topup.py
data/kyc_factory.py
data/offer_factory.py
pages/gateway_payment_page.py
```

**PPD-only paths (no dev counterpart required):**

```
scripts/audit_sim_pool_ppd.py
scripts/diag_english_fix.py
scripts/diag_lang_click.py
scripts/diag_locale_reload.py
scripts/diag_login_flow.py
scripts/diag_reach_offer.py
```

**Ignored for compare (never fail parity):**

- `__pycache__/`, `.pytest_cache/`, `.state/`, `test-results/`, `.runs/`, `*.pyc`
- `fixtures/auth.json`

All other paths present in **both** trees must be **byte-identical** after a merge from PPD to dev.

## Consequences

- Intentional env-specific behavior stays in the allowlist; everything else must merge.
- Parity failure is a signal to merge or update the allowlist via ADR amendment, not to silence the script.