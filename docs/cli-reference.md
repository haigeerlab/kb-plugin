# kb CLI 与运维参考

本手册汇总 `kb-plugin` 的本地源码安装与缓存刷新、完整 `kb.py` CLI 参数、JSON 输出契约、退出码、脱敏三配置文件、`.kb-pending.json` 断点恢复、自动沉淀（`auto_save`）、候选会话队列、自动采集、`delegate` 结果回流、确定性与语义体检细则，以及完整卸载说明。

## 本地源码安装与缓存刷新

如需从本地克隆安装或开发调试，将下方的 `/绝对路径/kb-plugin` 替换为本仓库绝对路径：

- **Claude Code**：
  ```bash
  claude plugin marketplace add /绝对路径/kb-plugin
  claude plugin install kb@kb-marketplace
  ```
  本地目录市场直接读取仓库内的 `plugins/kb`，改动后打开新会话即可生效。
- **Codex**：
  ```bash
  codex plugin marketplace add /绝对路径/kb-plugin
  codex plugin add kb@kb-marketplace
  ```
  安装时会把插件复制到缓存（`~/.codex/plugins/cache/kb-marketplace/kb/<版本>`），skill 文本读的是这份副本。改动 skill 后重新执行 `codex plugin add kb@kb-marketplace` 刷新缓存，再打开新会话（`codex plugin marketplace upgrade` 只刷新 Git 来源的市场，对本地目录市场无效）。
- **Antigravity（AGY）**：
  ```bash
  agy plugin install /绝对路径/kb-plugin/plugins/kb
  ```
  本地安装后会复制到 `~/.gemini/config/plugins/kb`（清单位于 `plugins/kb/.antigravity-plugin/plugin.json`）；改动 skill 后重新执行安装命令刷新（若使用目录软链则重开新会话生效）。

## 通用自检与知识库定位

从任何目录直接调用脚本时，把 `<plugin-root>` 替换为已安装的 `plugins/kb` 目录路径（或仓库内的 `plugins/kb`）：

```bash
python3 -B <plugin-root>/scripts/kb.py doctor
python3 -B <plugin-root>/scripts/kb.py doctor --json
```

- `doctor` 检查配置、知识库目录是否存在和可读取、Python 版本（≥ 3.9）是否满足要求，不进行知识操作。
- 仅检查本地 `blocklist.txt` 和 `aliases.json` 是否存在；缺失显示「提醒」（JSON 检查项为 `level: "warn"`），不影响整体 `ok` 或退出码，也不读取规则内容。
- 退出码：`0` 成功，`1` 自检发现问题，`2` 配置或用法错误。

### 配置知识库位置（`config set-vault`）

默认配置文件为 `~/.config/kb/config.json`，格式为：

```json
{
  "version": 1,
  "vault": "/绝对路径/知识库"
}
```

知识库必须是已存在的目录；脚本不创建知识库。先预览，确认路径和内容后再加 `--confirm` 写入：

```bash
python3 -B <plugin-root>/scripts/kb.py config set-vault /绝对路径/知识库
python3 -B <plugin-root>/scripts/kb.py config set-vault /绝对路径/知识库 --confirm
```

- 预览不会创建配置文件或其父目录，也不会覆盖已有配置。显式传入相对路径时，`set-vault` 会将其转换为绝对路径保存。
- `doctor` 只读取配置中的绝对路径，绝不按当前目录猜测知识库；配置缺失、无效或遇宿主沙箱权限受限（`PermissionError`）时，会报出配置文件路径、沙箱提示及修复命令。
- 测试或隔离可用环境变量 `KB_CONFIG` 覆盖配置文件位置：`export KB_CONFIG="/临时目录/kb-config.json"`。
- `--json` 模式只输出一个对象：`doctor` 固定字段为 `ok`、`config`、`vault`、`checks`、`error`；`set-vault` 固定字段为 `ok`、`config`、`content`、`written`、`error`（失败时 `error` 给出中文原因）。

### Git 身份要求

`save`、`compile` 和 `lint fix` 会在知识库里做本地提交，所以知识库所在目录必须能拿到 git 身份。如果全局设置了 `user.useConfigOnly = true` 且身份仅通过 `includeIf "gitdir:…"` 按目录引入，请把知识库放在被该规则覆盖的目录之下（例如 `~/projects/`）。放到其他目录时，写入会成功但提交会失败并报错 `Author identity unknown`（文件会保留，不会回滚）。

## 初始化与契约检查（`init` / `check`）

```bash
python3 -B <plugin-root>/scripts/kb.py init
python3 -B <plugin-root>/scripts/kb.py init --confirm
```

- 先运行预览并原样转述创建清单、跳过清单与是否执行 `git init`，明确同意后再执行 `--confirm`（另见 [setup-and-doctor.md](../plugins/kb/references/setup-and-doctor.md)）。
- `init` 只补缺失的文件与目录，绝不覆盖已有文件；仅在知识库尚未拥有独立 git 仓库时执行 `git init`。生成 `SCHEMA.md`、`index.md`、`log.md`、`inbox/`、`raw/`、`wiki/` 下五个类型目录与 `templates/` 中五种页面模板（日期取本机时区）。
- `init --json` 字段为 `ok`、`vault`、`create`、`skip`、`git_init`、`written`、`error`（目录项以 `/` 结尾）。退出码：`0` 成功，`2` 配置、用法或初始化错误。

只读契约校验：

```bash
python3 -B <plugin-root>/scripts/kb.py check
python3 -B <plugin-root>/scripts/kb.py check --json
python3 -B <plugin-root>/scripts/kb.py check wiki/pitfalls/example.md wiki/decisions
```

- 路径相对于配置的知识库根目录解析，不受当前目录影响；也可传入库内绝对路径。默认检查全库，指定路径时仅检查对应页面，但 `schema`、`index`、`log`、`immutable` 仍作全局检查。
- 退出码：`0` 无问题，`1` 发现契约问题，`2` 配置或用法错误。`--json` 标准输出固定为 `{ "ok": true, "findings": [] }`，每个问题含 `code`、`path`、`line`、`message`；配置/用法错误返回 `ok: false`、空 `findings` 并把中文原因写到 stderr。
- 正文使用相对 Markdown 链接，Obsidian 中关闭“使用 Wiki 链接”；旧结论整段放入 `outdated` 标注块，争议放入 `disputed` 块，块内同样校验证据。已提交的 `inbox/`、`raw/` 原文被改或删会报 `immutable`。`check` 不调用模型、不自动修复、不提交文件。

## 写入前脱敏（`redact` / `config init-redaction`）

```bash
python3 -B <plugin-root>/scripts/kb.py redact /临时目录/草稿.md
python3 -B <plugin-root>/scripts/kb.py redact /临时目录/草稿.md --json
cat /临时目录/草稿.md | python3 -B <plugin-root>/scripts/kb.py redact -
python3 -B <plugin-root>/scripts/kb.py redact /临时目录/草稿.md --apply-aliases
```

- `redact` 先按本地对照替换项目真名，再扫描密钥与凭证、IPv4、内网主机名、邮箱与本地黑名单（含代码块）。不做熵值检测；占位符、文档示例 IP 及 `example.com` / `example.org` / `example.net` 及其子域邮箱排除。
- 退出码：`0` 无问题，`1` 命中敏感内容或放行清单格式错误，`2` 配置、用法或读取错误。stdin 路径记为 `<stdin>`，库内文件使用知识库相对路径以匹配放行清单。
- `--json` 输出 `{ok, replaced, findings}`，每条含 `code: "redaction"`、`category`（`secret` / `network` / `email` / `blocklist`）、`path`、`line`、`column`、`masked`（行列从 1 开始，基于别名替换后文本）。
- `--apply-aliases` 与 `--json` 互斥：将替换后的安全文本写到 stdout，替换数写到 stderr；仍有命中时 stdout 为空、stderr 报打码报告并退出 `1`。

### 三个脱敏配置文件

| 文件 | 位置、格式与作用 |
|---|---|
| `blocklist.txt` | 默认 `~/.config/kb/blocklist.txt`，一行一词，忽略空行与 `#` 注释；不区分大小写按子串拦截公司/客户/品牌名；仅本地保存、不进库 |
| `aliases.json` | 默认 `~/.config/kb/aliases.json`，例如 `{"项目真名": "proj-example"}`；区分大小写字面替换、最长优先、不递归；格式错误退出 `2`，仅本地保存 |
| `redaction-allow.txt` | 位于知识库根目录并进 git，每行 `相对路径 SHA-256前16位十六进制 # 说明`（对命中完整片段 UTF-8 取 SHA-256 前 16 位）；只存哈希不存原文，仅匹配同路径同内容 |

- `blocklist.txt` 与 `aliases.json` 跟随 `KB_CONFIG` 所在目录；三者缺失均视为空；未配置知识库时也可运行 `redact`（不读库内放行清单）。
- 运行 `kb.py config init-redaction [--confirm] [--json]` 可生成缺失的本地规则空模板（文件权限 `0600`、目录 `0700`，已有文件及符号链接跳过）。
- `kb check` 已注册 `redaction` 检查 `inbox/`、`raw/`、`wiki/`、`index.md`、`log.md`（扫原文不做别名替换；模板与 `SCHEMA.md` 不在扫描范围）。

## 保存一条经验与提交恢复（`save` / `commit-pending`）

标准流程：**草稿目录 → `save preview` → 用户明确确认 → `save apply --confirm <指纹>`**。草稿目录须位于知识库之外、结构镜像库内相对路径：必须恰好包含 1 个 `inbox/` 新文件，另可含 `wiki/` 新建或修改文件、`index.md`、`log.md`；禁止改已有 `inbox`、写 `raw`、符号链接、越界或 `..` 路径及删除文件。

```bash
python3 -B <plugin-root>/scripts/kb.py save preview /临时目录/kb-save-草稿
python3 -B <plugin-root>/scripts/kb.py save apply /临时目录/kb-save-草稿 --confirm <指纹>
```

- `preview` 先替换 `aliases.json` 代号并脱敏，再在保留 git 历史的临时副本上执行全量校验，输出新增/修改文件、unified diff、替换数与 16 位指纹；`apply` 复验指纹（HEAD、工作区状态、草稿原文或替换结果变化均失效）后原子替换、仅暂存本次文件并本地提交 `save: <标题>`（不 push）。
- `--json`：`preview` 为 `{ok, fingerprint, created, modified, diff, replaced_aliases, findings}`；`apply` 为 `{ok, commit, created, modified, findings}`。退出码：`0` 成功，`1` 校验/脱敏/写入/提交失败，`2` 用法或配置错误，`3` 指纹不匹配（脏工作区拒绝为 `1`）。

### 显式门禁自动沉淀（`config set-auto-save` / `save auto`）

```bash
python3 -B <plugin-root>/scripts/kb.py config set-auto-save --enabled true --confirm [--json]
python3 -B <plugin-root>/scripts/kb.py save auto /临时目录/kb-save-草稿 [--json]
```

- 默认 `auto_save: false`，未开启时 `save auto` 返回 `mode: "disabled"`、退出码 `2` 且不写入不暂存。
- 开启后依次执行五道硬门禁（`auto_saved: true` 在门禁 1 之前注入，以一并经过脱敏与契约校验）：脱敏命中硬拒绝（`exit 1`，绝不暂存）→ 脏工作区或存在 `.kb-pending.json` 静默暂存至 `${KB_STATE_DIR:-~/.local/state/kb}/staged-drafts/`（`mode: "staged"`，`exit 0`）→ 临时克隆全量契约校验失败硬拒绝（`exit 1`）→ 修改已有非 `project` `wiki/` 页或新建 `superseded` 页静默暂存 → 提交前 `vault_lock` 内状态未变化则原子写入并提交 `auto-save: <标题>`。
- `--json` 输出 `{ok, mode, commit, created, modified, replaced_aliases, staged_id, staged_dir, reasons, findings}`。

### 提交失败恢复（`commit-pending`）

`save apply`、`compile apply` 或 `lint fix apply` 已写入文件但 `git add` / 提交失败时，保留文件与暂存状态并在库根生成 `.kb-pending.json`。有该记录时所有写入 `preview` / `apply` 会拒绝，须先运行：

```bash
python3 -B <plugin-root>/scripts/kb.py commit-pending
python3 -B <plugin-root>/scripts/kb.py commit-pending --json
```

在 Codex 沙箱内因 `.git` 不可写失败时，切勿手动执行 `git add`/`git commit`，将错误提示中的 `commit-pending` 命令交由用户在终端或高权限会话运行。退出码：`0` 提交成功，`1` 内容/工作区核对或检查失败，`2` 无待提交记录、记录损坏或用法错误。JSON 输出 `{ok, commit, files, findings, error}`。

## 批量编译、候选队列与自动采集（`compile` / `candidates` / `capture`）

### 候选队列（`candidates`）

默认队列位于 `~/.local/state/kb/candidates.jsonl`（可用 `KB_STATE_DIR` 覆盖父目录，不进知识库 git），每行一个 JSON 对象：

```json
{"id":"0123456789ab","session_id":"会话标识","transcript_path":"/绝对路径/会话.jsonl","cwd":"/绝对路径/项目","reason":"包含待整理经验","ended_at":"2026-11-19T16:00:00+08:00","status":"pending"}
```

- `id` 为 `session_id` SHA-256 前 12 位；状态取 `pending`、`compiled`、`dropped`、`expired`；超 25 天标为“即将过期”（恰好 25 天不标），会话文件不存在时自动写回 `expired`。

```bash
python3 -B <plugin-root>/scripts/kb.py candidates add --session-id <会话ID> --transcript /绝对路径/会话.jsonl --cwd /绝对路径/项目 --reason "待整理的经验"
python3 -B <plugin-root>/scripts/kb.py candidates list --json
python3 -B <plugin-root>/scripts/kb.py candidates show <候选ID> --max-chars 40000
python3 -B <plugin-root>/scripts/kb.py candidates mark <候选ID> --status compiled|dropped
```

- `show` 支持 Claude Code JSONL 与 `delegate` 快照：保留非 meta、非子代理的用户与助手文本，移除系统注入块并经过内置规则及 `blocklist.txt` 打码，超 40000 字保留结尾。退出码：`0` 成功，`1` 业务失败，`2` 用法或配置错误。

### 批量编译（`compile`）

```bash
python3 -B <plugin-root>/scripts/kb.py compile preview /临时目录/编译草稿 --json
python3 -B <plugin-root>/scripts/kb.py compile apply /临时目录/编译草稿 --confirm <指纹> --json
```

分三步两次决定（清单挑选 → 批量预览 → 逐条独立 `compile: <标题>` 事务提交）：积压项草稿允许 0 个新 `inbox/`（wiki 的 `raw` 指回已有积压文件），候选会话新建 1 个 `inbox/` 摘录（2 个及以上拒绝；0 个且无 wiki 改动拒绝）。前一项提交改变 HEAD 后，后续项需重新预览核对指纹。

### 会话结束自动记候选（`SessionEnd` & `capture`）

`capture status` 的文本和 JSON（`notice`）都说明采集范围。**`session_capture` 和 `delegate_capture` 相互独立，默认都开启。** 采集不调模型、不联网、不写入知识库。正式入库默认须预览确认。`auto_save` 默认关闭，显式开启后低风险新增页仍须通过上述五道门禁。

- 普通会话自动采集仅支持 Claude Code（`claude -p` 与 `/clear` 已实测）。本机队列只记会话指针（会话 ID、记录路径、工作目录与结束原因），不记录对话内容。默认 `capture_min_user_messages: 2`（只计用户文字，排除 meta 和子代理消息，达阈值即止读）。
- `kb.py config set-capture --enabled false --confirm` 只关闭普通会话采集。`capture_ignore_dirs: []` 按完整路径分量匹配，只适用于普通会话。关闭普通会话采集、命中排除目录或没有可用会话记录时，若宿主调用了 hook，仍可能扫描 Delegate。例如收到 Codex 的 `transcript_path: null` 事件时会跳过普通会话，随后仍检查 `delegate_capture`。
- hook 始终静默退出 `0`（超时 5 秒），异常写 `${KB_STATE_DIR:-~/.local/state/kb}/capture.log`（超 1MB 自动截半）。

```bash
python3 -B <plugin-root>/scripts/kb.py capture status [--json]
python3 -B <plugin-root>/scripts/kb.py config set-capture --enabled true --min-user-messages 3 --ignore-dir /项目/排除目录 --confirm
```

### Delegate 原结果与本机候选快照

- `SessionEnd` hook 和手动 `scan-delegate` 都受 `delegate_capture` 控制。KB **只读**扫描 `${KB_DELEGATE_DIR:-${TMPDIR:-/tmp}/delegate}` 中的公开结果，排除 `review`。仅收集 `schema: 1`、`kind` 为 `run`/`resume`/`continue`、状态为 `done`/`failed`/`timeout`/`unmarked`/`unreaped`/`empty` 的结果。同一 `chainRoot` 取最后结束的 run。答复短于 `delegate_min_answer_bytes`（默认 200 字节，设为 `0` 取消短答复过滤）且命令全成功则跳过。
- KB 在 `${KB_STATE_DIR:-~/.local/state/kb}/delegate/<runId>.json` **另存本机候选快照**，以 `source: delegate` 入队。快照可含答复（最多 20000 字）、失败命令（每条最多 300 字）及仓库、变更文件、执行状态等元数据。
- 在 `config.json` 设置 `"delegate_capture": false` 可停止后续扫描。关闭采集或将 Delegate 队列候选标为 `compiled` 或 `dropped` 都不会删除历史快照。

```bash
python3 -B <plugin-root>/scripts/kb.py candidates scan-delegate [--json]
```

## 检索与体检细则（`ask` / `lint`）

### 只读检索（`ask search`）

```bash
python3 -B <plugin-root>/scripts/kb.py ask search 缓存 cache 插件 --json
python3 -B <plugin-root>/scripts/kb.py ask search 派活 成本 --limit 5
```

- 在 `wiki/` 正文与代码块内作大小写不敏感字面匹配（多词任一命中）；标明 `current` / `outdated` / `disputed`（`status: superseded` 整页标 `outdated` 并附取代页路径）；标题与 `index.md` 加权，纯 `outdated` 排后；默认最多返回 10 页、每页 20 行。
- 退出码：`0` 有命中，`1` 无命中（`--json` 仍返回合法 JSON），`2` 配置或用法错误。对外契约见 [interface.json](../plugins/kb/interface.json)（1.0）与 [interface.md](../plugins/kb/references/interface.md)。

### 确定性体检与安全修复（`lint` / `lint fix`）

```bash
python3 -B <plugin-root>/scripts/kb.py lint [--json] [--stale-days 180]
python3 -B <plugin-root>/scripts/kb.py lint fix preview --json
python3 -B <plugin-root>/scripts/kb.py lint fix apply --confirm <指纹> --json
```

- 按「导航断裂 → 内容可信度 → 格式 → 维护提示」输出，报告仅打印终端；维护提示含孤儿页（`project` 页除外）、超 `--stale-days`（默认 180 天，恰好 180 天不报）的 `current` 页、未被引用的 `inbox/` 积压，及规模指标（`wiki` > 300 页或 `index.md` > 40960 字节时提示；`ask_average_reads` 如实显示暂无数据）。
- `lint fix` 仅生成三类草稿：① `wiki` 未进 `index` 时补 `- [title](wiki/目录/文件.md) — （待补摘要） · updated`；② 删去 `index` 断链行；③ 唯一同名 `wiki` 目标修复库内断链。仅改 `index.md`、`log.md` 与已有 `wiki/` 页，确认后原子写入并提交 `lint: 安全修复 N 处`。退出码：`lint` 为 `0` / `1` / `2`；`lint fix` 为 `0` / `1` / `2` / `3`。

### 语义体检（可选：`semantic-pack` / `semantic-verify`）

```bash
python3 -B <plugin-root>/scripts/kb.py lint semantic-pack [--today YYYY-MM-DD]
python3 -B <plugin-root>/scripts/kb.py lint semantic-verify /临时目录/findings.json --json
```

- `semantic-pack` 提取每页最多 4000 字现行正文、元数据、链接与 4 类线索（总量 ≤ 60000 字节，优先保留 `updated` 较旧页，矛盾候选最多 30 对）。
- 模型按 `{"version": 1, "findings": [{"category": "contradiction|stale|missing-page|promote", "pages": [...], "quotes": [{"page": "...", "text": "..."}], "reason": "...", "action": "..."}]}` 输出后，`semantic-verify`（支持 `-` 从 stdin 读）核验引文是否逐字出现在对应 `wiki` 现行结论区并对全部内容脱敏打码。只出报告，不修改知识库、不写 `log.md`。退出码：`0` 全部通过，`1` 有剔除项，`2` 格式/配置/用法错误。

## 卸载

```bash
# Claude Code
claude plugin uninstall kb@kb-marketplace
claude plugin marketplace remove kb-marketplace

# Codex
codex plugin remove kb@kb-marketplace
codex plugin marketplace remove kb-marketplace

# Antigravity (AGY)
agy plugin uninstall kb
```

卸载后打开新会话。卸载插件**不会删除知识库与 `~/.config/kb/config.json`**（或 `KB_CONFIG` 指定文件）；不再使用时可自行清理。
