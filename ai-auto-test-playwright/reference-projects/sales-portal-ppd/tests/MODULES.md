# Sales Portal 测试模块

| 模块 ID | Spec | 说明 |
|---------|------|------|
| `sales-portal-5GBB-0929` | `specs/test_sales_portal_5gbb_0929.py` | 5G BB 全流程 smoke **4** 条：在线 / Cashier / Direct Sale / Fortress（`test_tc100_5gbb_*_payment`） |
| `sales-portal-sim-only` | `specs/test_sales_portal_sim_only.py` | Sim Only 全流程 smoke **4** 条：Online / Cashier / Direct Sale / Fortress（`test_tc100_sim_only_*_payment`） |
| `sales-portal-multi-sim` | `specs/test_sales_portal_multi_sim.py` | Multi-SIM 全流程 smoke **4** 条：Online / Cashier / Direct Sale / Fortress（`test_tc100_multi_sim_*_payment`） |

## POM（5GBB 在线支付）

| 文件 | 类 | 对应 Angular 步 |
|------|-----|----------------|
| `pages/sim_service_page.py` | `SimServicePage` | SELECT_SIM + SIGN（ICCID / SSA 条款 / canvas） |
| `pages/payment_method_page.py` | `PaymentMethodPage` | PAYMENT（`Cashier` / `OnlinePayment` / `DirectSales` / `FortressPayment`） |
| `pages/fortress_shop_page.py` | `FortressShopPage` | Fortress Shop ID（`SALES_PORTAL_FORTRESS_SHOP_ID`） |
| `pages/phone_selection_page.py` | `PhoneSelectionPage` | SELECT_PHONE（Channel Number / MNMS 新号） |
| `pages/activation_date_page.py` | `ActivationDatePage` | Select Activation Date（Sim Only 直点 `>`） |
| `pages/step8_complete_page.py` | `Step8CompletePage` | COMPLETE（`app-step8-complete`，自动 `window.open` 网关） |
| `pages/gateway_payment_page.py` | `GatewayPaymentPage` | SIT：wwwuat/付款；PPD：CyberSource 填表 Pay 后等弹窗关闭，主屏 `Check Payment Status` |
| `pages/payment_result_page.py` | `PaymentResultPage` | Check Payment Status / Back to index |

## 计划与可执行用例

- **Plan 页 / workflow** 可按模块切换计划文档（plan 内 TC 多为步骤说明，**不**一一对应独立 pytest）。
- **Run 页** 下拉来自 `GET /api/projects/:id/tests/collect`（pytest `--collect-only`），当前合计 **12** 条可执行 nodeId（已移除 browse 模块 TC-001～TC-007）；勿用 plan 正则扫 TC 数当可跑列表。
- **Run 录像**：Dashboard Run 页勾选「录像」→ Worker pytest 加 `--video=on`；`logged_in_page` 须用 pytest-playwright 的 `context`（已对齐），产物在 `tests/test-results/**/video.webm`；报告页可预览/下载。

## 历史 / 归档

- `recorded/saucedemo.py`、`plans/saucedemo-test-plan.md`：早期误命名或模板拷贝，**非** Sauce Demo 被测系统；保留仅供对照录制，不参与 collect 列表。

## 环境

- **Agent 入口：** monorepo [`ai-auto-test-playwright/AGENTS.md`](../../../AGENTS.md)（sync、pitfalls、POS 摘要）。
- **PPD 门户 / Worker 路径：** [`../README.md`](../README.md)；默认 Base URL 见 `conftest.py` / `pytest.ini`。
- **运行变量：** Dashboard **项目概览 → 运行环境变量**（写入 Worker pytest）；本地可 shell 覆盖。名称与默认值以 `conftest.py`、`data/*_factory.py` 及本目录 `helpers/cashier_sit_topup.py` 为准。
- **数据池：** `data/sim_pool.json`、`data/hkid_pool.json`；已用状态在 Worker `tests/.state/sim_used.json`、`hkid_used.json`（sync 保留）。
- **唯一编辑树：** 仅维护本目录（PPD）；`reference-projects/sales-portal/` 冻结 — `docs/decisions/adr-ppd-single-source.md`。