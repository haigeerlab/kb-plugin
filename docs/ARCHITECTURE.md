# `kb` 架构设计与模块分层（ARCHITECTURE v1.0）

> **设计锚点**：对齐 [PRD.md](./PRD.md)、[GLOSSARY.md](./GLOSSARY.md)、[FLOWS-AND-STATES.md](./FLOWS-AND-STATES.md) 与 [decisions/README.md](./decisions/README.md)。全部运行时仅依赖 Python 3.9+ 标准库与本机 `git`。

---

## 一、总体分层与目录拓扑

```text
plugins/kb/
├── .claude-plugin/plugin.json         # Claude Code 清单（含 SessionEnd Hook）
├── .codex-plugin/plugin.json          # Codex 清单
├── .antigravity-plugin/plugin.json    # Antigravity (AGY) 清单
├── interface.json                     # 对外只读检索契约（version 1.0）
├── hooks/hooks.json                   # Claude Code 专属 SessionEnd Hook 配置
├── skills/{ask,compile,lint,save}/    # 4 个核心常驻 Skill（三宿主共用）
├── references/                        # 按需加载的操作详表与定位片段
├── templates/                         # 知识库骨架模板（SCHEMA/index/log + 5 类页面模板）
└── scripts/
    ├── kb.py                          # CLI 唯一分发入口（ChineseParser + --json 契约）
    └── kblib/
        ├── config.py                  # 配置解析、set-vault/set-capture/set-auto-save、权限异常诊断
        ├── vault.py                   # 只读 Vault 快照、本地日期、TYPE_DIRS 与 REQUIRED_SECTIONS
        ├── markdown.py                # Frontmatter 解析、章节与标注块提取
        ├── evidence.py                # Raw: 逐字出处核对
        ├── checks.py                  # 13 类确定性契约检查（含 immutable / redaction）
        ├── redaction.py               # 别名替换、内置规则/黑名单扫描、哈希放行与脱敏打码
        ├── writer.py                  # vault_lock、路径防逃逸、临时克隆校验、16 位指纹、原子写盘与 .kb-pending.json
        ├── init.py                    # 非覆盖骨架初始化
        ├── doctor.py                  # 环境与配置自检
        ├── save.py                    # 单条草稿 preview/apply
        ├── auto_save.py               # 显式开启的五道硬门禁直写与静默草稿箱（staged-drafts）
        ├── compile.py                 # 批量编译 preview/apply
        ├── candidates.py              # 候选队列 JSONL 并发锁与状态管理
        ├── capture.py                 # Claude SessionEnd 轻量指针采集（5 秒超时静默）
        ├── delegate_lessons.py        # 只读扫描 delegate 公开结果并生成本机快照
        ├── ask.py                     # wiki/ 字面检索、状态区分与排序
        ├── lint.py                    # 确定性体检与 3 类安全修复
        └── semantic.py                # 语义体检包提取与引文逐字核验
```

```mermaid
flowchart TB
  HOST["Claude Code / Codex / AGY"] --> SKILLS["4 核心 Skill\n(ask / save / compile / lint)"]
  CLAUDE_HOOK["Claude SessionEnd Hook"] --> CAP["capture.py\n(静默指针 + 扫 delegate)"]
  SKILLS --> CLI["scripts/kb.py\n统一 CLI 与退出码"]
  CLI --> READ["只读链路\n(doctor / check / redact / ask / lint / semantic)"]
  CLI --> WRITE["写入链路\n(init / save / auto_save / compile / lint fix / commit-pending)"]
  READ --> VAULT["私有 Vault Git 仓"]
  WRITE --> LOCK["writer.vault_lock\n(state_dir 外置 flock)"]
  LOCK --> OVERLAY["临时克隆叠加校验\n(overlay_check)"]
  OVERLAY --> VAULT
  CAP --> STATE["~/.local/state/kb\n(candidates.jsonl / staged-drafts / delegate)"]
  WRITE -. "超边界/脏工作区" .-> STATE
  DEL["${KB_DELEGATE_DIR}\n(只读)"] -. "scan-delegate" .-> CAP
```

---

## 二、核心机制与安全信任边界

### 1. 路径与并发安全（`writer.py`）
- **外置文件锁（`vault_lock`）**：锁文件置于 `${KB_STATE_DIR:-~/.local/state/kb}/.kb-vault-<sha12>.lock`（`0600` + `O_NOFOLLOW` + `fcntl.flock`），严禁将 `KB_STATE_DIR` 设在知识库目录内。支持同线程可重入深度计数。
- **防 symlink 与路径穿越（`target_path`）**：拒绝绝对路径、`..`、反斜杠，并逐段核验 `target.is_symlink()`，任何符号链接直接阻断。
- **临时克隆叠加校验（`overlay_check`）**：在写入真实 Vault 之前，将草稿叠加到保留 Git 历史的临时副本中跑全量 `check` 与脱敏扫描，任一违规即拒绝写盘。
- **防并发篡改指纹（`fingerprint`）**：绑定初始 Git HEAD、工作区状态、草稿原文与别名替换结果生成 16 位指纹；`apply` 时状态或内容有任何漂移均返回退出码 `3`。

### 2. 配置、隐私与数据隔离
- **配置定位（`config.py`）**：仅读 `KB_CONFIG` 或 `~/.config/kb/config.json`，**绝不按当前目录（`cwd`）猜测 Vault 位置**；遇 `PermissionError` 明确提示宿主沙箱受限与修复方法。
- **本地规则隔离**：`blocklist.txt` 与 `aliases.json` 跟随 `KB_CONFIG` 所在目录（`0600` 权限，目录 `0700`），仅本地生效不进 Vault；`redaction-allow.txt` 进 Vault Git，但仅存相对路径与命中内容 UTF-8 的 SHA-256 前 16 位哈希。
- **沙箱 `.git` 只读容错**：写入文件后若 `git add`/`commit` 失败，保留文件并在库根写入 `.kb-pending.json`，阻止后续写入直到 `commit-pending` 成功收尾。

### 3. 三宿主适配与上下文控制
- 4 个核心 Skill 保持精简，详表与定位片段下沉至 `plugins/kb/references/`（`locate-plugin-root.md` 统一处理三宿主路径查找与 `agy plugin list` 优先解析）。
- `hooks/hooks.json` 仅绑定 Claude Code 的 `SessionEnd` 事件（超时 5 秒、异常静默退出 `0` 并写入轮转的 `capture.log`）；Codex 与 AGY 不挂后台 Hook。
- 对外无后台常驻进程、无数据库、无网络请求。

---

## 三、测试隔离与校验架构

- 仓库验证入口：`bash scripts/validate.sh`（支持 `--quick` 由 `scripts/select_tests.py` 按改动挑测）。
- 全部测试仅使用虚构 Vault 夹具与临时 `KB_CONFIG` / `KB_STATE_DIR` / `KB_DELEGATE_DIR`，绝不触碰真实个人知识库。
- 关键防线脚本：`scripts/check-manifests.py`（四处版本与清单对称）、`scripts/check_local_paths.py`（隐私脱敏）、`scripts/check_hygiene.py`（增量代码防膨胀与测试体量显影）。
