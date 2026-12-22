# ADR-003: 默认人工确认，仅显式开启 `auto_save` 允许硬门禁直写与静默草稿箱

## Status
Accepted

## Date
2026-12-20

## Context
日常工作中每次沉淀一条低风险新坑都要求人工预览确认一次，有时会产生交互中断摩擦；但如果默认放开自动写入 `wiki/`，又可能引入敏感信息泄漏、覆盖已有结论或与并发会话冲突的风险。

## Decision
1. **默认保守**：`config.json` 中 `auto_save` 默认为 `false`；未经显式开启（`kb.py config set-auto-save --enabled true --confirm`），`kb.py save auto` 一律拒绝（`mode: disabled`，退出码 `2`）。
2. **五道硬门禁**：开启后 `save auto` 依次校验：① 脱敏命中硬拒绝（**绝不落入草稿箱**）；② 工作区干净且无 `.kb-pending.json`（否则静默暂存）；③ 临时克隆全量契约校验通过（失败硬拒绝）；④ 低风险边界（修改已有非 `project` `wiki/` 页或新建 `superseded` 页一律静默暂存）；⑤ 提交前外置 `vault_lock` 内 HEAD 与状态未漂移（变化则静默暂存）。
3. **可追溯与抽检**：直写的新 `wiki/` 页强制注入 `auto_saved: true`（禁止显式设为 `false`），供 `lint` 提示人工抽检；外置草稿箱位于 `${KB_STATE_DIR}/staged-drafts/`。

## Alternatives Considered

### 默认开启自动直写，仅做简单正则拦截
- 优点：零交互摩擦。
- 缺点：易把未审阅的错误结论或敏感信息直接写进正式 Wiki，破坏“入库严格”的铁律。
- 否决原因：安全与可信度风险过高。

### 完全禁止自动直写
- 优点：绝对保守。
- 缺点：对已经过严格脱敏和契约校验的纯新增坑点仍强制打断用户心流。
- 否决原因：通过 opt-in + 五道硬门禁 + `auto_saved: true` 可兼顾效率与安全。

## Consequences
- 未主动开启 `auto_save` 的用户完全不受影响，维持 100% 两段确认。
- 开启后低风险新增经验零打断落库，高风险改动静默进入草稿箱待 `/kb:compile` 集中审阅。
