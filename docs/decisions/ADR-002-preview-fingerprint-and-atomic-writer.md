# ADR-002: 临时克隆叠加校验、16 位预览指纹与 `.kb-pending.json` 降级

## Status
Accepted

## Date
2026-11-19

## Context
直接让 AI 模型改写知识库文件并执行 `git commit` 有三大风险：① 写入中途违反契约或漏脱敏，污染真实 Vault；② 预览到确认之间工作区或草稿被改动，导致“批准的不是写入的”；③ 在 Codex 可写沙箱下 `.git` 目录不可写，导致写入后提交中断、状态不一致。

## Decision
1. **统一写入出口（`kblib/writer.py`）**：所有修改 Vault 的操作（`save`、`compile`、`lint fix`）必须先在保留 Git 历史的临时克隆上叠加执行全量 `check` 与脱敏扫描（`overlay_check`），失败则零写入。
2. **16 位预览指纹**：`preview` 输出绑定初始 HEAD、工作区状态、草稿原文与别名替换结果的 16 位指纹；`apply --confirm` 复验不一致时直接返退出码 `3`。
3. **提交降级恢复（`.kb-pending.json`）**：原子写入后若 `git add/commit` 失败，保留文件并在库根写入 `.kb-pending.json`；存在该文件时阻塞一切新写入，直至用户在高权限环境运行 `kb.py commit-pending` 收尾。

## Alternatives Considered

### 允许模型直接编辑 Vault 并自行跑 `git commit`
- 优点：少一层封装脚本。
- 缺点：无法保证逐字出处校验、脱敏检查和并发安全，沙箱下更容易出现半提交或脏状态。
- 否决原因：可靠性和安全性不达标。

### 提交失败时自动回滚已写文件
- 优点：保持工作区干净。
- 缺点：会丢失用户已经确认的辛苦提炼结果，且在沙箱下回滚本身也可能失败。
- 否决原因：保留已确认文件并记录断点状态（`commit-pending`）更安全可恢复。

## Consequences
- 任何写入都严格经过脱敏、契约校验与指纹核对，绝不产生未校验的提交。
- 在受限沙箱环境下多一步 `commit-pending`，换取零数据丢失和明确的可恢复路径。
