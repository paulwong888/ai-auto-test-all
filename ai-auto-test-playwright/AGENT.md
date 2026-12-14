# ai-auto-test-playwright — Agent 开发指南

> **Sales Portal 测例：** 不要从本文件起步。读 [`AGENTS.md`](./AGENTS.md) + 对应 `reference-projects/sales-portal*/README.md` + 你改动的 spec/POM；**不要默认打开 `PRD*.md`**（ADR-012）。  
> **平台 server/dashboard/worker 代码：** 继续用本文件与下方 PRD 索引。

> Pi 行为准则（**当前未作为主交付路径**）：[`templates/project-scaffold/.pi/AGENTS.md`](templates/project-scaffold/.pi/AGENTS.md)。

## 0. 当前交付路径（2026-12）

| 范围 | 入口 |
|------|------|
| Sales Portal E2E | [`AGENTS.md`](./AGENTS.md)、[`docs/decisions/adr-ppd-single-source.md`](./docs/decisions/adr-ppd-single-source.md)（仅 `sales-portal-ppd`） |
| 平台实现 / API | 本文件 §2 PRD 索引、`docs/RUN-VNC.md` |

Sales Portal：**手写 POM → sync → Dashboard Run**。Pi codegen/plan/fix 尚未作为生产路径启用。

## 1. 项目定位

构建 **Web 化 Playwright pytest E2E 自动化平台**（长期愿景含录制与 AI 计划；**当前 Sales Portal 见 §0**）：

```
上传录制 → AI 生成用例计划 → 人工确认 → 生成 POM 代码 → Worker 执行 → HTML 报告 → fix 分析
```

| 维度 | ai-auto-test-platform | 本项目 |
|------|----------------------|--------|
| 测试语言 | TypeScript | **Python** |
| 测试框架 | Playwright Test CLI | **pytest-playwright** |
| 用例来源 | BDD Gherkin | **Codegen 录制 + AI 计划** |
| Agent Skills | e2e-test-env | **playwright-codegen / run-report / fix** |

**仓库外参考资产：**

- 样例工程：[`../tests/`](../tests/)（Sauce Demo 15 用例）
- Skills：[`../skills/playwright-e2e/cn/`](../skills/playwright-e2e/cn/)
- 平台参考：[`../ai-auto-test-platform/test-server/`](../ai-auto-test-platform/test-server/)

---

## 2. 文档索引（改平台代码时再读）

- **API / 模型 / 验收：** [PRD.md](./PRD.md)  
- **里程碑与实现差异：** [PRD-MVP-Implementation.md](./PRD-MVP-Implementation.md)、[PRD-Phase2-Implementation.md](./PRD-Phase2-Implementation.md)、[PRD-Phase3-Implementation.md](./PRD-Phase3-Implementation.md)、[PRD-Phase4-Implementation.md](./PRD-Phase4-Implementation.md)  
- **Run / Record VNC：** [docs/RUN-VNC.md](./docs/RUN-VNC.md)  
- **Sales Portal ADR：** [docs/adr/README.md](./docs/adr/README.md)

**默认 demo：** `AUTH_DISABLED=true`（docker `.env`），生产需启用 JWT + 项目成员。

---

## 3. Monorepo 目标结构

```
ai-auto-test-playwright/
├── AGENT.md                 # 本文件
├── PRD*.md
├── package.json             # npm workspaces: server + dashboard
├── docker/                  # compose + Dockerfile
├── server/                  # Express 5 + TypeScript API
├── dashboard/               # Vite + React（:8040）
├── worker/                  # Python pytest Worker
├── templates/project-scaffold/
├── docker/skills/           # Pi skills（codegen / run-report / fix）
└── scripts/demo-saucedemo.sh
```

---

## 4. 实施顺序（严格遵守，不可跳步）

| 里程碑 | 核心交付 | 状态 |
|--------|----------|------|
| **M1** | monorepo、postgres、projects CRUD、`/health`、scaffold 模板 | **已完成** |
| **M2** | init-template、record/upload、Pi plan/code、jobs API | **已完成** |
| **M3** | Python Worker、`/opt/venv/bin/pytest`、run/report、WebSocket | **已完成** |
| **M4** | Dashboard 7 页、fix/analyze、demo 脚本 | **已完成** |
| **Phase 2 P2-M1** | 计划版本（编辑、diff、planVersionId codegen） | **已完成** |
| **Phase 2 P2-M2** | fix apply/verify 闭环 + FixReview UI | **已完成** |
| **Phase 2 P2-M3** | run preset、rerunFailedOnly、TC 选择 | **已完成** |
| **Phase 2 P2-M4** | run compare、trend、History 页 | **已完成** |
| **Phase 3 P3-M1** | Redis/BullMQ + 多 project 并行 run | **已完成** |
| **Phase 3 P3-M2** | noVNC Web 录制 | **已完成** |
| **Phase 3 P3-M3** | Git bind/push/PR | **已完成** |
| **Phase 3 P3-M4** | CI webhook + GitHub Action | **已完成** |
| **Phase 3 P3-M5** | 邮箱登录 + RBAC + audit | **已完成** |
| **Phase 4 P4 Run VNC** | Run 页 noVNC 预览 | **已完成** |

---

## 5. MVP 已建模块清单

以下模块 **已存在**，Agent 勿重复创建：

| 模块 | 路径 |
|------|------|
| pytest 命令构建 | `server/src/services/pytest-runner.ts` |
| Plan 编排 | `server/src/services/plan-service.ts` |
| Code 编排 | `server/src/services/codegen-service.ts` |
| Fix 编排 | `server/src/services/fix-service.ts` |
| Run 编排 | `server/src/services/run-service.ts` |
| Workflow | `server/src/services/workflow-service.ts` |
| Jobs CRUD | `server/src/repositories/job-repository.ts` |
| Fix 持久化 | `server/src/repositories/fix-suggestion-repository.ts` |
| Worker HTTP | `worker/server.py` |
| Dashboard | `dashboard/src/`（7 页面 + hooks） |
| Demo 脚本 | `scripts/demo-saucedemo.sh` |

**从 platform 复用（已落地）：** `server/src/pi/*`、`server/src/ws/ws-hub.ts`、`project-template-service.ts`

**API 响应格式（与 platform 不同）：**

```json
{ "ok": true, "data": { } }
{ "ok": false, "error": { "code": "INVALID_WORKSPACE", "message": "..." } }
```

**字段命名：** `workspacePath`、`baseUrl`（不用 platform 的 `repoPath`、`targetUrl`）。

---

## 6. 关键 ADR（不可违反）

| ID | 决策 |
|----|------|
| ADR-007 | MVP 必须有 `jobs` 表（plan/code/fix/run） |
| ADR-008 | Worker 使用镜像内 `/opt/venv/bin/pytest`，**不依赖** workspace `.venv` |
| ADR-009 | MVP 每项目**单 module**；多模块请拆项目 |
| ADR-P3-008 | Phase 3：BullMQ 在 **Node** 消费，Python Worker 仍走 HTTP |

---

## 7. 编码原则

1. **最小 diff** — 只改当前里程碑相关文件，不顺手重构
2. **对齐 platform 风格** — Express 5、TypeScript、`zod` 校验、ESM（`"type": "module"`）
3. **不提交敏感/产物** — `.env`、`auth.json`、`report.html`、`test-results/`
4. **路径沙箱** — `workspacePath` 必须在 `ALLOWED_REPO_PREFIXES` 白名单内
5. **中文注释** — 仅在非显而易见处使用；代码标识符用英文

---

## 8. MVP 验收命令

```bash
cd docker && docker-compose up --build -d
# 部分环境请用 docker compose up --build -d

curl http://localhost:8040/health
# → server/database/worker: up

open http://localhost:8040/projects

# 全链路 demo（无 Pi 时预置 tests/）
SEED_TESTS=always MODE=ci ../scripts/demo-saucedemo.sh
```

对照 [PRD.md 第 9 章](./PRD.md#9-mvp-验收标准) 与 [PRD-MVP-Implementation.md §7 实现差异](./PRD-MVP-Implementation.md#7-mvp-完成说明--实现差异)。

---

## 9. 本地开发（不用 Docker）

```bash
npm install
npm run dev -w server          # API :3001
npm run dev:dashboard          # UI :8040（代理 /api /ws → 3001）
```

Server 环境：`cd server && cp ../docker/.env.example .env`，设置 `POSTGRES_HOST=localhost`、`POSTGRES_PORT=5434`。

---

## 10. 已知限制（Agent 勿误判为 bug）

1. **Headed / SlowMo / Run 预览** — Headed **不会**在用户桌面弹浏览器。**debug**（及 custom+预览）通过 Run 页 noVNC 看 Worker 虚拟桌面；**ci** 无预览。见 [docs/RUN-VNC.md](./docs/RUN-VNC.md)。
2. **录制** — 支持本地上传与 **Phase 3 Web 录制 noVNC**（人工操作 codegen，非 Run 执行预览）。
3. **单 module** — 每项目一个 `moduleName`；多模块请拆多个项目（ADR-009）。
4. **Run 状态更新偏慢** — pytest 本身 ~45s，但 Worker NDJSON 流关闭慢导致 DB 状态延迟；server 已从 log 行 fallback 解析 passed/failed。
5. **Pi 依赖** — plan/code/fix 需 `docker/.env.local` 中 `DASHSCOPE_API_KEY`；无 Key 时用 `SEED_TESTS=always` demo 跳过 AI 步骤。
6. **UI polish 未完成** — Record 页缺 codegen 命令复制区；Tab 未按 workflow stage 禁用（见 Implementation §7）。
