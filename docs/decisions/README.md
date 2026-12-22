# 架构决策记录（ADR）索引

本目录记录 `kb-plugin` 中难以逆转的关键架构取舍与备选方案。

## 状态说明

- `Proposed`：提案待确认
- `Accepted`：已拍板生效
- `Superseded by ADR-XXX`：已被新决策取代（旧记录保留作历史追溯，严禁删除）
- `Deprecated`：已废弃

## 决策清单

| 编号 | 标题 | 状态 | 日期 |
|---|---|---|---|
| [ADR-001](./ADR-001-separate-vault-and-plugin-repos.md) | 数据与插件源码双仓物理隔离，敏感规则永不入库 | Accepted | 2026-11-19 |
| [ADR-002](./ADR-002-preview-fingerprint-and-atomic-writer.md) | 临时克隆叠加校验、16 位预览指纹与 `.kb-pending.json` 降级 | Accepted | 2026-11-19 |
| [ADR-003](./ADR-003-explicit-auto-save-gate-and-draftbox.md) | 默认人工确认，仅显式开启 `auto_save` 允许硬门禁直写与静默草稿箱 | Accepted | 2026-12-20 |
