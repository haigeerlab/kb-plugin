#!/usr/bin/env python3
"""Incremental code/test hygiene and size-ratio checker for kb-plugin.

Pure Python 3.9+ stdlib. Supports `--diff` (default ratchet on changed files)
and `--all` (full scan with src/test line stats).
"""
from __future__ import annotations

import argparse
from pathlib import Path
import subprocess
import sys

DEFAULT_SRC_MAX = 500
DEFAULT_TEST_MAX = 600
SRC_PREFIX = "plugins/kb/scripts/"
VENDOR_PREFIX = "plugins/kb/scripts/vendor/"


def classify_managed(rel_posix: str) -> str | None:
    """Return 'src', 'test', or None for a repository-relative POSIX path."""
    if not rel_posix.endswith(".py"):
        return None
    if rel_posix.startswith(SRC_PREFIX) and not rel_posix.startswith(VENDOR_PREFIX):
        return "src"
    path = Path(rel_posix)
    if path.parts and path.parts[0] == "tests" and path.name.startswith("test_"):
        return "test"
    return None


def _git_lines(repo: Path, *args: str) -> list[str] | None:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    if proc.returncode != 0:
        return None
    return [line for line in proc.stdout.splitlines() if line]


def _resolve_base_ref(repo: Path, explicit_base: str | None) -> str | None:
    candidates = [explicit_base] if explicit_base else ["origin/main", "main"]
    for ref in candidates:
        if _git_lines(repo, "rev-parse", "--verify", "--quiet", ref) is not None:
            return ref
    return None


def collect_diff_files(repo: Path, base: str | None) -> tuple[list[tuple[Path, str]], bool]:
    """Collect changed/untracked managed files; returns (items, base_resolved)."""
    paths: set[str] = set()
    ref = _resolve_base_ref(repo, base)
    base_resolved = False
    if ref is not None:
        mb = _git_lines(repo, "merge-base", "HEAD", ref)
        if mb:
            base_resolved = True
            for cmd in (
                ("diff", "--name-only", "--no-renames", mb[0], "HEAD"),
                ("diff", "--name-only", "--no-renames", "HEAD"),
            ):
                paths.update(_git_lines(repo, *cmd) or ())
    if not base_resolved:
        for cmd in (
            ("diff", "--name-only", "--no-renames"),
            ("diff", "--cached", "--name-only", "--no-renames"),
        ):
            paths.update(_git_lines(repo, *cmd) or ())
    paths.update(_git_lines(repo, "ls-files", "--others", "--exclude-standard") or ())

    items: list[tuple[Path, str]] = []
    for rel in sorted(paths):
        kind = classify_managed(rel)
        full = repo / rel
        if kind and full.is_file():
            items.append((full, kind))
    return items, base_resolved


def collect_all_files(repo: Path) -> list[tuple[Path, str]]:
    """Collect all managed source and test files under the repository."""
    items: list[tuple[Path, str]] = []
    for base_dir in (repo / "plugins" / "kb" / "scripts", repo / "tests"):
        if not base_dir.is_dir():
            continue
        for full in sorted(base_dir.rglob("*.py")):
            rel = full.relative_to(repo).as_posix()
            kind = classify_managed(rel)
            if kind:
                items.append((full, kind))
    return items


def count_lines(path: Path) -> int:
    with path.open("r", encoding="utf-8", errors="replace") as fh:
        return sum(1 for _ in fh)


def format_violations(
    violations: list[tuple[str, str, int, int]],
    *,
    warn_only: bool,
) -> str:
    header = "WARN_ONLY: hygiene threshold exceeded" if warn_only else "hygiene: threshold exceeded"
    lines = [header]
    for rel, kind, actual, limit in violations:
        lines.append(f"- {rel}: {actual} lines > max {limit} ({kind})")
    lines.append(
        "Why: Oversized modules and tests inflate AI context windows and encourage copy-paste bloat."
    )
    lines.append(
        "How to fix: Split large source modules into focused helpers (see plugins/kb/scripts/kblib/writer.py), "
        "or consolidate repetitive test cases using self.subTest (see tests/test_ask.py)."
    )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check line budgets and src/test ratio.")
    parser.add_argument("--repo", default=str(Path(__file__).resolve().parents[1]))
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--diff", action="store_true", help="Scan changed managed files only (default).")
    mode.add_argument("--all", action="store_true", help="Scan all managed files and print stats.")
    parser.add_argument("--base", default=None, help="Base git ref for --diff mode.")
    parser.add_argument("--warn-only", action="store_true", help="Exit 0 even on violations.")
    parser.add_argument("--max-src-lines", type=int, default=DEFAULT_SRC_MAX)
    parser.add_argument("--max-test-lines", type=int, default=DEFAULT_TEST_MAX)
    args = parser.parse_args(argv)

    repo = Path(args.repo).resolve()
    if not repo.is_dir():
        print(f"hygiene: repo not found: {repo}", file=sys.stderr)
        return 2

    if args.all:
        items = collect_all_files(repo)
    else:
        items, base_resolved = collect_diff_files(repo, args.base)
        if not items:
            suffix = "" if base_resolved else " (working tree only)"
            print(f"hygiene(--diff): SKIPPED (no managed Python files changed{suffix})")
            return 0

    src_lines = src_files = test_lines = test_files = 0
    violations: list[tuple[str, str, int, int]] = []
    for full, kind in items:
        n = count_lines(full)
        rel = full.relative_to(repo).as_posix()
        limit = args.max_src_lines if kind == "src" else args.max_test_lines
        if kind == "src":
            src_lines += n
            src_files += 1
        else:
            test_lines += n
            test_files += 1
        if n > limit:
            violations.append((rel, kind, n, limit))

    if args.all:
        ratio = f"{(test_lines / src_lines):.2f}x" if src_lines else "n/a"
        print(
            f"hygiene stats: src={src_lines} lines ({src_files} files), "
            f"tests={test_lines} lines ({test_files} files), test/src ratio={ratio}"
        )

    if violations:
        print(format_violations(violations, warn_only=args.warn_only))
        return 0 if args.warn_only else 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
