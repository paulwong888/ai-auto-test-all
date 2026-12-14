# Sales Portal reference tests (PPD)

**唯一开发与维护目录**（SIT `../sales-portal/` 只读冻结）。政策：[`docs/decisions/adr-ppd-single-source.md`](../../docs/decisions/adr-ppd-single-source.md)。改测例后必做同步清单：[`docs/SYNC-CHECKLIST.md`](../../docs/SYNC-CHECKLIST.md)。

PPD environment (pre-production).

| Item | Value |
|------|--------|
| **Base URL** | `https://sales-portal-ogp-crm.apps.ocpppd.three.com.hk/` |
| **SIT original** | `reference-projects/sales-portal/` (unchanged) |
| **Worker path** | `/data/projects/sales-portal-ppd/tests/` |

## Sync to worker (before Run)

```bash
cd ai-auto-test-playwright
chmod +x scripts/sync-sales-portal-ppd-to-worker.sh
./scripts/sync-sales-portal-ppd-to-worker.sh
```

## Platform project

Create a **separate** Dashboard project with:

- `workspacePath`: `/data/projects/sales-portal-ppd` (container path)
- **Target URL**: `https://sales-portal-ogp-crm.apps.ocpppd.three.com.hk/`

Regenerate SSO storage after first deploy:

```bash
# inside worker or local with PPD access
python tests/scripts/refresh_sso_login.py
```

## URL scope

Only the **Sales Portal host** was rewritten from SIT (`sales-portal-ogp-sit-crm.apps.ocpuat…`) to PPD.  
Portal and RHSSO hosts target **PPD** (`sales-portal-ogp-crm.apps.ocpppd`, `rhsso.apps.ocpppd`). Payment gateway (`wwwuat.three.com.hk`) and cashier CRM API may still point at SIT—adjust if PPD uses different endpoints.
