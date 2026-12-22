# ADR-001: 数据与插件源码双仓物理隔离，敏感规则永不入库

## Status
Accepted

## Date
2026-11-19

## Context
`kb` 插件源码需要公开托管并支持多宿主（Claude Code、Codex、AGY）安装和缓存更新；而用户的个人经验知识库（Vault）可能包含项目代号、排错细节与长期积累的历史决策，必须保持私有且绝不被插件升级或缓存清理覆盖。

## Decision
1. **双仓隔离**：插件源码仓（`haigeerlab/kb-plugin`）与用户知识库（独立私有 Git 仓 Vault）彻底分离；卸载或重装插件绝不触碰 Vault 目录。
2. **显式配置，绝不猜测**：Vault 路径仅通过 `~/.config/kb/config.json`（或 `KB_CONFIG`）显式配置，禁止按当前工作目录（`cwd`）自动发现或猜库。
3. **敏感词表本地化**：`blocklist.txt` 与 `aliases.json` 仅存本机配置目录（`0600`），绝不进入 Vault Git；库内 `redaction-allow.txt` 仅存路径与命中片段 UTF-8 的 SHA-256 前 16 位哈希。

## Alternatives Considered

### 将知识库放在插件目录内部
- 优点：少一步 `config set-vault` 配置。
- 缺点：Codex/AGY 安装会复制插件到缓存目录，升级插件会导致数据丢失或公开仓隐私泄漏。
- 否决原因：不可接受的数据安全与丢失风险。

### 根据当前项目目录自动建库
- 优点：免全局配置。
- 缺点：失去“跨项目共用一个经验库”的核心价值，且容易误污染业务仓。
- 否决原因：违背产品定位。

## Consequences
- 公开插件仓与所有单测可 100% 使用虚构 fixture 并通过 `KB_CONFIG`/`KB_STATE_DIR`/`KB_DELEGATE_DIR` 完全隔离。
- 代价是首次使用必须显式执行一次 `config set-vault` 与 `init --confirm`。
