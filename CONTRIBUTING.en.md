# Contributing

[简体中文](CONTRIBUTING.md) | English

Thank you for helping improve `kb-plugin`. Start with the [README](README.en.md) and the [CLI and Operations Reference](docs/cli-reference.md) (in Chinese). The codebase uses Python 3.9+ standard library only with zero external runtime dependencies, and shell scripts stay compatible with macOS Bash 3.2.

## Privacy and safety boundaries

- Never commit machine-local paths, usernames, or plaintext credentials to this public repository.
- All tests and validation must use synthetic fixtures isolated via temporary `KB_CONFIG`, `KB_STATE_DIR`, and `KB_DELEGATE_DIR` environment variables. **Never read or write a real vault or `~/.config/kb/`.**
- Changes to redaction, check scripts, `scripts/validate.sh`, or `.github/` are T4 high-risk paths guarded by `autopilot/t4-guard` and require maintainer confirmation before merge (never auto-merged).

## Development validation

Run the unified check entry from the repository root:

```bash
# Everyday quick check (runs tests mapped to branch changes; falls back to full suite when unmapped):
bash scripts/validate.sh --quick
# Full pre-merge check (manifest check, local path check, parallel unit tests, slowest files):
bash scripts/validate.sh
```

To run the full `unittest` suite manually with isolated temporary directories:

```bash
kb_test_root=$(mktemp -d)
mkdir "$kb_test_root/delegate"
KB_CONFIG="$kb_test_root/config.json" KB_STATE_DIR="$kb_test_root/state" \
  KB_DELEGATE_DIR="$kb_test_root/delegate" python3 -m unittest discover -s tests -v
rm -rf "$kb_test_root"
python3 -B scripts/check-manifests.py
```

### What the test suite covers

- **Isolation**: Every test isolates real data via temporary `KB_CONFIG`, `KB_STATE_DIR`, and an empty `KB_DELEGATE_DIR` without installing plugins or touching real vaults.
- **Manifests & root resolution**: Uses stub `codex` and `agy` binaries (overriding `HOME` to test `~/.gemini/config/plugins/kb` fallback behavior); manifest-failure tests touch temporary copies only.
- **Vault contract & redaction**: Copies synthetic samples into temporary git repos covering all 13 check codes, evidence regressions, read-only validation, and non-overwriting `init`; redaction tests assemble fake secrets at runtime and verify vendored file/license SHA-256 checksums.
- **Core flows (`save` / `ask` / `lint`)**: Covers path allowlists, alias substitution, full-history checks, fingerprint invalidation, rollback and pending-commit recovery, region/code-block matching, `superseded` ranking, scale metrics, and 3 safe fix types.
- **Candidates, compile & session capture**: Covers deduplication, corrupt lines, 25-day expiration boundaries, `compile` 0/1/2-inbox rules, `SessionEnd` message filtering, log rotation, and 5 MB early-stop transcript scanning.

## Submitting changes & CI

`main` is branch-protected: direct pushes, force-pushes, and deletions are blocked; all changes enter via pull requests.

PR CI runs on `ubuntu-24.04` with Python 3.9 and Python 3.13:
- `bash scripts/validate.sh` (manifests, local paths, full unit test suite)
- `lint` (`ruff`, `shellcheck`, and static Bash 3.2 checks)
- `plugin validate` (`claude plugin validate --strict` and frontmatter validation)
- `rules` (`autopilot-hub` rule cards in enforce mode)

`CI required` is the single required status check on `main` and passes only when all upstream jobs succeed using synthetic fixtures.

## License

Released under the [MIT License](LICENSE).
