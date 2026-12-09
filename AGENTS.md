# AGENTS.md

给在本仓库工作的 Codex、Antigravity（AGY）及其他代理。Claude Code 读 `CLAUDE.md`；两份文件须保持共享段标记之间的内容逐字一致（规范 G2）。

## 项目概况

- kb：在 Claude Code、Codex 与 Antigravity（AGY）中共用同一个本地知识库的插件。脚本只用 Python 3.9+ 标准库，入口 `plugins/kb/scripts/kb.py`，技能在 `plugins/kb/skills/`。
- 规格与任务：`spec/CAPABILITY-MAP.md`、模块 Spec `spec/<模块>.md`、计划与待办 `tasks/<模块>/`（产物语言与流程见 `.agent/config.json`）。
- 产物语言：Spec、Plan、todo、文档正文与提交信息用中文；代码与代码注释用英文。

## 规矩

- 做 task 时跑 `bash scripts/validate.sh --quick`，合并前跑全量 `bash scripts/validate.sh`。
- 测试只用仓库内的虚构 fixture，并用临时 `KB_CONFIG`、`KB_STATE_DIR`、`KB_DELEGATE_DIR` 隔离；不要读写真实配置、状态目录或任何知识库。
- 仓库是公开的：不要写入带本机用户名的路径，用 `~/...` 或 `<user>` 这类占位写法。

<!-- shared:begin -->
## autopilot（自动维护）

- 检查入口（插件开发规范 C2）：全量 `bash scripts/validate.sh`；快检查 `bash scripts/validate.sh --quick`，只跑本分支改动涉及的测试，对应不上时退回全量。
- 合并口径（`WORKFLOW-LITE`）：已通过全量测试与槽位 3 独立只读红线终检（0 阻断）、不改 `.github/` / 权限 / 密钥 / 发版版本号的低风险 PR，开完 PR 直接执行 `gh pr merge <PR#> --auto --squash --delete-branch`（CI 已绿则直接 `--squash --delete-branch`）；T4 与 `.github/` PR 由用户在对话里确认合并。
- 先问：推送 `main`、打 tag、发版、改 CI 与分支保护、改本节边界，一律先问用户（[docs/boundaries-and-auth.md](docs/boundaries-and-auth.md) 写明的除外）。
- 隐私：任何步骤都不得读取、上传或在 CI 中访问 kb 知识库仓库；测试只用仓库内的虚构 fixture。

## autopilot 授权与职责边界

现行轻量研发流与长期授权、职责边界正文见 [docs/boundaries-and-auth.md](docs/boundaries-and-auth.md)。
<!-- shared:end -->
