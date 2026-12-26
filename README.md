# kb

简体中文 | [English](README.en.md)

**在 Claude Code、Codex 与 Antigravity（AGY）中共用同一个带出处的本地经验知识库。** 解决完一个坑或定下一条架构取舍后，一句 `/kb:save` 经脱敏预览写入仓库；之后在任意项目里 `/kb:ask` 即可检索并附原文出处。仅依赖 Python 3.9+ 标准库，零第三方依赖。

## 适用与不适用

- **适合**：单人跨项目沉淀技术踩坑、架构决策（ADR）与工具用法，要求每条结论带 `Raw:` 出处核对，并区分现行（`current`）、已过时（`outdated`）与争议（`disputed`）结论。
- **不适合**：团队多人实时协同知识库，或期望不经过预览确认就自动改写 Wiki 正文的场景。
- 三个宿主都支持 `/kb:ask`、`/kb:save`、`/kb:compile` 和 `/kb:lint`。**普通会话的 `SessionEnd` 自动采集仅支持 Claude Code**。Codex 和 AGY 可直接用 `/kb:save` 或 `/kb:compile`。

### 核心设计原则与知识库结构

- **`session_capture` 与 `delegate_capture` 相互独立，默认都开启**。用 `kb.py capture status` 查看。普通会话只记本机指针，不复制对话内容。`kb.py config set-capture --enabled false --confirm` 和 `capture_ignore_dirs` 只影响普通会话。即使关闭会话采集、命中排除目录或没有可用会话记录，hook 被调用后仍可能扫描 Delegate。
- **Delegate 原结果只读**。KB 排除 `review`，另存本机候选快照，可含答复（最多 20000 字）、失败命令（每条最多 300 字）和元数据。在 `config.json` 设置 `"delegate_capture": false` 可停止后续扫描。关闭采集或将 Delegate 候选标为 `compiled` 或 `dropped` 都不删除历史快照。
- **采集不写入知识库**。正式入库默认须经脱敏、契约检查和预览确认。`auto_save` 默认关闭，显式开启后，`kb.py save auto` 可在通过五道门禁后写入低风险新增页并更新相关项目页。
- **出处逐字可核对**：`wiki/` 页内的承重事实须在 `Raw:` 指向的 `inbox/` 或 `raw/` 原文中逐字存在；已提交原文受 `immutable` 保护。
- **不删旧结论**：被推翻或存疑的内容保留在 `outdated` / `disputed` 标注块中，`/kb:ask` 优先展示现行结论。

`kb.py init` 会在你的知识库目录生成如下骨架（已有文件绝不覆盖）：

```text
<vault>/
├── SCHEMA.md        # 页面规范、frontmatter 与标注块规则
├── index.md         # 全局分类索引（lint 自动维护一致性）
├── log.md           # 本地操作日志（save / compile / lint）
├── inbox/           # 原始经验摘录（不可变基线）
├── raw/             # 外部原始资料
├── templates/       # pitfall / decision / tech / pattern / project 模板
└── wiki/            # 编译后的结构化知识页
```

## 三宿主安装

| Claude Code | Codex | Antigravity（AGY） |
|---|---|---|
| `claude plugin marketplace add haigeerlab/kb-plugin` | `codex plugin marketplace add haigeerlab/kb-plugin --ref v0.1.6` | `agy plugin install <本地克隆>/plugins/kb` |
| `claude plugin install kb@kb-marketplace` | `codex plugin add kb@kb-marketplace` | 或将 `plugins/kb` 链接／复制到 `~/.gemini/config/plugins/kb` |
| 安装后打开新会话即可使用 `/kb:*` | 安装会复制到缓存；改源码后需重跑 `codex plugin add` 并重开会话 | 原生加载 `plugins/kb/.antigravity-plugin/plugin.json`、`skills/` 与 `scripts/` |

> 本地源码克隆安装、缓存刷新与卸载步骤见 [CLI 与运维参考](docs/cli-reference.md)。

## 1 分钟快速上手与交互效果

**第一步：指向一个已存在的知识库目录并初始化骨架**（`<plugin-root>` 为已安装的 `plugins/kb` 目录，配置和初始化可先省略 `--confirm` 预览）：

```bash
python3 -B <plugin-root>/scripts/kb.py config set-vault /绝对路径/kb --confirm
python3 -B <plugin-root>/scripts/kb.py init --confirm
python3 -B <plugin-root>/scripts/kb.py doctor
```

**第二步：在任意项目会话里检索与沉淀（真实交互示例）**

```text
你：/kb:ask 之前处理过 macOS Bash 3.2 空数组报错吗？
助手（检索 wiki/ 后附出处作答）：
  找到 1 条现行结论（wiki/pitfalls/bash32-empty-array.md）：
  macOS 自带 Bash 3.2 在 `set -u` 下展开空数组 `"${ARR[@]}"` 会报 unbound variable，
  需写成 `"${ARR[@]+"${ARR[@]}"}"`。
  依据原文：inbox/2026-10-12-bash32.md#L8-L14（状态：current）。

你：/kb:save 今天排查出 SQLite WAL 在只读沙箱会因建 shm 文件失败，记一条
助手（先脱敏、全量校验并展示预览指纹）：
  预览将新增：
  - inbox/2026-12-16-sqlite-wal-readonly.md
  - wiki/pitfalls/sqlite-wal-readonly.md（及更新 index.md、log.md）
  预览指纹：a3f9c012e4b81702（尚未写入知识库，确认后才原子写入并做本地提交）
你：确认写入
助手：已本地提交 `save: SQLite WAL 在只读沙箱打开失败`，未推送远端。
```

## 高频入口速查

| 入口 | 类型 | 用途 |
|---|---|---|
| `/kb:ask <问题>` | Skill | 只读检索 `wiki/`，返回带原文出处的回答，区分现行、过时与争议结论 |
| `/kb:save [说明]` | Skill | 提炼当前会话经验 → 脱敏与契约预览 → 你确认后写入并本地提交 |
| `/kb:compile` | Skill | 分批整理 `inbox/` 积压、Claude 会话候选与 `delegate` 执行回流快照 |
| `/kb:lint` | Skill | 分组体检断链、孤儿页、过期页与积压，支持 3 类安全修复（可选语义体检） |
| `kb.py doctor` | CLI | 核对配置、知识库可读性、Python 版本及本地脱敏规则文件是否存在 |
| `kb.py init` | CLI | 补齐 `SCHEMA.md`、`index.md`、`log.md`、`inbox/`、`raw/`、`wiki/` 与 `templates/` |
| `kb.py check` | CLI | 只读校验 13 项契约、`inbox/`/`raw/` 不可变性及脱敏规则 |
| `kb.py redact` | CLI | 对草稿或 stdin 运行别名替换与敏感词扫描（支持 `--apply-aliases`） |
| `kb.py commit-pending` | CLI | 当 Codex 沙箱因 `.git` 不可写中断提交时，在终端或高权限会话完成补提交 |

> 全部核心 CLI 均支持 `--json` 结构化输出，退出码统一：`0` 成功/有命中，`1` 校验/脱敏/写入失败（`ask` 无命中亦返回 `1`），`2` 配置或用法错误，`3` 预览指纹失效。

## 在 haigeerlab AI Harness 中的联动

- **可完全独立安装使用**：`kb` 对其他任何插件零强制依赖，单装即可在任意项目里查坑与记笔记。
- **在 Harness 中的位置**：担任 [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) 5 槽位流水线的**槽位 0（摸底查旧坑）**与**槽位 4（收尾沉淀经验）**。KB 可只读扫描 [delegate-plugin](https://github.com/haigeerlab/delegate-plugin) 的结果，在本机另存待编译快照。
- **同生态兄弟仓**：
  - [autopilot-hub](https://github.com/haigeerlab/autopilot-hub)（治理中枢：单文件接入、门禁与发版驱动）
  - [delegate-plugin](https://github.com/haigeerlab/delegate-plugin)（槽位 3：异厂商只读审查与通用委托）
  - [spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin)（槽位 1 扩展：多模块能力图与独立目录约定）
  - [agent-relay](https://github.com/haigeerlab/agent-relay)（低频可选侧翼：单机跨宿主会话信箱与 `memo`）
  - 历史归档仓（不再接入新活）：[module-crew](https://github.com/haigeerlab/module-crew)（正式归档冻结）与 `session-protocol`（本地纯契约归档）。

## 本地配置、脱敏与卸载

- **默认脱敏与隐私边界**：每次 `save` / `compile` 写入前都会运行 `redact` 扫描密钥、IPv4、内网主机名、邮箱与本地 `blocklist.txt`，并按 `aliases.json` 将项目真名替换为代号；两份敏感词表均只存在 `~/.config/kb/` 本机目录，绝不进入知识库 Git 提交。
- **本机配置目录**：`~/.config/kb/config.json` 记录知识库绝对路径（测试可用 `KB_CONFIG` 完全隔离）；可运行 `kb.py config init-redaction --confirm` 生成 `0600` 脱敏规则模板。
- **两段确认与可选门禁自动沉淀**：`set-vault`、`init`、`save`、`compile` 与 `lint fix` 默认只输出预览与 16 位指纹，显式传入 `--confirm` 才原子写入并做本地 Git 提交（从不自动 `push`）；若本机显式开启 `auto_save: true`（`kb.py config set-auto-save --enabled true --confirm`），`kb.py save auto <草稿目录>` 可对低风险新增页过五道硬门禁直写并打 `auto_saved: true`（超边界静默暂存草稿箱，脱敏命中硬拒绝且不暂存）；全部核心子命令均支持 `--json`。
- **Git 身份前提**：若本机配置了 `user.useConfigOnly = true` 与 `includeIf`，请将知识库目录放在被规则覆盖的目录下（如 `~/projects/`），否则写入后本地提交会报 `Author identity unknown`。
- **卸载提示**：卸载宿主插件（`claude plugin uninstall kb@kb-marketplace`、`codex plugin remove kb@kb-marketplace`、`agy plugin uninstall kb`）**不会删除你的知识库或 `~/.config/kb/config.json`**；详细命令见 [CLI 与运维参考](docs/cli-reference.md#卸载)。

## 进阶文档与开发参与

- **核心产品与架构文档**：[PRD](docs/PRD.md) · [架构设计](docs/ARCHITECTURE.md) · [术语与退出码字典](docs/GLOSSARY.md) · [状态机与核心流程](docs/FLOWS-AND-STATES.md) · [架构决策记录（ADR）](docs/decisions/README.md)
- **CLI 参数、JSON 契约、脱敏三文件、候选队列与体检细则**：[CLI 与运维参考](docs/cli-reference.md)
- **插件内置参考与接口契约**：[安装与自检指引](plugins/kb/references/setup-and-doctor.md) · [对外接口契约 (`interface.json`)](plugins/kb/references/interface.md)
- **参与开发与测试验证**：[贡献指南](CONTRIBUTING.md)（[English](CONTRIBUTING.en.md)） · [安全政策](SECURITY.md) · [变更记录](CHANGELOG.md)

> **使用者导航提示**：使用者只需看本页与 `docs/`（以及 `plugins/kb/references/`）；仓内 `spec/` 为本仓生效模块契约。

## 许可证

[MIT](LICENSE)
