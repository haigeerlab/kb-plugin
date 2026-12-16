# MVP 验收计划（Phase 4 收尾）

> 状态：历史验收归档（Phase 4，用户 2026-11-19 接受结论；后续 Phase 5 已新增 `hooks/` 与多宿主支持，不改变当年验收事实） · 日期：2026-11-19
> 依据：[PRD](PRD.md) 第 9 节 7 条验收标准。6 个模块（plugin-shell、vault-contract、redaction、save、ask、lint）均已逐个验收。

## 目的

逐模块的验收证明了"每个零件都能用"。MVP 验收要证明的是**在真实工作里，整条闭环顺畅**：解决问题 → 一句 save → 换个项目 ask 得到 → lint 体检，并且两个宿主都能用。它和前面最大的不同是：**第一条必须是你在真实工作中自己触发的**，不能由我在本会话里模拟。

## 前置条件

| # | 事项 | 谁 | 状态 |
|---|---|---|---|
| P1 | 写好 `~/.config/kb/blocklist.txt`（客户名、品牌、公司域名等）和 `~/.config/kb/aliases.json`（项目真名 → 代号）。格式见知识库 SCHEMA.md 末尾 | **你** | 未做（不做也能验收，但真实项目的经验会只有内置规则保护） |
| P2 | git 身份：知识库必须放在被 `includeIf` 覆盖的目录下（例如 `~/projects/`，对应 `~/.gitconfig-personal`）。全局开了 `user.useconfigonly` 时放到别处 save 会提交失败。写进文档 | 我 | 已完成（`8e3d5dd`） |
| P3 | 两个宿主都装的是最新版：Claude Code 读源码目录；Codex 缓存已在 lint 验收后刷新 | 我 | 已就绪 |

## 验收项

| # | PRD 第 9 节 | 做法 | 谁触发 |
|---|---|---|---|
| V1 | 第 1 条：真实项目解决问题后，一条 `/kb:save` 就沉淀；只确认一次 | 你在**自己下一次真实的排错或决策会话**里（任意项目，Claude Code），问题解决后说 `/kb:save`，看一眼预览、确认一次。记下：从说 save 到写入花了多久、哪里不顺 | **你** |
| V2 | 第 2 条：页面带出处、与已有页面互链、index 和 log 同步更新 | 我检查 V1 的提交：`kb check` 0 问题，`raw` 指向新 inbox，index 和 log 有对应条目；如果和已有页面相关，检查链接是否已建立（知识库目前只有 1 页，可能没有可链接的页面，如实记录） | 我 |
| V3 | 第 3 条：在**另一个**项目里 `/kb:ask` 检索到并附出处 | 在 V1 以外的另一个项目里，用 `claude -p` 新开进程，问一个和 V1 相关的问题 | 我（你也可以自己问） |
| V4 | 第 4 条：Claude Code 和 Codex 都能用 | Codex **可写模式**下完整走一遍 `/kb:save`（之前只验证到只读）。素材用今天发现的一个真实的坑："`user.useconfigonly` + 按目录引入的 git 身份，导致目录外 git 提交失败"。做法：在知识库目录下，用 delegate `--write --resumable` 派 Codex 执行 save；它出预览后按 skill 的要求停下来问"是否写入"，我把预览**原样转给你**，你确认后我再用你的原话续跑。这样能同时验证"Codex 写入"和"跨宿主的确认流程" | 我派单，**你确认** |
| V5 | 第 5 条：lint 至少发现一类问题并输出报告 | V1、V4 完成后在真实知识库上跑 `/kb:lint`。lint 模块里已经在人为制造问题的知识库上测过 4 类；这里看的是真实数据下的报告，孤儿页等提示按实际情况记录 | 我 |
| V6 | 第 6 条：自动行为只写 inbox，不绕过编译改 wiki，不擅自修改 Harness | MVP 里**还没有任何自动行为**（会话结束采集、delegate lessons 回流都在 Phase 5）。证据：① 所有写知识库的路径都经过 `writer.publish`（grep 核对，没有其他写入点）；② save 的白名单测试、lint 的白名单测试；③ 不存在写 kb 仓库以外文件的代码（grep 核对 `open(…'w')` 和 `write_text` 的调用点） | 我 |
| V7 | 附加：脱敏拦截 | redaction 模块的测试 + V1、V4 的预览里没有命中，或命中后被正确拦下 | 我 |

结果逐条写进本文件的"验收记录"一节，附提交号和回答原文。

## 已知缺口（如实写进验收结论，不算失败）

- "ask 平均读文件数"这个指标没有数据来源（lint 显示"暂无数据"）。
- 页面之间的互链目前靠 save 的模型判断，没有确定性的检查。lint 的孤儿页提示是唯一的兜底。

## 之后

MVP 验收通过后，进入 Phase 5（集成）：能力图里的 inbox-compile、session-capture、delegate-lessons、lint-semantic，加上 spec-guard 探测 kb（走生态总负责人）。开始前，还需要你决定什么时候在 GitHub 建 `haigeerlab/kb-plugin` 和 `haigeerlab/kb`（私有）两个仓库并推送。

## 验收记录

### V4 Codex 可写模式 save（2026-11-19）— 部分通过，发现一处缺口

- 派单：在知识库目录下，`delegate run --write --resumable`，run `20261119165501.98526`。
- **通过的部分**：
  - Codex 加载了缓存里的 `skills/save/SKILL.md`；
  - 检索 12 个词，命中已有页面后判断"核心结论不同"，于是新建 pitfall；
  - `host: codex`，脱敏扫描通过，没有写真实邮箱，也没有写其他配置目录的名字；
  - preview 一次通过（指纹 `17f791fcc505036b`），按 skill 停在第 8 步，以 `NEED_USER:` 交回完整预览，**没有擅自 apply**；
  - 主会话把预览原样转给用户，用户回复"确认写入"，再用这句原话续跑。跨宿主的确认流程成立。
- **缺口**：续跑 run `20261119165914.8331` 中，`save apply` 写入了 4 个文件，但 `git add` 失败：`fatal: Unable to create '…/kb/.git/index.lock': Operation not permitted`。Codex 的可写沙箱禁止写 `.git`，而 delegate 固定 `approval_policy=never`，提权请求直接被拒。writer 按设计保留了文件、报告原因、没有回滚；Codex 停下来请求人工提交。
- 处理：主会话核对 4 个文件与预览草稿逐字节一致、`kb check` 0 问题后，补做提交 `1b0fb52`（`save: 临时 Git 仓库提交失败：条件身份配置未命中`），并删除草稿目录。
- 结论：**通过 delegate 派出的 Codex 能完成 save 的全部判断和写入，但不能完成提交。** 交互式 Codex（审批策略为按需申请）理论上会弹出提权申请，但未实测。需要一个后续修复，见下方"待办"。

### V4 复测（2026-11-19，修复后）— 通过

- 修复：save Spec 修订「提交失败后的待提交状态」（`a9b7333`）：`.kb-pending.json` + `kb.py commit-pending`，SKILL 禁止模型自己执行 git。
- 复测：Codex 可写执行 save → 预览转给用户 → 用户确认 → apply 写入后提交失败、生成待提交记录 → Codex 只转告命令、不自行补提交 → Claude Code 运行 `commit-pending` → 知识库提交 `68f59b4`，`kb check` 0 问题。
- 结论：**PRD 第 9 节第 4 条（Claude Code 和 Codex 都能用）成立。** Codex 侧 save 需要多一步 `commit-pending`，原因是 delegate 沙箱不能写 `.git`；交互式 Codex 能否通过提权一步完成，还没有实测。

### V6 不绕过编译、不越界写入（2026-11-19）— 通过

用 grep 枚举 `plugins/kb/scripts/` 下所有写入点（`write_text`、`write_bytes`、`open(...'w'/'x')`、`os.replace`、`unlink`、`rmtree`、`mkdir`、`copytree`、`mkstemp`、`chmod`）以及 git 写操作（`init`、`clone`、`add`、`commit`），逐个归类：

| 写入点 | 写到哪里 | 何时 |
|---|---|---|
| `config.py:106-107` | `~/.config/kb/config.json`（或 `KB_CONFIG`） | 只有 `config set-vault --confirm` |
| `init.py:35,38,43` | 知识库：`git init`、建骨架目录、用 `open('x')` 只新建缺失的 SCHEMA.md、index.md、log.md、`templates/*.md` | 只有 `init --confirm`；`'x'` 模式不会覆盖已有文件；**不写任何 wiki 页面** |
| `writer.py:88-113` | 系统临时目录（`TemporaryDirectory`）里的知识库克隆副本 | preview 和 apply 的叠加校验；退出时自动清理 |
| `writer.py:142-192`（`atomic_write`） | 知识库内，经过 `target_path` 校验：绝对路径、`..`、反斜杠、符号链接、resolve 后越出知识库都会被拒绝 | 只能经由 `publish`（save apply、lint fix apply）和待提交记录 |
| `writer.py:201,205` | 知识库 git：`add` 和 `commit --only`，只针对本次写入的路径 | publish 成功之后 |
| `writer.py:289,354` | 知识库根目录 `.kb-pending.json`（写、删） | 提交失败时写；`commit-pending` 成功后删 |

另外核对：
- 插件没有 `hooks/` 目录，两份清单都没有 hooks 字段，**MVP 里不存在任何自动触发的写入**；
- 写 wiki 的入口只有 save 和 lint fix 两个白名单：save 在 `save.py:37,45`，只允许 inbox/ 新文件、wiki/、index.md、log.md；lint 在 `lint.py:246`，只允许 index.md、log.md 和已存在的 wiki 页。两者都走 `writer.publish` 的叠加校验和指纹；
- 没有任何代码写知识库、`~/.config/kb/`、系统临时目录以外的位置；kb 不会修改别的仓库，也不会修改任何规则文件。

结论：**PRD 第 9 节第 6 条成立。** 这一条目前是"由结构保证"，Phase 5 加入自动采集（session-capture、delegate-lessons）后，需要按同样方法复核一次。

### V7 脱敏（2026-11-19）— 通过

redaction 模块测试（含运行时拼接的假密钥、全输出不泄露），以及 V4 和 F4 两次 Codex save 的预览：都是 0 处命中、0 处代号替换，没有写入真实邮箱或用户主目录路径。

### V1 真实工作中 save（2026-11-19）— 通过

- 用户在另一个会话的真实工作中（某工作项目的前端判断问题）解决问题后，用 `/kb:save` 写入，知识库提交 `6171ff4`（18:29，作者 haigeerlab）：1 条 inbox、1 个 pitfall 页，index 和 log 各 1 条。
- 用户这一侧的耗时和体验没有单独记录，等用户补充。

### V2 出处、互链、index 和 log（2026-11-19）— 通过（互链项见已知缺口）

- `raw` 指向本次新建的 inbox；`kb check` 0 问题；index 的 pitfall 一节和 log 末尾各新增 1 条。
- 页面五个必备章节齐全，记录了实测环境版本和"已知边界"；inbox 里公司项目已做抽象，没有站点名、域名或客户名。
- 互链：知识库里没有和 PWA 相关的其他页面，这一页没有可链接的对象，属于预期中的孤儿页。

### V3 另一个项目里 ask（2026-11-19）— 通过

- 在 `pwa-platform` 用 `claude -p "/kb:ask 用 matchMedia 判断是不是在 PWA 里运行，全屏的时候要注意什么？" --model haiku` 新开进程：命中 `wiki/pitfalls/pwa-display-mode-fullscreen.md` 并附出处链接；结论只取现行内容，带出了已知边界和验证方法；"历史与分歧：无"；检索 8 个词，命中 1 页；知识库没有改动。

### V5 真实数据上的 lint（2026-11-19）— 通过

- 6 页真实知识：导航断裂 0、内容可信度 0、格式 0，维护提示 6（全部是孤儿页）；规模 6/300 页、index 1410/40960 字节；ask 平均读文件数"暂无数据"；可安全修复 0。
- lint 能发现的问题类别（断链、孤儿页、index 不一致、出处不符）已在 lint 模块对人为制造的知识库验证过；本次真实数据报出孤儿页一类。

## 验收结论

| PRD 第 9 节 | 结论 | 证据 |
|---|---|---|
| 1 真实项目里一条 `/kb:save` 就沉淀，只确认一次 | ✅ | V1（用户自己的真实工作，`6171ff4`），另有本会话 save 2 次、Codex save 2 次 |
| 2 页面带出处、与已有页面互链，index 和 log 同步更新 | ✅（修复后） | 出处、index、log 全部达成（V2、`kb check` 0 问题）；互链在验收中发现没做到（6 篇全是孤儿页），已修复：save SKILL 加入互链规则（`12a8d4c`，compile 自动沿用），存量补链（知识库 `a49e9c0`）后孤儿页 6 → 1，剩下的 PWA 页确实没有相关页 |
| 3 另一个项目里 `/kb:ask` 检索到并附出处 | ✅ | V3（pwa-platform），ask 模块的 AC5–AC7 |
| 4 Claude Code 和 Codex 都能用 | ✅ | V4 修复后复测；Codex 侧 save 要多一步 `commit-pending`（delegate 沙箱不能写 `.git`） |
| 5 lint 至少发现一类问题并输出报告 | ✅ | V5；lint 模块 AC2 |
| 6 自动行为只写 inbox，不绕过编译，不改 Harness | ✅ | V6，由结构保证：MVP 没有自动行为，所有写入都经过 writer.publish |
| 附加 脱敏 | ✅ | V7；V1 的 inbox 也做了抽象化 |

**总体：MVP 通过。** 互链一项在验收中发现、当场修复（见第 2 条）。 闭环"解决问题 → 一句 save → 换个项目 ask 得到 → lint 体检"在两个宿主上都已在真实工作中跑通。知识库目前有 6 篇真实 pitfall，全部来自今天的真实工作。

## 已知缺口

1. ~~页面互链~~：已修复（save Spec 修订「写页面时建立互链」）。跟进项：下一次真实的 save 或 compile 时，确认预览里出现 `## 相关`（save AC14）；lint-semantic 模块里再提供"建议互链"清单，作为第二道保障。
2. **ask 平均读文件数没有数据**：规模阈值的第三个指标还量不出来。
3. **交互式 Codex 能否通过提权一步完成提交**：没有实测，目前 Codex 侧要多一步 `commit-pending`。
4. **小改进**：Codex 两次 save 都在 index 条目之间多插了空行，SKILL 里 index 的示例写法可以写得更明确。
5. **小修复**：compile 在 0 个新 inbox、只改动已有页面时，提交信息取的是第一个被改页面的标题（补链那次成了 `compile: Codex 沙箱能写知识库…`），应取 log 新增条目的标题。

### 待办

- ~~Codex 下 save / lint fix 提交受沙箱限制~~：已修复（`a9b7333`），见上方 V4 复测。
- 小改进：Codex 两次 save 都在 index 条目之间多插了空行，save SKILL 里 index 的示例写法可以更明确。
