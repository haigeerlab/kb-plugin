# `kb:save` 详细草稿与模板规范

## 1. 检索已有知识（判"新建"之前必做）

1. 在 `$VAULT/index.md` 里找相关条目。
2. 用关键词（带同义词与中英文术语）全文搜索 `$VAULT/wiki`：
   ```bash
   rg -n -i -e '关键词1' -e 'keyword2' -e '同义词' "$VAULT/wiki"
   ```
3. 完整阅读命中的候选页面，并顺带列出最多 3 篇主题真正相关的页面（第 4 步互链用）。仅 index 和全文搜索均未找到同主题页面时才判"新建"。

## 2. 选处置与类型

| 处置 | 条件 | 怎么写 |
|---|---|---|
| 新建 | 没有同一核心结论的页面 | 按 `$VAULT/templates/<类型>.md` 复制模板，填全必备章节 |
| 并入 | 已有页面讲同一核心结论，本次补充新事实/版本/场景 | 复制原页进草稿并补充：`raw` 追加新 inbox 路径，刷新 `updated` |
| 冲突 | 新经验推翻已有结论 | 旧结论整段移进 `> [!outdated] YYYY-MM-DD → [现行结论标题](#锚点)`，新结论写正文；难定论时用 `> [!disputed]` |
| 没有新内容 | 知识库已完整覆盖 | 只写 inbox 条目与 log，不改 wiki 与 index |

类型：`pitfall`（坑：症状/原因/解法）、`decision`（决策：背景/选项/决定/理由/后果）、`pattern`（可复用做法）、`tech`（技术主题）、`project`（项目枢纽页）；拿不准优先 `pitfall` 或 `decision`。

## 3. 写草稿（`$DRAFT` 结构与知识库一一对应）

```bash
DRAFT="$(mktemp -d "${TMPDIR:-/tmp}/kb-save-XXXXXX")"
```

- **inbox 条目**（恰好 1 个新文件）：`$DRAFT/inbox/YYYY-MM-DD-<英文-kebab-slug>.md`：
  ```markdown
  ---
  captured: YYYY-MM-DD
  source: session
  host: claude-code
  title: 一句话中文标题
  project: proj-xxx
  ---
  ## 背景
  ## 过程与证据
  ## 结论
  ```
  - `host` 仅允许 `claude-code` / `codex` / `agy` / `unknown`；无项目代号删掉 `project` 行；frontmatter 不写行内注释。
  - 页面引用的每个数字、日期、版本号、引用必须在此**逐字**出现，否则 preview 报 `evidence`。严禁写入客户名、真实域名/内网地址、密钥或业务数据。
- **wiki 页面**：`raw` 列本次 inbox 路径（不删原有），刷新 `created`/`updated`；一律用相对路径 Markdown 链接（不用 `[[...]]`）；若 `wiki/projects/` 有对应项目枢纽页，一并更新其链接进草稿。
- **互链**：本页与相关页互加 `## 相关`（`- [标题](../<目录>/<文件>.md) — 一句话原因`），相关页除 `## 相关` 与 `updated` 外一字不改；无相关页面时不写此节并在汇报说明。
- **index.md**：复制 `$VAULT/index.md` 进草稿，在对应类型一节增补 `- [标题](wiki/<目录>/<文件>.md) — 一句话摘要 · YYYY-MM-DD`。
- **log.md**：复制 `$VAULT/log.md` 进草稿，末尾追加 `## [YYYY-MM-DD] save | 标题` 与处置说明（"没有新内容"时必须写出本次 inbox 路径）。

## 4. 自动沉淀（`save auto`，需本机显式开启 `auto_save: true`）

- 仅当 `~/.config/kb/config.json` 中 `auto_save: true`（默认 `false`）时生效，由 `kb.py config set-auto-save --enabled true --confirm` 开启。
- **低风险直写**：新建 `inbox/` + 新建 `wiki/` 页（自动写入 `auto_saved: true`，供 `kb.py lint` 抽检确认）+ 可选更新 `wiki/projects/` 枢纽页、`index.md`、`log.md`；本地 `auto-save:` 提交，永不 push。
- **硬拒绝（exit `1`）**：脱敏命中或契约校验失败时直接拒绝，**绝不写入草稿箱**。
- **静默暂存（exit `0`，`mode: "staged"`）**：修改已有非 `project` `wiki/` 页、新建 `status: superseded` 页、或工作区有未提交改动/待提交记录时，将已替换代号且过脱敏的草稿静默存入 `KB_STATE_DIR/staged-drafts/`，供 `/kb:compile` 后续批审。
