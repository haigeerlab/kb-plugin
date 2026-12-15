# `kb:lint` 可选语义体检指南

> 仅在用户明确要求“深度体检 / 语义检查 / 查矛盾 / 哪些能升级成规则”时执行；默认 `/kb:lint` 不跑本段（需消耗模型 token）。先跑完确定性 `kb.py lint`，有 check 级问题先报告并询问是否继续语义段。语义段**只出报告**，不改任何文件、不写 log、不联网。

## 1. 取候选包与四类判据

```bash
python3 -B "$ROOT/scripts/kb.py" lint semantic-pack
```

仅当判断某条线索需要上下文时才读对应页面全文；**宁可少报，不要误报**：

| 类别 | 算问题 | 不算问题 |
|---|---|---|
| `contradiction` | 两页现行结论对同一事给出互斥说法且均未标注 | 适用版本/平台/场景不同且写明；已用 `[!outdated]`/`[!disputed]` 处理；仅侧重点不同 |
| `stale` | 现行结论绑定具体版本或"目前/最新"且页久未更新或本机版本已变 | 版本号仅记"曾在某版验证"且近期更新；在标注块里 |
| `missing-page` | 工具/机制/概念在多页反复出现，需独立概念页 | 已有同义页面；仅单个命令/参数；仅出现于一页 |
| `promote` | 已验证、可写成"总是/永远不要"、有多次/多页佐证 | 孤立祈使句无佐证；强依赖场景易误伤 |

- **本机只读核实白名单**（仅用于 `stale`）：`<工具> --version`、`<工具> -V`、`npm view <包名> version`、读本地 `node_modules/<包名>/package.json`，将命令与输出写入 `verified_by`；其余写“需要核实”，严禁猜。

## 2. 校验引文与出报告

`quotes` 必须从 `semantic-pack` 现行结论正文**逐字复制**，写入临时文件（或 Codex 只读沙箱走 stdin `-`）校验：

```bash
F="$(mktemp "${TMPDIR:-/tmp}/kb-semantic-XXXXXX")"
python3 -B "$ROOT/scripts/kb.py" lint semantic-verify "$F"
# 或 stdin: printf '%s' '<findings JSON>' | python3 -B "$ROOT/scripts/kb.py" lint semantic-verify -
```

JSON 结构：`{"version": 1, "findings": [{"category": "contradiction", "pages": [...], "quotes": [{"page": "...", "text": "..."}], "reason": "...", "action": "...", "verified_by": ""}]}`。

按 verify 输出分四类报告（矛盾建议 `save` 并入/加标注；过期建议更新或 `[!outdated]`；缺页建议 `save` 新建互链；升级建议留待 promote）。引文核对失败被剔除的条目原样标出已剔除；最后清理临时文件，不动手改库。
