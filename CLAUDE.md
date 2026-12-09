# CLAUDE.md

给在本仓库工作的 Claude Code。Codex 与 Antigravity（AGY）读 `AGENTS.md`；两份文件须保持共享段标记之间的内容逐字一致（规范 G2）。

- 规格与任务：`spec/CAPABILITY-MAP.md`、模块 Spec `spec/<模块>.md`、隔离 `tasks/<模块>/`（以 `.agent/config.json` 的 `workflow: lite` 为准）。
- 测试只用虚构 fixture，不读写真实知识库，不写本机绝对路径或用户名。

<!-- shared:begin -->
## autopilot（自动维护）

- 检查入口（插件开发规范 C2）：全量 `bash scripts/validate.sh`；快检查 `bash scripts/validate.sh --quick`，只跑本分支改动涉及的测试，对应不上时退回全量。
- 合并口径（`WORKFLOW-LITE`）：已通过全量测试与槽位 3 独立只读红线终检（0 阻断）、不改 `.github/` / 权限 / 密钥 / 发版版本号的低风险 PR，开完 PR 直接执行 `gh pr merge <PR#> --auto --squash --delete-branch`（CI 已绿则直接 `--squash --delete-branch`）；T4 与 `.github/` PR 由用户在对话里确认合并。
- 先问：推送 `main`、打 tag、发版、改 CI 与分支保护、改本节边界，一律先问用户（[docs/boundaries-and-auth.md](docs/boundaries-and-auth.md) 写明的除外）。
- 隐私：任何步骤都不得读取、上传或在 CI 中访问 kb 知识库仓库；测试只用仓库内的虚构 fixture。

## autopilot 授权与职责边界

现行轻量研发流与长期授权、职责边界正文见 [docs/boundaries-and-auth.md](docs/boundaries-and-auth.md)。
<!-- shared:end -->
