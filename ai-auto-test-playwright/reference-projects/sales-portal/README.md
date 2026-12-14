# Sales Portal reference tests (SIT) — FROZEN

**Do not edit, sync, or Dashboard Run this tree.** It is a read-only archive (ocpuat/SIT). All development: [`../sales-portal-ppd/`](../sales-portal-ppd/) — see [`docs/decisions/adr-ppd-single-source.md`](../../docs/decisions/adr-ppd-single-source.md).

When porting a flow from here into PPD, copy and **adapt** for pre-production (SSO, English UI, manual KYC, payment APIs) — do not paste verbatim.

## Historical layout

- Versioned backup of an older SIT pytest project; live SIT volume was `/data/projects/sales-portal/tests/` (no longer used for delivery).

## One-way backup (retired for feature work)

`scripts/sync-reference-sales-portal.sh` (worker → reference) is **not** part of the active workflow. Archival emergencies only, with team agreement.