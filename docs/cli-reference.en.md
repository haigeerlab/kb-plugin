# kb CLI and Operations Reference

[简体中文](cli-reference.md) | English

This reference consolidates local-clone installation and cache refreshing, full `kb.py` CLI options, JSON schemas, exit codes, the three redaction configuration files, `.kb-pending.json` commit recovery, candidate queues, automatic session capture, read-only `delegate` feedback collection, deterministic and semantic lint details, and uninstallation steps.

## Local-source installation & cache refresh

When installing from a local checkout, replace `/absolute/path/kb-plugin` with the absolute path to your clone:

- **Claude Code**:
  ```bash
  claude plugin marketplace add /absolute/path/kb-plugin
  claude plugin install kb@kb-marketplace
  ```
  A local directory marketplace reads `plugins/kb` directly from the repository; open a new session after changes.
- **Codex**:
  ```bash
  codex plugin marketplace add /absolute/path/kb-plugin
  codex plugin add kb@kb-marketplace
  ```
  Codex copies the plugin into its cache (`~/.codex/plugins/cache/kb-marketplace/kb/<version>`). After editing skills, rerun `codex plugin add kb@kb-marketplace` to refresh the cache, then open a new session (`codex plugin marketplace upgrade` refreshes Git-sourced marketplaces only).
- **Antigravity (AGY)**:
  ```bash
  agy plugin install /absolute/path/kb-plugin/plugins/kb
  ```
  Local installation copies the plugin to `~/.gemini/config/plugins/kb` (manifest at `plugins/kb/.antigravity-plugin/plugin.json`). Rerun the install command after skill edits (or reopen a session if symlinked).

## Diagnostics & vault location (`doctor` / `config set-vault`)

Replace `<plugin-root>` with the installed `plugins/kb` directory (or `plugins/kb` inside the clone):

```bash
python3 -B <plugin-root>/scripts/kb.py doctor
python3 -B <plugin-root>/scripts/kb.py doctor --json
```

- `doctor` checks the config file, whether the vault directory exists and is readable, and Python ≥ 3.9 without performing knowledge operations.
- It checks only whether local `blocklist.txt` and `aliases.json` exist (missing files yield `level: "warn"` without failing `ok` or the exit code) and does not read their rules.
- Exit codes: `0` ok, `1` self-check found issues, `2` configuration or usage error.

### Configure vault location

Default configuration file: `~/.config/kb/config.json`:

```json
{
  "version": 1,
  "vault": "/absolute/path/vault"
}
```

The vault directory must already exist; preview first, then pass `--confirm` to write:

```bash
python3 -B <plugin-root>/scripts/kb.py config set-vault /absolute/path/vault
python3 -B <plugin-root>/scripts/kb.py config set-vault /absolute/path/vault --confirm
```

- Preview writes nothing; relative paths passed explicitly to `set-vault` are resolved to absolute paths before saving.
- `doctor` reads only absolute paths from config and never guesses from the current working directory.
- Override config path for tests with `export KB_CONFIG="/tmp-dir/kb-config.json"`.
- JSON outputs: `doctor` returns `{ok, config, vault, checks, error}`; `set-vault` returns `{ok, config, content, written, error}` (`error` is reported in Chinese on failure).

### Git identity requirement

`save`, `compile`, and `lint fix` make local commits inside the vault, so the vault directory must resolve a Git author identity. If `user.useConfigOnly = true` is set globally and identity is applied via `includeIf "gitdir:…"`, place the vault under a directory covered by that rule (for example `~/projects/`). Otherwise writes succeed while commits fail with `Author identity unknown` (written files are preserved).

## Initialization & contract check (`init` / `check`)

```bash
python3 -B <plugin-root>/scripts/kb.py init
python3 -B <plugin-root>/scripts/kb.py init --confirm
```

- Always preview creation/skip lists and whether `git init` will run, report verbatim, and wait for explicit confirmation before passing `--confirm` (see [setup-and-doctor.md](../plugins/kb/references/setup-and-doctor.md)).
- `init` creates only missing files/directories (`SCHEMA.md`, `index.md`, `log.md`, `inbox/`, `raw/`, five `wiki/` subdirectories, five `templates/`) and runs `git init` only if the vault lacks its own Git repo (local timezone dates).
- `init --json` returns `{ok, vault, create, skip, git_init, written, error}` (directories end with `/`). Exit codes: `0` ok, `2` error.

Read-only contract validation:

```bash
python3 -B <plugin-root>/scripts/kb.py check
python3 -B <plugin-root>/scripts/kb.py check --json
python3 -B <plugin-root>/scripts/kb.py check wiki/pitfalls/example.md wiki/decisions
```

- Paths resolve relative to the configured vault root. Passing specific paths limits page checks while `schema`, `index`, `log`, and `immutable` still run globally.
- Exit codes: `0` clean, `1` contract violations, `2` config/usage error. `--json` returns `{ "ok": true, "findings": [] }` (`code`, `path`, `line`, `message`).
- Body text uses relative Markdown links (disable "Use [[Wiki links]]" in Obsidian). Outdated or disputed conclusions sit inside `outdated` / `disputed` annotation blocks (validated inside blocks too). Committed originals under `inbox/` or `raw/` trigger `immutable` if edited or deleted.

## Redact before writing (`redact` / `config init-redaction`)

```bash
python3 -B <plugin-root>/scripts/kb.py redact /tmp-dir/draft.md
python3 -B <plugin-root>/scripts/kb.py redact /tmp-dir/draft.md --json
cat /tmp-dir/draft.md | python3 -B <plugin-root>/scripts/kb.py redact -
python3 -B <plugin-root>/scripts/kb.py redact /tmp-dir/draft.md --apply-aliases
```

- `redact` applies local project alias substitutions first, then scans secrets/credentials, IPv4, internal hostnames, email addresses, and the local blocklist (including code blocks; no entropy detection; excludes placeholders, doc example IPs, and `example.com`/`example.org`/`example.net`).
- Exit codes: `0` clean, `1` sensitive findings or invalid allowlist format, `2` config/usage/read error. Stdin uses `<stdin>`; vault files use vault-relative paths for allowlist matching.
- `--json` returns `{ok, replaced, findings}` (`code: "redaction"`, `category`, `path`, `line`, `column`, `masked`; 1-based positions after alias substitution).
- `--apply-aliases` (mutually exclusive with `--json`) writes safe text to stdout and replacement count to stderr; if findings remain, stdout is empty and exit code is `1`.

### Three redaction config files

| File | Location, format & purpose |
|---|---|
| `blocklist.txt` | Default `~/.config/kb/blocklist.txt`; one term per line (`#` comments ignored); case-insensitive substring match for company/customer/brand names; local only, never committed |
| `aliases.json` | Default `~/.config/kb/aliases.json`, e.g. `{"real name": "proj-example"}`; case-sensitive literal match, longest-first, non-recursive; syntax errors exit `2`; local only |
| `redaction-allow.txt` | At vault root (committed to Git); `relative-path SHA-256-first-16-hex # note` (UTF-8 hash of full matched fragment); stores hashes only, matched strictly per path and content |

- `blocklist.txt` and `aliases.json` follow the directory of `KB_CONFIG`; missing files are treated as empty.
- Run `kb.py config init-redaction [--confirm] [--json]` to scaffold missing local rule templates (`0600` files, `0700` dir; skips existing files and symlinks).
- `kb check` scans `inbox/`, `raw/`, `wiki/`, `index.md`, and `log.md` raw text against blocklist and allowlist (no alias substitution; excludes templates and `SCHEMA.md`).

## Saving lessons & commit recovery (`save` / `commit-pending`)

Flow: **outside draft directory → `save preview` → explicit user confirmation → `save apply --confirm <fingerprint>`**. A draft directory mirrors vault paths and must contain exactly one new file under `inbox/`, plus optional new/modified files under `wiki/`, `index.md`, and `log.md` (edits to existing `inbox/` or `raw/`, symlinks, `..` traversal, and deletions are forbidden).

```bash
python3 -B <plugin-root>/scripts/kb.py save preview /tmp-dir/kb-save-draft
python3 -B <plugin-root>/scripts/kb.py save apply /tmp-dir/kb-save-draft --confirm <fingerprint>
```

- `preview` substitutes aliases, scans redaction, and runs full checks on a temporary Git-history overlay, returning changed files, unified diff, replacement count, and a 16-char fingerprint. `apply` re-validates fingerprint (any HEAD, working-tree, draft, or substituted-content change invalidates it), writes atomically, stages only this run's files, and commits locally as `save: <title>` (never pushes).
- `--json`: `preview` returns `{ok, fingerprint, created, modified, diff, replaced_aliases, findings}`; `apply` returns `{ok, commit, created, modified, findings}`. Exit codes: `0` ok, `1` validation/redaction/write/commit failure (including dirty working tree), `2` usage/config error, `3` fingerprint mismatch.

### Recovering a failed commit (`commit-pending`)

If `save apply`, `compile apply`, or `lint fix apply` wrote files but `git add` / `commit` failed, files and staging stay intact and `.kb-pending.json` is written at the vault root (blocking further writes until resolved):

```bash
python3 -B <plugin-root>/scripts/kb.py commit-pending
python3 -B <plugin-root>/scripts/kb.py commit-pending --json
```

When running in a Codex sandbox where `.git` is read-only, hand the `commit-pending` command from the error message to the user rather than running manual `git add`/`commit`. Exit codes: `0` committed, `1` verification/commit failed, `2` no pending record, corrupt record, or usage/config error. JSON returns `{ok, commit, files, findings, error}`.

## Batch compiling, candidate queue & auto-capture (`compile` / `candidates` / `capture`)

### Candidate queue (`candidates`)

Stored by default at `~/.local/state/kb/candidates.jsonl` (override parent dir with `KB_STATE_DIR`; never stored in vault Git):

```json
{"id":"0123456789ab","session_id":"session-id","transcript_path":"/absolute/path/session.jsonl","cwd":"/absolute/path/project","reason":"contains lessons to compile","ended_at":"2026-11-19T16:00:00+08:00","status":"pending"}
```

- `id` is the first 12 hex chars of SHA-256(`session_id`). Statuses: `pending`, `compiled`, `dropped`, `expired`. Items > 25 days old show as expiring soon; missing transcripts auto-expire on `list`.

```bash
python3 -B <plugin-root>/scripts/kb.py candidates add --session-id <id> --transcript /absolute/path/session.jsonl --cwd /absolute/path/project --reason "lesson"
python3 -B <plugin-root>/scripts/kb.py candidates list --json
python3 -B <plugin-root>/scripts/kb.py candidates show <candidate-id> --max-chars 40000
python3 -B <plugin-root>/scripts/kb.py candidates mark <candidate-id> --status compiled|dropped
```

- `show` supports Claude Code JSONL and `delegate` snapshots, strips system injections, masks secrets/blocklist terms, and keeps the trailing 40000 chars by default. Exit codes: `0` ok, `1` operation failure, `2` usage/config error.

### Batch compilation (`compile`)

```bash
python3 -B <plugin-root>/scripts/kb.py compile preview /tmp-dir/compile-draft --json
python3 -B <plugin-root>/scripts/kb.py compile apply /tmp-dir/compile-draft --confirm <fingerprint> --json
```

Three-step flow with two user confirmations (list selection → batch preview → sequential per-item `compile: <title>` commits): backlog items use 0 new `inbox/` files (`raw` points to existing inbox); session candidates create 1 new `inbox/` excerpt (≥ 2 rejected; 0 inbox with 0 wiki changes rejected). Re-preview later items after an earlier commit advances HEAD.

### `SessionEnd` auto-capture (`capture` / `set-capture`)

- `plugins/kb/hooks/hooks.json` targets **Claude Code only** (Codex does not collect; AGY lacks `SessionEnd` and silently skips).
- Records only session ID, transcript path, working directory, and end reason—**never copies transcript content**, calls models, or accesses the network. Defaults: `session_capture: true`, `capture_min_user_messages: 2`, `capture_ignore_dirs: []` (matched on full path components).
- Hook always exits `0` silently (5s timeout) and logs anomalies to `${KB_STATE_DIR:-~/.local/state/kb}/capture.log` (rotates above 1 MB).

```bash
python3 -B <plugin-root>/scripts/kb.py capture status [--json]
python3 -B <plugin-root>/scripts/kb.py config set-capture --enabled true --min-user-messages 3 --ignore-dir /project/exclude --confirm
```

### Read-only `delegate` feedback collection

The Claude Code `SessionEnd` hook and manual `scan-delegate` inspect `${KB_DELEGATE_DIR:-${TMPDIR:-/tmp}/delegate}` **read-only** for `schema: 1` `run`/`resume`/`continue` results (`done`/`failed`/`timeout`/`unmarked`/`unreaped`/`empty`, latest per `chainRoot`, respecting `delegate_min_answer_bytes` default 200 unless a command failed) and store snapshots at `${KB_STATE_DIR:-~/.local/state/kb}/delegate/<runId>.json` (failed commands truncated at 300 chars, answers at 20000 chars) as `source: delegate` candidates:

```bash
python3 -B <plugin-root>/scripts/kb.py candidates scan-delegate [--json]
```

Configure `"delegate_capture": true` and `"delegate_min_answer_bytes": 200` (`0` disables short-answer filtering) in `config.json`.

## Search & lint details (`ask` / `lint`)

### Read-only search (`ask search`)

```bash
python3 -B <plugin-root>/scripts/kb.py ask search cache plugin --json
python3 -B <plugin-root>/scripts/kb.py ask search dispatch cost --limit 5
```

- Case-insensitive literal match over `wiki/` body and code blocks (any term matches); labels each hit `current`, `outdated`, or `disputed` (`status: superseded` marks the whole page `outdated` and returns the superseding page); boosts title and `index.md` matches; defaults to 10 pages, 20 hit lines/page.
- Exit codes: `0` hits found, `1` no hits (`--json` still valid JSON), `2` config/usage error. External contract: [interface.json](../plugins/kb/interface.json) (`1.0`) and [interface.md](../plugins/kb/references/interface.md).

### Deterministic lint & safe fixes (`lint` / `lint fix`)

```bash
python3 -B <plugin-root>/scripts/kb.py lint [--json] [--stale-days 180]
python3 -B <plugin-root>/scripts/kb.py lint fix preview --json
python3 -B <plugin-root>/scripts/kb.py lint fix apply --confirm <fingerprint> --json
```

- Prints terminal-only grouped report (broken navigation → content reliability → format → maintenance hints: orphan pages excluding `project`, stale `current` pages > `--stale-days` [180 default], unreferenced `inbox/` backlog, and scale metrics at 300 wiki pages / 40960 bytes `index.md`).
- `lint fix` handles three safe draft types only: adding missing `wiki/` pages to `index.md`, removing dangling `index.md` lines, and fixing broken vault-internal links when a single unambiguous `wiki/` filename matches. Modifies only `index.md`, `log.md`, and existing `wiki/` pages, committing `lint: 安全修复 N 处`. Exit codes: `lint` `0`/`1`/`2`; `lint fix` `0`/`1`/`2`/`3`.

### Optional semantic lint (`semantic-pack` / `semantic-verify`)

```bash
python3 -B <plugin-root>/scripts/kb.py lint semantic-pack [--today YYYY-MM-DD]
python3 -B <plugin-root>/scripts/kb.py lint semantic-verify /tmp-dir/findings.json --json
```

- `semantic-pack` extracts up to 4000 chars per page (≤ 60000 bytes total UTF-8 JSON, oldest `updated` first, up to 30 contradiction pairs).
- Model-produced findings (`contradiction` / `stale` / `missing-page` / `promote`) are checked by `semantic-verify` (accepts `-` for stdin) against verbatim quotes in current-conclusion sections and masked against blocklist/secrets. Produces a report only—never edits the vault or `log.md`. Exit codes: `0` all accepted, `1` some rejected, `2` input/config/usage error.

## Uninstall

```bash
# Claude Code
claude plugin uninstall kb@kb-marketplace
claude plugin marketplace remove kb-marketplace

# Codex
codex plugin remove kb@kb-marketplace
codex plugin marketplace remove kb-marketplace

# Antigravity (AGY)
agy plugin uninstall kb
```

Open a new session after uninstalling. Host uninstall **never deletes your vault or `~/.config/kb/config.json`** (or the file at `KB_CONFIG`); remove them manually if no longer needed.
