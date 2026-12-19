---
name: save
description: 从当前会话提炼一条已验证经验或技术决策，经脱敏预览与用户确认后写入 kb 知识库（"/kb:save" / "存进 kb" / "记下这个坑"）。不保存网页，不批处理 inbox。
---

# 把这条经验存进 kb

**三条硬约束（先于一切）：**
1. **只写草稿，严禁直接改库**：写入一律经 `kb.py save apply`（或显式开启 `auto_save` 后的 `kb.py save auto`）。
2. **默认未获本轮预览明确同意绝不 apply**；仅当本机配置 `auto_save: true` 且走自动化回流时才可调用 `kb.py save auto "$DRAFT" --json`（五道硬门禁：低风险新增页直写并标 `auto_saved: true`，超边界静默暂存草稿箱，永不 push）。
3. **脱敏命中不绕过**：改写抽象描述重 preview；误报由用户自行加入 `redaction-allow.txt`。

## 执行步骤
1. **定位与选条**：按需读 `references/locate-plugin-root.md` 取得 `$ROOT`，在同 shell 跑 `python3 -B "$ROOT/scripts/kb.py" doctor --json` 取 `$VAULT`；从会话提取 1 条已验证经验（多条让用户挑一；未验证须标注；已被覆盖则按“没有新内容”记 inbox/log）。
2. **读规范、检索与写草稿**：读 `$VAULT/SCHEMA.md` 与 `index.md`；**详细检索与模板规范见 `references/save-guide.md`**（首次撰写请按需读取）。在 `$DRAFT`（`mktemp -d`）写齐 inbox 摘录（`host` 限 `claude-code`/`codex`/`agy`/`unknown`）、wiki、互链、index 与 log。
3. **预览并等确认**：
   ```bash
   python3 -B "$ROOT/scripts/kb.py" save preview "$DRAFT"
   ```
   退出码 `1` 自修格式、`2` 报错停下；通过后给出处置与理由、文件列表、完整 diff、互链、代号替换数与**预览指纹**，问用户确认。
4. **写入与汇报**：获明确同意后执行：
   ```bash
   python3 -B "$ROOT/scripts/kb.py" save apply "$DRAFT" --confirm <指纹>
   ```
   - `3` 回到预览；若报“文件已写入但提交失败”或“有待提交记录”，原样把 `commit-pending` 命令转告用户执行（**严禁自跑 git add/commit**）。成功后汇报提交号并清理临时 `$DRAFT`（不 push）。
5. **自动沉淀模式（仅本机 `auto_save: true` 时）**：
   - 运行 `python3 -B "$ROOT/scripts/kb.py" save auto "$DRAFT" --json`（勿顺手改其他非 `project` 既有 `wiki/` 页以便走低风险直写）。
   - `saved`（exit `0`）报提交号并删 `$DRAFT`；`staged`（exit `0`）报 `staged_id` 与原因（已静默暂存供后续 `/kb:compile`）；`rejected`（exit `1`）脱敏或契约未过，未写库亦未暂存；`disabled`（exit `2`）退回步骤 3 预览确认。
