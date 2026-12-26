# kb

[简体中文](README.md) | English

**Share one local, source-verified knowledge base across Claude Code, Codex, and Antigravity (AGY).** After fixing a tricky bug or settling an architecture decision, run `/kb:save` to redact, preview, and commit the lesson locally; later, query `/kb:ask` from any project and get cited answers. Uses Python 3.9+ standard library only, with zero third-party dependencies.

## Good fit vs. not needed

- **Good fit**: Solo developers building a cross-project personal vault of pitfalls, architecture decisions (ADRs), and tech notes where every claim is verified against `Raw:` excerpts and labeled `current`, `outdated`, or `disputed`.
- **Not needed**: Shared multi-user team wikis, or workflows that want unreviewed background edits directly into wiki pages.
- All three hosts support `/kb:ask`, `/kb:save`, `/kb:compile`, and `/kb:lint`. **Automatic `SessionEnd` capture of ordinary sessions supports Claude Code only**. On Codex and AGY, use `/kb:save` or `/kb:compile` directly.

### Design principles & vault layout

- **`session_capture` and `delegate_capture` are independent and both default to on.** Check them with `kb.py capture status`. KB queues only local pointers for ordinary sessions without copying transcript content. `kb.py config set-capture --enabled false --confirm` and `capture_ignore_dirs` apply only to ordinary sessions. When invoked, the hook may still scan Delegate results even if session capture is off, the directory is excluded, or no transcript is available.
- **KB reads Delegate results without modifying them.** It skips `review` and saves separate local candidate snapshots that may include the answer (up to 20,000 characters), failed commands (up to 300 characters each), and metadata. Set `"delegate_capture": false` in `config.json` to stop future scans. Existing snapshots remain when you disable capture or mark a Delegate candidate as `compiled` or `dropped`.
- **Capture leaves the vault untouched.** By default, publishing requires redaction, contract checks, and preview confirmation. `auto_save` is off by default. Once you enable it, `kb.py save auto` can publish low-risk new pages and update related project pages after all five checks pass.
- **Verbatim provenance**: Key claims inside `wiki/` pages must exist verbatim in the `inbox/` or `raw/` source referenced by `Raw:`; committed originals are `immutable`.
- **Never silently overwrite history**: Superseded or contested claims stay wrapped in `outdated` / `disputed` annotation blocks so `/kb:ask` prioritizes current answers.

`kb.py init` scaffolds the following layout in your vault (never overwriting existing files):

```text
<vault>/
├── SCHEMA.md        # Page rules, frontmatter, and annotation blocks
├── index.md         # Categorized index (kept in sync by lint)
├── log.md           # Local operation log (save / compile / lint)
├── inbox/           # Immutable experience excerpts
├── raw/             # External source material
├── templates/       # pitfall / decision / tech / pattern / project templates
└── wiki/            # Compiled, cross-linked knowledge pages
```

## Installation across hosts

| Claude Code | Codex | Antigravity (AGY) |
|---|---|---|
| `claude plugin marketplace add haigeerlab/kb-plugin` | `codex plugin marketplace add haigeerlab/kb-plugin --ref v0.1.6` | `agy plugin install <local-clone>/plugins/kb` |
| `claude plugin install kb@kb-marketplace` | `codex plugin add kb@kb-marketplace` | Or link/copy `plugins/kb` to `~/.gemini/config/plugins/kb` |
| Open a new session to use `/kb:*` | Installation copies into a cache; rerun `codex plugin add` after source edits | Natively loads `plugins/kb/.antigravity-plugin/plugin.json`, `skills/`, and `scripts/` |

> For local-clone installation, cache refreshing, and full uninstallation steps, see the [CLI and Operations Reference](docs/cli-reference.md) (in Chinese).

## 1-minute quick start & example interaction

**Step 1: Point `kb` to an existing vault directory and initialize its skeleton** (`<plugin-root>` is your installed `plugins/kb` path, and you can preview setup and initialization by omitting `--confirm`):

```bash
python3 -B <plugin-root>/scripts/kb.py config set-vault /absolute/path/kb --confirm
python3 -B <plugin-root>/scripts/kb.py init --confirm
python3 -B <plugin-root>/scripts/kb.py doctor
```

**Step 2: Query and capture lessons in any project session**

```text
You: /kb:ask Have we seen empty-array errors in macOS Bash 3.2 before?
Assistant (searches wiki/ and replies with citations):
  Found 1 current note (wiki/pitfalls/bash32-empty-array.md):
  Under `set -u`, macOS Bash 3.2 raises an unbound variable error when expanding an
  empty array `"${ARR[@]}"`; guard it as `"${ARR[@]+"${ARR[@]}"}"`.
  Source: inbox/2026-10-12-bash32.md#L8-L14 (status: current).

You: /kb:save Today we found SQLite WAL fails in read-only sandboxes creating shm files; record this
Assistant (redacts, runs full contract checks, and shows a preview fingerprint):
  Preview changes:
  - inbox/2026-12-16-sqlite-wal-readonly.md
  - wiki/pitfalls/sqlite-wal-readonly.md (plus index.md and log.md)
  Preview fingerprint: a3f9c012e4b81702 (not yet written; confirm to apply and commit locally)
You: Confirm write
Assistant: Committed locally as `save: SQLite WAL fails in read-only sandbox` (not pushed).
```

## High-frequency commands

| Entry | Kind | Purpose |
|---|---|---|
| `/kb:ask <question>` | Skill | Read-only search over `wiki/`; answers with citations and `current` / `outdated` / `disputed` status |
| `/kb:save [note]` | Skill | Extract lesson from current session → redaction & contract preview → apply & local commit after confirmation |
| `/kb:compile` | Skill | Batch-process `inbox/` backlog, Claude session candidates, and `delegate` feedback snapshots |
| `/kb:lint` | Skill | Group broken links, orphan pages, stale notes, and backlog; 3 safe auto-fixes (optional semantic lint) |
| `kb.py doctor` | CLI | Check config, vault readability, Python version, and local redaction rule files |
| `kb.py init` | CLI | Create missing `SCHEMA.md`, `index.md`, `log.md`, `inbox/`, `raw/`, `wiki/`, and `templates/` |
| `kb.py check` | CLI | Read-only check of 13 contract rules, `inbox/`/`raw/` immutability, and redaction |
| `kb.py redact` | CLI | Run alias substitution and sensitive scan on a draft or stdin (`--apply-aliases`) |
| `kb.py commit-pending` | CLI | Complete a pending commit in terminal when Codex sandbox blocks writing to `.git` |

> All core CLI commands support `--json` output with uniform exit codes: `0` success/hits found, `1` validation/redaction/write failure (or zero hits in `ask`), `2` config/usage error, `3` preview fingerprint mismatch.

## Position in the haigeerlab AI Harness

- **Standalone ready**: `kb` has zero required runtime dependencies on any other plugin and works independently in any repo.
- **Role in the Harness**: Serves as **Slot 0 (pre-work pitfall lookup)** and **Slot 4 (post-work knowledge capture)** in the [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) 5-slot workflow. KB can read [delegate-plugin](https://github.com/haigeerlab/delegate-plugin) results without modifying them and save local snapshots for compilation.
- **Sibling repositories**:
  - [autopilot-hub](https://github.com/haigeerlab/autopilot-hub) (Governance core: single-file setup, gates, and `solo-release`)
  - [delegate-plugin](https://github.com/haigeerlab/delegate-plugin) (Slot 3: cross-vendor read-only review & scoped delegation)
  - [spec-guard-plugin](https://github.com/haigeerlab/spec-guard-plugin) (Slot 1 extension: multi-module capability maps and isolated specs)
  - [agent-relay](https://github.com/haigeerlab/agent-relay) (Low-frequency optional flank: single-Mac cross-host mailbox & `memo`)
  - Archived repositories (no longer active): [module-crew](https://github.com/haigeerlab/module-crew) (frozen archive) and `session-protocol` (local wire-contract archive).

## Local config, redaction & uninstalling

- **Built-in redaction & privacy boundary**: Every `save` / `compile` scans drafts for secrets, IPv4s, internal hostnames, emails, and your local `blocklist.txt`, and substitutes project codenames from `aliases.json`. Both sensitive config files stay locally under `~/.config/kb/` and are never committed to your vault.
- **Local config directory**: `~/.config/kb/config.json` stores the vault's absolute path (override with `KB_CONFIG` for isolated testing); run `kb.py config init-redaction --confirm` to scaffold `0600` rule templates.
- **Preview-then-confirm & JSON mode**: By default, `set-vault`, `init`, `save`, `compile`, and `lint fix` require `--confirm` to apply changes. `save auto` requires `auto_save: true`. All core commands support `--json`.
- **Git identity prerequisite**: If `user.useConfigOnly = true` and `includeIf` are enabled globally, keep your vault under a covered directory (e.g., `~/projects/`) so local commits succeed.
- **Uninstalling**: Uninstalling the plugin (`claude plugin uninstall kb@kb-marketplace`, `codex plugin remove kb@kb-marketplace`, `agy plugin uninstall kb`) **never deletes your vault or `~/.config/kb/config.json`**; see [CLI and Operations Reference](docs/cli-reference.md#卸载) (in Chinese) for full commands.

## Further documentation & contributing

- **Core design & specs (in Chinese)**: [PRD](docs/PRD.md) · [Architecture](docs/ARCHITECTURE.md) · [Glossary](docs/GLOSSARY.md) · [Flows & States](docs/FLOWS-AND-STATES.md) · [ADRs](docs/decisions/README.md)
- **Full CLI flags, JSON schemas, redaction rules, candidate queue, and lint specs**: [CLI and Operations Reference](docs/cli-reference.md) (in Chinese)
- **Built-in plugin references & external contract**: [Setup & doctor guide](plugins/kb/references/setup-and-doctor.md) · [Interface contract (`interface.json`)](plugins/kb/references/interface.md) (in Chinese)
- **Contributing & validation**: [Contributing guide](CONTRIBUTING.en.md) ([简体中文](CONTRIBUTING.md)) · [Security policy](SECURITY.md) · [Changelog](CHANGELOG.md)

> **Reader scope note**: End users only need this page, `docs/`, and `plugins/kb/references/`; `spec/` holds active internal module contracts.

## License

[MIT](LICENSE)
