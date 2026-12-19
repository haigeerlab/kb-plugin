# kb-plugin 仓库自治约束（CONSTRAINTS）

## 硬红线（MUST NOT）

- 公开仓严禁提交真实本机路径、用户名或明文密钥；所有测试与校验只用虚构 fixture 并以临时 `KB_CONFIG` / `KB_STATE_DIR` / `KB_DELEGATE_DIR` 隔离，绝不读写真实知识库。
- 知识库写入前必须经过 `redaction.py` 脱敏检测，命中密钥或本地黑名单即拒绝写入（默认须经用户预览确认；仅当本机显式开启 `auto_save: true` 时允许低风险新增页经硬门禁直写并打 `auto_saved: true`，超边界静默暂存草稿箱，脱敏零容忍不变）。
- 消费 `delegate` 结果文件严格只读，绝不修改 `delegate` 运行态或写入其目录。
- `SessionEnd` 仅静默记录候选会话指针（路径与项目名），严禁复制或上传对话全文。
- 发版流程已收敛至 `autopilot` `plugin_driver`，严禁回流已退场的旧版 `scripts/autopilot_release.py` 或 `.github/autopr/interface.yml`。
- 严禁直推 `main`，改动 `.github/`、版本清单、`redaction.py`、检查脚本或 `scripts/validate.sh` 等 T4 路径禁止自动合并，须人工确认。

## 预算与权衡线（PREFER）

- 仅使用 Python 3.9+ 标准库零依赖并保持 macOS Bash 3.2 兼容，对其他插件仅保持可选只读依赖。
- 常驻暴露 Skill 严格控制在 <= 4 个（`ask` / `compile` / `lint` / `save`），描述须显式区分个人知识库与代码 lint/compile 以防误触发。
- 三宿主清单（Claude / Codex / AGY）与 `plugins/kb/interface.json` 保持版本与字段对称一致。
- 维持单一 `spec/CAPABILITY-MAP.md` 与 `kb.py` 入口演进，合并前通过 `bash scripts/validate.sh` 全量校验。
- 本文件严格 <= 15 条且 <= 40 行；可机械化进仓内检查器的条目落地后立刻出栈，满额强制一进一出。
