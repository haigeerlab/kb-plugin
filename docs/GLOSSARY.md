# `kb` 术语、配置与退出码字典（GLOSSARY v1.0）

> **定位**：与 [PRD.md](./PRD.md)、[ARCHITECTURE.md](./ARCHITECTURE.md) 及 [cli-reference.md](./cli-reference.md) 对齐的唯一术语、状态枚举、环境变量与退出码字典。

---

## 一、核心领域术语

| 术语 | 标识 / 路径 | 唯一定义 |
|---|---|---|
| 知识库（Vault） | `config.json` 中 `vault` | 独立的私有本地 Git 仓库，存放个人知识与不可变原文，与插件源码仓物理分离 |
| 原始经验摘录 | `inbox/*.md` | 每次沉淀追加的经验摘录文件，**提交后受 `immutable` 保护，禁止修改或删除** |
| 外部原始资料 | `raw/*` | 外部资料原文，同样受 `immutable` 保护 |
| 编译知识页 | `wiki/<type-dir>/*.md` | 结构化知识页，所有承重事实须可在 `Raw:` 指向的 `inbox/` 或 `raw/` 原文中逐字核对 |
| 索引 / 日志 | `index.md` / `log.md` | 全局分类索引与本地操作记录，随 `save` / `compile` / `lint fix` 事务更新 |
| 预览指纹 | 16 位十六进制字符串 | 绑定初始 HEAD、工作区状态、草稿原文与替换结果的摘要；`apply --confirm` 必须严格匹配 |
| 待提交记录 | `.kb-pending.json` | 写入成功但 `git add/commit` 失败（如 Codex 沙箱 `.git` 只读）时在 Vault 根生成的断点记录 |
| 自动沉淀标记 | `auto_saved: true` | 显式开启 `auto_save` 且通过五道硬门禁直写的新 `wiki/` 页面自动注入的 Frontmatter 标记 |
| 静默草稿箱 | `${KB_STATE_DIR}/staged-drafts/` | `auto_save` 遇脏工作区、待提交记录或高风险改动（如改已有非 project `wiki/` 页）时的外置暂存目录 |
| 候选队列 | `${KB_STATE_DIR}/candidates.jsonl` | 本机存储的 Claude 会话指针与只读采集的 `delegate` 快照待编译清单（不进 Vault Git） |
| 脱敏三文件 | `blocklist.txt` / `aliases.json` / `redaction-allow.txt` | 前两者存 `~/.config/kb/`（本地私有）；`redaction-allow.txt` 存 Vault 根（仅存 SHA-256 前 16 位哈希） |

---

## 二、页面类型与结论状态枚举

### 2.1 五类知识页目录与必填章节（`kblib/vault.py`）

| `type` | 目录 | 必填章节 |
|---|---|---|
| `pitfall` | `wiki/pitfalls/` | 症状、原因、解法、适用范围、如何验证 |
| `decision` | `wiki/decisions/` | 背景、选项、决定、理由、后果 |
| `tech` | `wiki/tech/` | 原理、用法、坑、搭配、最佳实践 |
| `pattern` | `wiki/patterns/` | 问题、方案、适用条件、反例 |
| `project` | `wiki/projects/` | 概况、相关坑、相关决策 |

### 2.2 结论状态与来源宿主枚举

- **结论状态（`ask` / `checks`）**：`current`（现行有效） · `outdated`（已过时标注块或 `status: superseded` 整页） · `disputed`（争议标注块）。
- **候选队列状态（`candidates.jsonl`）**：`pending` · `compiled` · `dropped` · `expired`（超 25 天提示即将过期；源记录不存在自动标 `expired`）。
- **暂存草稿状态（`staged-drafts/draft-st*/meta.json`）**：`pending`（写入后待处理）及后续经 `mark_staged` 更新的常规目标态（`compiled` / `dropped`）。
- **`auto_save` 返回 `mode` 枚举**：`saved`（五道硬门禁全过已本地提交） · `staged`（已静默暂存草稿箱） · `disabled`（未开启 `auto_save`） · `rejected`（脱敏命中、格式/契约错误或权限异常，未写入且未暂存）。
- **宿主标识（`host`）**：`claude-code` · `codex` · `agy` · `unknown`。

---

## 三、环境变量与关键配置键

| 名称 | 默认值 | 用途 |
|---|---|---|
| `KB_CONFIG` | `~/.config/kb/config.json` | 覆盖本机配置文件路径（同目录解析 `blocklist.txt` 与 `aliases.json`） |
| `KB_STATE_DIR` | `~/.local/state/kb` | 覆盖本机状态目录（锁文件、`candidates.jsonl`、`staged-drafts/`、`capture.log`、`delegate/`），严禁位于 Vault 内 |
| `KB_DELEGATE_DIR` | `${TMPDIR:-/tmp}/delegate` | 覆盖 `scan-delegate` 只读扫描目录 |
| `config.json: auto_save` | `false` | 是否允许 `kb.py save auto` 走五道硬门禁直写 |
| `config.json: session_capture` | `true` | 是否启用 Claude Code `SessionEnd` 静默指针采集 |
| `config.json: delegate_capture` | `true` | 是否在采集时只读扫描 `delegate` 公开结果 |
| `config.json: delegate_min_answer_bytes` | `200` | `delegate` 成功结果最小答复字节阈值（`0` 表示不过滤） |

---

## 四、统一退出码字典

| 退出码 | 语义 | 典型场景 |
|---|---|---|
| `0` | 成功 / 有命中 / 已暂存 | `ask` 有命中、`save apply` 成功、`save auto` 返回 `saved` 或 `staged`、`lint` 无问题 |
| `1` | 校验/脱敏/写入失败，或无命中 | `check` 有发现、`redact` 命中、`ask` 无命中（仍输出合法 JSON）、脏工作区拒绝写入、`auto_save` 硬拒绝 |
| `2` | 配置或用法错误 | 缺 `config.json`、参数非法、未开启 `auto_save` 调用 `save auto`、无 `.kb-pending.json` 调 `commit-pending` |
| `3` | 预览指纹失效 | `save apply` / `compile apply` / `lint fix apply` 执行前 HEAD、工作区或草稿发生变化 |
