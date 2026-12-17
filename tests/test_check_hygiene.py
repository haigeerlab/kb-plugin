from __future__ import annotations

import importlib.util
import io
from contextlib import redirect_stdout
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / 'scripts' / 'check_hygiene.py'


def load_module():
    spec = importlib.util.spec_from_file_location('check_hygiene', MODULE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def write_lines(path: Path, count: int, prefix: str = 'x = 1') -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    body = '\n'.join(f'{prefix}  # {i}' for i in range(1, count + 1)) + '\n'
    path.write_text(body, encoding='utf-8')


def init_git_repo(root: Path) -> None:
    subprocess.run(['git', 'init', '-b', 'main'], cwd=root, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(['git', 'config', 'user.email', 'test@example.com'], cwd=root, check=True)
    subprocess.run(['git', 'config', 'user.name', 'Test User'], cwd=root, check=True)


def git_commit_all(root: Path, message: str) -> None:
    subprocess.run(['git', 'add', '.'], cwd=root, check=True)
    subprocess.run(['git', 'commit', '-m', message], cwd=root, check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)


class CheckHygieneTest(unittest.TestCase):
    def run_cli(self, *args: str) -> tuple[int, str]:
        mod = load_module()
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = mod.main(list(args))
        return rc, buf.getvalue()

    def test_all_passes_for_small_files_and_exempts_vendor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_lines(root / 'plugins/kb/scripts/kblib/small.py', 100)
            write_lines(root / 'tests/test_small.py', 120)
            write_lines(root / 'plugins/kb/scripts/vendor/upstream.py', 700)

            rc, out = self.run_cli('--repo', str(root), '--all')
            self.assertEqual(rc, 0, out)
            self.assertIn('hygiene stats: src=100 lines (1 files), tests=120 lines (1 files), test/src ratio=1.20x', out)

    def test_oversized_files_fail_with_actionable_remediation(self):
        cases = [
            ('src', 'plugins/kb/scripts/kblib/big.py', 501, ('big.py', 'Why:', 'How to fix:', 'writer.py')),
            ('test', 'tests/test_big.py', 601, ('test_big.py', 'Why:', 'How to fix:', 'subTest')),
        ]
        for label, rel, count, expected in cases:
            with self.subTest(case=label), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                write_lines(root / rel, count)
                rc, out = self.run_cli('--repo', str(root), '--all')
                self.assertEqual(rc, 1, out)
                for token in expected:
                    self.assertIn(token, out)

    def test_warn_only_exits_zero_and_exposes_marker(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            write_lines(root / 'plugins/kb/scripts/kblib/big.py', 505)
            rc, out = self.run_cli('--repo', str(root), '--all', '--warn-only')
            self.assertEqual(rc, 0, out)
            self.assertIn('WARN_ONLY', out)
            self.assertIn('big.py', out)

    def test_diff_ratchet_ignores_untouched_legacy_debt_and_catches_new_bloat(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            init_git_repo(root)
            write_lines(root / 'plugins/kb/scripts/kblib/legacy_big.py', 550)
            write_lines(root / 'tests/test_ok.py', 50)
            git_commit_all(root, 'init legacy')

            # No managed changes against main -> SKIPPED cleanly.
            rc_skip, out_skip = self.run_cli('--repo', str(root), '--diff', '--base', 'main')
            self.assertEqual(rc_skip, 0, out_skip)
            self.assertIn('SKIPPED', out_skip)

            # New oversized test triggers failure without complaining about untouched legacy_big.py.
            write_lines(root / 'tests/test_new_big.py', 620)
            rc_fail, out_fail = self.run_cli('--repo', str(root), '--diff', '--base', 'main')
            self.assertEqual(rc_fail, 1, out_fail)
            self.assertIn('test_new_big.py', out_fail)
            self.assertNotIn('legacy_big.py', out_fail)


if __name__ == '__main__':
    unittest.main()
