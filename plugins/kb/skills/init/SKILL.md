---
name: init
description: 用户要初始化已配置的 kb 知识库、预览将创建的目录和模板，或补齐缺失骨架时使用。
---

先按需读取 `references/locate-plugin-root.md`（相对当前插件根目录），在 bash 中执行其中的根目录解析片段以取得 `$ROOT`，并在同一个 shell 中执行预览。
解析失败时停止，原样转述原因，不猜测插件目录或知识库位置。

先预览，不写入：

```bash
python3 -B "$ROOT/scripts/kb.py" init
```

原样转述标准输出、标准错误与退出码，包括每个将创建的文件、跳过的已有文件，以及是否将执行 git init。
缺少配置时原样转述配置修复提示，不替用户选择目录或写入配置。
等待用户明确同意本次预览后，才在同一命令加 --confirm；用户尚未同意时不得写入，也不得执行 git init。

得到明确同意后，重新解析插件根目录，在同一个 shell 中执行：

```bash
python3 -B "$ROOT/scripts/kb.py" init --confirm
```

原样转述结果。已有文件只跳过，绝不覆盖；本 skill 不提交知识库。
命令支持 --json；退出码 0 表示成功，2 表示配置、用法或初始化错误。
