# `kb:compile` 批量整理详细指南

## 1. 列清单与建议判据（第一次用户决定）

```bash
python3 -B "$ROOT/scripts/kb.py" candidates scan-delegate >/dev/null 2>&1 || true
python3 -B "$ROOT/scripts/kb.py" candidates list --json
```

逐项核对内容：
- **inbox 积压**：完整读该 inbox 文件。
- **暂存草稿（`kind: "staged"`）**：来自 `save auto` 超边界静默降级的已脱敏草稿；可直接读取其 `draft_dir` 内容，确认后传给 `compile preview/apply`（若 `log.md` 原为 `save` 可改为 `compile`），完成后 `candidates mark <id> --status compiled|dropped` 清理 `files/`。
- **候选会话（`source: session`）**：`python3 -B "$ROOT/scripts/kb.py" candidates show <id>`。
- **Codex 执行结果（`source: delegate`）**：用 `candidates show <id>` 查看状态、仓库、改动文件、失败命令与答复正文，重点提取“发现 / 原因 / 解法”及绕过方式；勿把派单需求本身当经验。

输出清单（编号、来源与仓库/结束时间、一句话摘要、建议 **编译 / 丢弃 / 先留着** 及理由；即将过期标明，已过期只列明不处理；单会话多条经验拆 `3a`/`3b`）。
- 建议丢弃：未解决问题、未验证猜测、纯闲聊/操作流水、已被完整覆盖，或仅交付“已完成/测试通过”而无复用解法的 delegate 结果。

## 2. 草稿写法与批量预览/逐条写入（第二次用户决定）

- 草稿写法与 `references/save-guide.md` 一致，差异：
  - **inbox 积压**：不新建 inbox 文件，`raw` 直接引用已有 inbox，`log` 操作名为 `compile`；
  - **候选会话 / Codex 执行结果**：各新建一条 inbox 摘录（`source: session` 或 `source: delegate` + `host: codex`），承重事实逐字摘自 `candidates show`，`log` 为 `compile`（格式 `## [YYYY-MM-DD] compile | 标题`）。
- 因后续项共享同一份 `index.md` 与 `log.md`，先写好各草稿目录，预览第一项后请用户一次确认；从第二项起须在前一项 `compile apply` 成功后，基于最新 `index.md`/`log.md` 重新生成并执行 `compile preview "$DRAFT"`，若页面正文变化则停下重请确认。
- 写入完成（或用户选丢弃）后更新候选状态：`candidates mark <id> --status compiled` / `--status dropped`。全部完成后删除临时草稿并跑一次 `kb.py lint` 确认积压清空，不要 push。
- 失败处理：退出码 `3` 回当前项 `preview`；报待提交记录则原样转述 `commit-pending` 命令由用户运行并暂停后续项；脱敏命中改写后重 preview（误报提示用户自行加入 `redaction-allow.txt`）。
