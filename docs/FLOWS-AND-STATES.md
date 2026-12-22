# `kb` 状态机与核心流程规范（FLOWS-AND-STATES v1.0）

> **定位**：基于 `kblib/writer.py`、`kblib/save.py`、`kblib/auto_save.py`、`kblib/compile.py`、`kblib/candidates.py` 与 `kblib/lint.py` 整理的唯一流程与状态流转真源。
>
> **交叉索引**：[PRD.md](./PRD.md) · [ARCHITECTURE.md](./ARCHITECTURE.md) · [GLOSSARY.md](./GLOSSARY.md)

---

## 一、人工沉淀两段确认与断点恢复流（`save` / `commit-pending`）

```mermaid
flowchart TB
  DRAFT["库外草稿目录\n(1 个新 inbox/ + 可选 wiki/index/log)"] --> PREVIEW["kb save preview\n别名替换 → 脱敏 → 临时克隆全量校验"]
  PREVIEW -->|脱敏或契约失败| REJ["exit 1 拒绝\n(不写 Vault)"]
  PREVIEW -->|通过| SHOW["展示 diff 与 16 位预览指纹"]
  SHOW --> USER{"用户明确确认?"}
  USER -->|否| STOP["终止，零写入"]
  USER -->|是| APPLY["kb save apply --confirm <指纹>\n(加 vault_lock + 复验指纹)"]
  APPLY -->|指纹不匹配| MISMATCH["exit 3 拒绝，需重新 preview"]
  APPLY -->|指纹一致| WRITE["原子写盘目标文件"]
  WRITE --> COMMIT{"git add & commit\n(save: <标题>)"}
  COMMIT -->|成功| DONE["exit 0 完成\n(绝不自动 push)"]
  COMMIT -->|失败 (如沙箱 .git 只读)| PENDING["保留文件，写 .kb-pending.json\nexit 1"]
  PENDING --> RECOVER["终端/高权限执行\nkb commit-pending"]
  RECOVER -->|校验通过并提交| DONE
```

- **阻塞保护**：只要 Vault 根目录存在 `.kb-pending.json`（含符号链接），所有后续写入 `preview`/`apply` 均立即拒绝，直至 `commit-pending` 完成收尾。
- **并发与事务**：`compile` 对多条草稿逐条独立提交 `compile: <标题>`；前一条提交改变 HEAD 后，后续条须重新 `preview` 核对新指纹。

---

## 二、显式 `auto_save` 五道硬门禁分流状态机（`kblib/auto_save.py`）

默认 `auto_save: false`；仅在本机显式运行 `kb.py config set-auto-save --enabled true --confirm` 后启用：

```mermaid
flowchart TB
  START(["kb save auto <草稿目录>"]) --> G0{"auto_save == true?"}
  G0 -->|否| DIS["mode: disabled (exit 2)\n未写入、未暂存"]
  G0 -->|是| LOCK["获取 vault_lock\n别名替换 + 新 wiki 页注入 auto_saved: true"]
  LOCK --> G1{"门禁 1：脱敏扫描\n(secret/network/email/blocklist)"}
  G1 -->|命中| REJ1["mode: rejected (exit 1)\n硬拒绝，绝不入草稿箱"]
  G1 -->|通过| G2{"门禁 2：工作区干净\n且无 .kb-pending.json?"}
  G2 -->|脏或有待提交| STAGE["mode: staged (exit 0)\n静默落入 staged-drafts"]
  G2 -->|干净| G3{"门禁 3：临时克隆\n全量契约校验通过?"}
  G3 -->|有违规| REJ2["mode: rejected (exit 1)\n硬拒绝"]
  G3 -->|通过| G4{"门禁 4：低风险边界\n(不改已有非 project wiki\n且不新建 superseded 页)?"}
  G4 -->|超边界| STAGE
  G4 -->|低风险| G5{"门禁 5：提交前\nHEAD 与状态未变?"}
  G5 -->|已变化| STAGE
  G5 -->|未变| SAVE["原子写盘 + 本地提交\nauto-save: <标题>\nmode: saved (exit 0)"]
```

- **铁律**：脱敏命中（门禁 1）**绝不进入草稿箱**；干净工作区下的格式/出处契约错误（门禁 3）同样硬拒绝不入草稿箱。仅在门禁 2 触发（脏工作区或存在 `.kb-pending.json`）时跳过门禁 3 先静默暂存，后续 `/kb:compile` 仍会重跑全量脱敏与契约校验。
- **抽检提示**：所有直写的新 `wiki/` 页面均携带 `auto_saved: true`（显式写 `false` 会被拒绝），方便后续 `lint` 提示人工抽检。

---

## 三、知识结论生命周期与候选队列流转

### 3.1 知识页状态演进
```mermaid
stateDiagram-v2
  [*] --> Current: "save / compile 编译发布"
  Current --> Current: "补充细节（保留 Raw: 出处）"
  Current --> Disputed: "出现未定论冲突\n(包裹 disputed 标注块)"
  Disputed --> Current: "经验证收口"
  Current --> Outdated: "被新结论推翻\n(包裹 outdated 标注块或 status: superseded)"
  Outdated --> [*]: "不删除；ask 默认排后并标明取代页"
```

- 已提交的 `inbox/` 与 `raw/` 原文永远处于 `immutable` 只读态，任何修改或删除均被 `kb check` 拦截。

### 3.2 候选队列状态机（`candidates.jsonl`）
```mermaid
stateDiagram-v2
  [*] --> Pending: "SessionEnd 采集 / scan-delegate / candidates add"
  Pending --> Pending: "超 25 天标记「即将过期」"
  Pending --> Compiled: "compile 完成并 mark --status compiled"
  Pending --> Dropped: "人工忽略并 mark --status dropped"
  Pending --> Expired: "源文件丢失时自动写回 expired"
```
