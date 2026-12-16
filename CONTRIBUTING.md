# 贡献指南

简体中文 | [English](CONTRIBUTING.en.md)

感谢参与 `kb-plugin` 的改进。开始前建议先了解 [README](README.md) 与 [CLI 与运维参考](docs/cli-reference.md)；本仓采用 Python 3.9+ 标准库零依赖实现，Shell 脚本兼容 macOS Bash 3.2。

## 隐私与安全底线

- 公开仓库严禁提交任何真实本机路径、系统用户名或明文密钥。
- 所有测试与开发校验必须使用虚构 fixture，并通过临时 `KB_CONFIG`、`KB_STATE_DIR` 与 `KB_DELEGATE_DIR` 环境变量隔离，**绝不读写真实知识库或真实 `~/.config/kb/`**。
- 修改脱敏模块（`redaction`）、检查脚本、统一检查入口（`scripts/validate.sh`）或 `.github/` 属于 T4 高危路径，禁止自动合并，须由维护者人工确认。

## 开发验证

在仓库根目录执行统一检查入口：

```bash
# 日常快检查（只跑本分支改动涉及的测试；对应不上时自动退回全量）：
bash scripts/validate.sh --quick
# 合并前全量检查（清单检查、本机路径检查、按文件并行跑全量单元测试并列出最慢测试文件）：
bash scripts/validate.sh
```

如需单独跑完整 `unittest`（并手动隔离环境变量），可执行：

```bash
kb_test_root=$(mktemp -d)
mkdir "$kb_test_root/delegate"
KB_CONFIG="$kb_test_root/config.json" KB_STATE_DIR="$kb_test_root/state" \
  KB_DELEGATE_DIR="$kb_test_root/delegate" python3 -m unittest discover -s tests -v
rm -rf "$kb_test_root"
python3 -B scripts/check-manifests.py
```

### 测试覆盖范围说明

- **环境隔离**：全量测试通过临时 `KB_CONFIG`、`KB_STATE_DIR` 和空的 `KB_DELEGATE_DIR` 隔离真实数据；各测试按需覆盖为独立临时目录，不安装插件。
- **清单与根目录解析**：使用假的 `codex` 与假的 `agy`（并覆盖 `HOME` 测试 `~/.gemini/config/plugins/kb` 回退与禁用不回退），清单失败测试只修改临时副本。
- **知识库契约与脱敏**：复制合法样例和三段素材样例到临时 git 仓库，覆盖全部 13 个检查码、证据回归、只读检查与 `init` 不覆盖行为；脱敏测试在运行时拼接假密钥，覆盖规则反例、别名、哈希放行、输出打码及会话摘录命中与替换，并核验 vendor 原文件与许可证的 SHA-256。
- **核心写入与检索（`save` / `ask` / `lint`）**：覆盖路径白名单、代号替换、完整历史校验、指纹失效、写入回滚与提交失败；`ask` 覆盖区域与代码块、`superseded`、计分排序、截断、多词字面匹配及只读前后文件与 Git 状态不变；`lint` 覆盖提示边界、日志排除、分组规模指标、4 类问题验收与 3 类安全修复。
- **候选队列、编译与采集**：覆盖去重、状态、损坏行、25 天边界、会话文本白名单、打码后截断、`compile` 的 0/1/2 个 inbox、待提交恢复，以及 `SessionEnd` 消息过滤、阈值、目录边界、日志轮转与 5MB 提前停止读取。

## 提交改动与分支保护

`main` 受分支保护：不能直接推送、强推或删除，所有改动都要从分支开 PR 合入。

PR 上的 CI 均在 `ubuntu-24.04` 分别用 Python 3.9 与 Python 3.13 运行：
- `bash scripts/validate.sh`（清单检查、本机路径检查、全量单元测试）
- `lint`（`ruff` + `shellcheck` + 静态 Bash 3.2 检查）
- `plugin validate`（`claude plugin validate --strict` 与 frontmatter 校验）
- `rules`（`autopilot-hub` 仓库规则卡门禁）

主干只把汇总任务 `CI required` 设为必过检查，它在上述任务全部通过时才通过。CI 只使用仓库内的虚构 fixture，不读取任何真实知识库。

## 许可

本项目采用 [MIT 许可证](LICENSE)。
