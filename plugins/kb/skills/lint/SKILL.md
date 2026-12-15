---
name: lint
description: 仅用于个人 kb 知识库体检（非代码 lint）：对 kb 知识库做确定性断链/索引/出处体检与安全修复（"/kb:lint" / "检查知识库"），仅在明确要求“深度/语义检查”时加跑可选语义体检（只出报告）。
---

# 给 kb 知识库做体检

**三条硬约束：**
1. **报告不写进知识库**，只在回复呈现。
2. **仅 `lint fix` 可改库**，且须经本轮明确同意后才能 apply。
3. **事实与建议分开**；孤儿页/疑似过期只作维护提示，不擅断用户意图。

## 执行步骤
1. **定位与体检**：按需读 `references/locate-plugin-root.md` 得 `$ROOT`，跑：
   ```bash
   python3 -B "$ROOT/scripts/kb.py" lint
   ```
   （指定过期天数加 `--stale-days N`；`0` 通过、`1` 发现 check 级问题、`2` 配置错误原样转述停下。）
2. **解释报告**：按「导航断裂 → 内容可信度（脱敏命中不回显原文） → 格式 → 维护提示 → 规模指标」分组呈现，每组附“**建议：**”。
3. **安全修复（如有）**：跑 `python3 -B "$ROOT/scripts/kb.py" lint fix preview`。有可修复项时贴出完整 diff、指纹与未覆盖项，获本轮明确同意后执行：
   ```bash
   python3 -B "$ROOT/scripts/kb.py" lint fix apply --confirm <指纹>
   ```
   （`3` 回预览；遇 `commit-pending` 原样交给用户勿自跑 git；成功后重跑 `lint` 复核。）
4. **可选语义体检**：仅在用户明确要求“深度/语义检查/查矛盾/升级规则”时，按需读取 `references/lint-semantic-guide.md` 严格按流程执行并只出报告。
