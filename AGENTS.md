# AGENTS.md

- 项目简介：kb 本地知识库多宿主插件（Python 3.9+ 标准库零依赖，入口 `plugins/kb/scripts/kb.py`；文档/提交中文，代码/注释英文）。
- 检查命令：日常 `bash scripts/validate.sh --quick`，合并前 `bash scripts/validate.sh`。
- 规格与文档：`spec/CAPABILITY-MAP.md`、`spec/<id>.md`、`docs/{PRD,ARCHITECTURE,GLOSSARY,FLOWS-AND-STATES}.md`、`docs/decisions/`（以 `.agent/config.json` 为准）。
- 红线：禁止直推 `main`；改动 `.github/`、版本清单、脱敏/检查脚本、权限或密钥属于 T4，禁止自动合并，须由人工确认。
- 隐私：公开仓严禁提交真实本机路径、用户名或明文密钥；任何步骤与测试均只用虚构 fixture 并以临时 `KB_CONFIG`/`KB_STATE_DIR`/`KB_DELEGATE_DIR` 隔离，绝不读写真实知识库。
