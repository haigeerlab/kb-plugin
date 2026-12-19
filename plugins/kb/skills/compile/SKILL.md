---
name: compile
description: 仅用于个人 kb 知识库整理（非代码编译）：批量整理 kb 积压（inbox 未进 wiki 条目、候选会话与 delegate 结果），先出清单让用户挑选，再预览并逐条确认写入（"/kb:compile" / "整理 kb inbox"）。
---

# 批量整理 kb 积压

**四条硬约束：**
1. **两次由用户拍板**：先挑清单（编译/丢弃），再确认预览写入；均须等明确回复。
2. **只写草稿**：写入一律经 `kb.py compile apply`。
3. **会话只读打码快照**：只经 `candidates show` 读，不直接打开原会话文件或还原打码。
4. **每项独立写入，失败即停**（已写项不回退）。

## 执行步骤
1. **定位**：按需读 `references/locate-plugin-root.md` 得 `$ROOT`，跑 `python3 -B "$ROOT/scripts/kb.py" doctor --json` 得 `$VAULT`（并读 `SCHEMA.md` / `index.md`）。
2. **列清单（第 1 次决定）**：按需读 `references/compile-guide.md`；跑 `candidates list --json`（前置 `candidates scan-delegate` 兜底，含 `inbox`、会话、`delegate` 与 `staged` 暂存草稿）并逐项核对，给出编号、来源、摘要与建议（编译/丢弃/先留着），等用户挑选。
3. **写草稿与首项预览（第 2 次决定）**：按 `references/compile-guide.md` 写各独立 `$DRAFT`，对第一项跑：
   ```bash
   python3 -B "$ROOT/scripts/kb.py" compile preview "$DRAFT"
   ```
   一次展示所有草稿处置、文件与完整内容/diff 及首项指纹，请用户确认写入范围。
4. **逐条写入与收尾**：对选定项依次（第二项起基于最新 `index`/`log` 重新 preview）执行 `compile apply "$DRAFT" --confirm <指纹>`，并将已处理/丢弃候选 `candidates mark <id> --status compiled|dropped`。遇 `commit-pending` 原样交给用户。全部完成后清理草稿并跑 `kb.py lint` 核对（不 push）。
