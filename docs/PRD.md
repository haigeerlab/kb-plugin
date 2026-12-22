# `kb` 产品需求文档（PRD v2.0 — 对齐 v0.1.6 现行基线）

> **状态**：已发布 **`v0.1.6`**，处于活跃维护期（仅依赖 Python 3.9+ 标准库，零第三方运行依赖）。
>
> **交叉索引**：[ARCHITECTURE.md](./ARCHITECTURE.md) · [GLOSSARY.md](./GLOSSARY.md) · [FLOWS-AND-STATES.md](./FLOWS-AND-STATES.md) · [decisions/README.md](./decisions/README.md) · [cli-reference.md](./cli-reference.md)

---

## 一、产品定位与硬边界

**一句话定位**：在 Claude Code、Codex 与 Antigravity（AGY）中共用同一个带逐字出处、写入前脱敏的个人本地经验知识库。

- **核心原则**：「采集宽松、入库严格；出处逐字可核对；不删旧结论」。
- **能解决**：跨项目经验流失、重复踩坑、AI 每次从零起步、历史结论真假混淆。
- **绝不解决（Non-Goals）**：
  - 不做团队多人实时协同 Wiki 或权限系统；
  - 不替代项目代码 Lint 或实时待办/工单系统（代码检查归 `arch-harness`，临时待办归 `~/.agent-memos/<project>.md`）；
  - 不在未经确认且未开启 `auto_save` 时静默改写 `wiki/` 正文；
  - 不跳过脱敏扫描、不上传对话全文、不直改业务仓库或全局规则文件；
  - 不反向写入 `delegate` 目录，不接触未配置之外的任何目录。

---

## 二、产品形态：双仓隔离

为避免插件缓存更新污染个人数据、确保私有经验与公开插件源码物理隔离，采用双仓架构（详见 [ADR-001](./decisions/ADR-001-separate-vault-and-plugin-repos.md)）：

| 仓库 | 性质 | 承载内容 |
|---|---|---|
| **插件仓**（`haigeerlab/kb-plugin`） | 公开仓库 | `plugins/kb/`（4 核心 Skill、Claude `SessionEnd` Hook、`scripts/kb.py`、`kblib/`、模板、`interface.json` 1.0）与测试夹具 |
| **知识库（Vault）** | 私有本地 Git 仓库 | `SCHEMA.md`、`index.md`、`log.md`、`inbox/`、`raw/`、`wiki/`（5 类子目录）、`templates/`、`redaction-allow.txt` |

本机配置与敏感词表（`config.json`、`blocklist.txt`、`aliases.json`）仅存本机 `~/.config/kb/`（支持 `KB_CONFIG` 隔离），绝不进入知识库或插件仓。

---

## 三、目标用户与三宿主能力边界

| 能力 / 入口 | Claude Code | Codex | Antigravity (AGY) |
|---|---|---|---|
| `/kb:ask`（只读检索） | 支持 | 支持 | 支持 |
| `/kb:save`（单条沉淀 / `save auto`） | 支持 | 支持（遇 `.git` 沙箱只读时用 `commit-pending` 补提交） | 支持 |
| `/kb:compile`（批量整理） | 支持 | 支持 | 支持 |
| `/kb:lint`（确定性体检 + 可选语义体检） | 支持 | 支持 | 支持 |
| `SessionEnd` 自动记候选指针 & 只读扫 `delegate` | **支持**（仅记路径指针，不存正文） | 不触发（直接用 `/kb:save` 或 `/kb:compile`） | 不触发（直接用 `/kb:save` 或 `/kb:compile`） |

> 对外接口契约：`plugins/kb/interface.json`（version `1.0`），发布 `kb:ask` 只读 JSON 检索协议。

---

## 四、核心能力清单与用户旅程

1. **知识库初始化与自检（`config set-vault` / `config init-redaction` / `init` / `doctor`）**
   - 显式配置知识库绝对路径（绝不从 `cwd` 猜位置），支持预览后 `--confirm` 写入；`init` 仅补缺失骨架，绝不覆盖已有文件。
   - `doctor` 核对配置、目录可读性（含沙箱权限受限明确提示）、Python >= 3.9 及本地脱敏规则是否存在。
2. **写入前脱敏（`redact`）**
   - 先执行 `aliases.json` 最长优先代号替换，再扫描密钥/凭证、IPv4、内网主机名、邮箱与本地 `blocklist.txt`（含代码块）；支持库内 `redaction-allow.txt` 仅存哈希精确放行。
3. **两段确认单条沉淀与恢复（`save preview/apply` / `commit-pending`）**
   - 草稿经脱敏 + 临时克隆全量契约叠加校验 → 输出 diff 与 16 位预览指纹 → 人工确认后原子写盘并本地提交 `save: <标题>`（永不自动 push）。
   - 写入成功但 `git` 提交失败时生成 `.kb-pending.json`，由用户或终端运行 `commit-pending` 安全收尾。
4. **显式开启的门禁自动沉淀（`config set-auto-save` / `save auto`）**
   - 默认关闭（`auto_save: false`）；显式开启后，低风险新增页通过五道硬门禁可直接写入并标记 `auto_saved: true`；脱敏命中硬拒绝不暂存；超边界或脏工作区静默落入本机草稿箱 `staged-drafts`，由后续 `/kb:compile` 统一审阅（详见 [FLOWS-AND-STATES.md](./FLOWS-AND-STATES.md)）。
5. **批量编译与候选回流（`candidates` / `compile` / `capture`）**
   - 本机队列 `candidates.jsonl` 管理 Claude 会话候选指针与只读采集的 `delegate` 执行结果快照（`${KB_DELEGATE_DIR}`，不改 `delegate` 目录）。
   - `/kb:compile` 分批处理 `inbox/` 积压、候选会话与静默暂存草稿，逐条独立提交 `compile: <标题>`。
6. **只读检索（`ask search`）**
   - 大小写不敏感字面多词匹配 `wiki/` 正文与代码块，区分 `current` / `outdated` / `disputed`，优先展示现行结论并附 `Raw:` 原文出处。
7. **确定性与语义体检（`check` / `lint` / `lint fix` / `semantic-pack` / `semantic-verify`）**
   - `check` 校验 13 类契约（含 `inbox/` 与 `raw/` 不可变、`Raw:` 逐字出处、index/log 一致性、脱敏）。
   - `lint` 输出分组报告与规模指标；`lint fix` 支持三类安全修复（补 `index`、删 `index` 断链、唯一同名目标修复）。
   - 可选语义体检（`semantic-pack` + `semantic-verify`）核验引文逐字存在并打码脱敏，仅输出报告不改库。

---

## 五、与 `haigeerlab` 生态的协作边界

| 关联组件 | 关系 | 边界红线 |
|---|---|---|
| `autopilot-hub` | 槽位 0（查旧坑）与槽位 4（沉淀经验）调用方；托管 CI/发版驱动 | 本仓零侵入，发版由 `autopilot solo-release` 驱动 |
| `delegate-plugin` | 上游只读数据源（`scan-delegate`） | 仅只读 `${KB_DELEGATE_DIR:-${TMPDIR:-/tmp}/delegate}`，绝不写 `delegate` 目录 |
| `spec-guard-plugin` | 可选探测 `interface.json` 提示 `/kb:ask` | 无强制依赖，独立可用 |
| `arch-harness` / `role-hub` | 各自管工程门禁与工单网关 | 职责正交，互不替代 |

---

## 六、已锁定设计决策

- [ADR-001](./decisions/ADR-001-separate-vault-and-plugin-repos.md)：数据与插件源码双仓物理隔离，敏感词表永不入库。
- [ADR-002](./decisions/ADR-002-preview-fingerprint-and-atomic-writer.md)：临时克隆叠加校验 + 16 位预览指纹 + `.kb-pending.json` 提交降级。
- [ADR-003](./decisions/ADR-003-explicit-auto-save-gate-and-draftbox.md)：默认人工确认；仅显式开启 `auto_save` 才允许低风险新增页五道硬门禁直写与静默草稿箱。
