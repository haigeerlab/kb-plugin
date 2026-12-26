# 变更记录

格式参照 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)。

## [未发版]

## [0.1.7] - 2026-12-27

### 修复
- `capture status` 和使用手册说明普通会话与 Delegate 独立采集的范围、各自的关闭方式和本机快照保留规则（#53）。采集默认值和入库流程保持不变。

### 变更
- 此版本包含此前合入的架构检查配置、文档整理与工作流引用更新（#48、#49、#50、#52）。

## [0.1.6] - 2026-12-20

### 新增
- 支持显式配置开启 `kb` 自动沉淀硬门禁直写（`kb config set-auto-save`、`kb save auto`）与静默草稿箱，并新增 `vault_lock` 写锁与 `kb lint` `auto-saved` 抽检提示（`#45`）。

### 变更
- 将 `.github/workflows/` 中的 `autopilot-hub` 工作流钉刺升级至 `6cf70d2` 并切 `t4-guard` 为 `statuses: write`（`#46`）。

## [0.1.5] - 2026-12-18

### 新增
- 新增增量代码品味防膨胀检查器与测试体量显影（`#41`）。

### 变更
- 瘦身中英文 README、下沉 CLI 参考与贡献指南并清理本机路径（`#40`）。
- 将 `.github/workflows/` 中的 `autopilot-hub` 工作流钉刺升级至 `bc9a489`（`#42`）。

### 修复
- 区分知识库配置与目录读取的权限/沙箱受限报错，提示放行沙箱或设置 `KB_CONFIG` 环境变量（`#43`）。

## [0.1.4] - 2026-12-16

### 新增
- 为 `inbox` 契约、`kb check` 与保存引导补齐 `host: agy` 枚举支持（`#37`）。
- 新增仓库根目录自治约束文件 `CONSTRAINTS.md`（`#38`）。

### 修复
- 在 `kb lint` 与 `compile` 技能描述中显式区分个人知识库体检/整理与代码检查/编译，防止 AGY 误触发（`#35`）。
- 修复 `delegate_lessons` 与 `set_vault` 边界暗坑并同步 `v0.1.3` 中英文文档（`#36`）。

## [0.1.3] - 2026-12-15

### 变更
- 精简常驻 Skill 体积至 4 个核心 Skill（`ask`、`compile`、`lint`、`save`）并将模板与运维指南下沉至 `references/`（`#32`）。
- 升钉 `.github/workflows/` 引用的 `autopilot-hub` 至 `6670ce8`（`#33`）。

## [0.1.2] - 2026-12-13

### 变更
- 接入 autopilot v2 治理配置（`.github/autopilot.yml`，迁移模式）与 `t4-guard` 防自放权护栏，启用 `CI rules` 强校验（`#26`、`#27`）。

## [0.1.1] - 2026-12-10

### 新增
- 接入 autopilot 自动合并与 `plugin-solo` 单人发版入口（`#20`），精简 `AGENTS.md` / `CLAUDE.md`（`#21`）并添加 `scripts/check-shared-sections.py` 共享段校验（`#22`）。
- 为 `scripts/validate.sh` 按测试文件并行化，并新增 `ubuntu-24.04`（Python 3.9 & 3.13）及 `ruff` / `ShellCheck` / `bash32` CI 门禁（`#23`、`#24`）。

### 修复
- 收敛 6 个技能中的插件根目录定位片段至 `references/locate-plugin-root.md`，消除重复脚本（`#22`）。
- 为 `candidates.py` 与 `delegate_lessons.py` 增加 `fcntl.flock` 并发锁，对齐 4 份 manifest 与 README 对 Antigravity（AGY）支持的描述（`#23`）。
- 净修 `markdown.py` 与 `save.py` 静态检查问题并保留测试故障注入兼容（`#24`）。

## [0.1.0] - 2026-12-08

### 新增
- 新增第一版 Antigravity（AGY）原生插件支持（`#17`）：新增 `plugins/kb/.antigravity-plugin/plugin.json`，在 `locate-plugin-root.md` 与 6 个技能中增加 AGY 会话 `agy plugin list` 优先定位及 `${PLUGIN_ROOT}/scripts/kb.py` 存在性校验，在 `save` 中补充 `host: unknown` 标注并同步中英文 README。
- 新增 `config init-redaction`：预览并经用户确认后创建缺失的本地脱敏规则空模板，保留已有文件与符号链接；doctor 对缺失规则文件显示提醒，不影响整体通过状态，也不读取规则内容。
- 按《插件开发规范》v1.1 补齐仓库规范：MIT 许可证、统一检查入口 `scripts/validate.sh`、CI（Python 3.9 与 3.14，主干必过）、本机路径检查、风险分级配置 `.github/autopr/risk-tiers.yml`。
- 接入 autopilot：准入与降级调用；项目接管档位为 `plan`（只把 Plan 批准交给 Codex，Spec、合并、发布仍由人来）。
- 文档：英文 README、SECURITY、AGENTS.md。

### 变更
- 按规范 v1.7.3 的 C2 改写快检查：`scripts/validate.sh --quick` 由 `scripts/select_tests.py` 按本分支改动挑测试，对应不上时退回全量；全量逐个文件跑，最后列出最慢的测试文件。

### 修复
- Codex 触发的 SessionEnd（`transcript_path` 为 null，且带 `hook_event_name: SessionEnd` 和字符串 `session_id`）安静跳过，不记日志、不进候选队列；真正采集 Codex 会话不在本次范围。

### 核心能力（0.1.0 首发基线）
- 插件外壳：Claude Code 与 Codex 双宿主，知识库位置配置与 `/kb:doctor` 自检。
- 知识库契约：`/kb:init` 初始化骨架，`kb check` 校验 13 类问题（出处逐字校验、index 与 log 一致性、断链、不可改原文等）。
- 写入前脱敏：密钥与凭证、网络地址、邮箱、本地黑名单，项目代号替换，放行清单。
- `/kb:save`：草稿、预览、指纹确认后写入并本地提交；提交失败时可用 `commit-pending` 恢复。
- `/kb:ask`：只读检索并附出处，区分现行、过时与争议结论；对外发布检索契约 `interface.json` 1.0。
- `/kb:lint`：确定性体检与三类安全修复；可选的语义体检（疑似矛盾、疑似过期、缺页概念、建议升级为规则），引文逐字核对。
- `/kb:compile`：批量整理 inbox 积压、候选会话与 Codex 执行结果。
- SessionEnd hook：会话结束时只记候选会话指针，并只读扫描 delegate 结果。
