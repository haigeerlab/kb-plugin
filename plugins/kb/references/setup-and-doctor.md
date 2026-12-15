# kb 初始化与环境自检（CLI 参考）

> 本指南由原 `/kb:init` 与 `/kb:doctor` 合并下沉而来，日常可通过终端或按需读取本文件执行，不占用常驻 Skill 上下文。

## 1. 定位插件根目录

先按需读取 `references/locate-plugin-root.md`（相对当前插件根目录），在 bash 中执行其中的根目录解析片段以取得 `$ROOT`。解析失败时停止，原样转述原因，不猜测插件目录或知识库位置。

## 2. 环境自检（`doctor`）

```bash
python3 -B "$ROOT/scripts/kb.py" doctor
```

- 原样转述标准输出、标准错误与退出码（`0` 通过、`1` 发现问题、`2` 配置或用法错误）；失败时原样转述修复命令或提示。
- 缺少配置时，提示用户先预览 `python3 -B "$ROOT/scripts/kb.py" config set-vault <路径>`，确认后再加 `--confirm`；不替用户选择知识库或写入配置。
- `doctor` 只检查配置文件同目录下 `blocklist.txt`、`aliases.json` 是否存在，绝不读取文件内容；存在显示「通过」，缺失显示「提醒」（`level: "warn"`，JSON 中 `ok` 恒为 `true`）。

### 初始化脱敏规则空模板（如需）

先预览（支持 `--json`），取得用户确认后再加 `--confirm` 执行：

```bash
python3 -B "$ROOT/scripts/kb.py" config init-redaction
python3 -B "$ROOT/scripts/kb.py" config init-redaction --confirm
```

- 只创建缺失文件（新文件 `0600`、新目录 `0700`），不覆盖或读取已有文件/符号链接。
- `blocklist.txt` 一行一个客户名/品牌/域名（`#` 开头注释）；`aliases.json` 格式为 `{"真实名称": "proj-xxx"}`（不可写注释）。严禁代写真实名称，也不要把这两个文件放进任何仓库。

## 3. 初始化知识库骨架（`init`）

先预览，不写入（原样转述标准输出/错误/退出码、将创建与跳过的已有文件、以及是否将执行 `git init`）：

```bash
python3 -B "$ROOT/scripts/kb.py" init
```

等待用户明确同意本次预览后，才在同一命令加 `--confirm`（未同意时不得写入或 `git init`）：

```bash
python3 -B "$ROOT/scripts/kb.py" init --confirm
```

- 原样转述结果。已有文件只跳过，绝不覆盖；不自动提交知识库。支持 `--json`（退出码 `0` 成功，`2` 错误）。
