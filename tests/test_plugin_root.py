import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
REFERENCE = ROOT / "plugins/kb/references/locate-plugin-root.md"
SKILL = ROOT / "plugins/kb/references/setup-and-doctor.md"
SAVE_SKILL = ROOT / "plugins/kb/skills/save/SKILL.md"


def bash_blocks(path):
    return re.findall(r"```bash\n(.*?)\n```", path.read_text(encoding="utf-8"), re.DOTALL)


class PluginRootTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.bin = self.base / "bin"
        self.bin.mkdir()
        self.first = self.base / "Claude 插件"
        self.second = self.base / "Codex 插件"
        self.third = self.base / "AGY 插件"
        self.home = self.base / "home"
        self.first.mkdir()
        self.second.mkdir()
        self.third.mkdir()
        self.home.mkdir()
        self.env = dict(os.environ, KB_CONFIG=str(self.base / "config.json"), HOME=str(self.home))
        self.env.pop("CLAUDE_PLUGIN_ROOT", None)
        self.env.pop("PLUGIN_ROOT", None)
        self.env.pop("ANTIGRAVITY_CONVERSATION_ID", None)
        self.env.pop("ANTIGRAVITY_LS_ADDRESS", None)
        self.env["PATH"] = str(self.bin) + os.pathsep + self.env.get("PATH", "")
        self.fake_codex({"installed": []})
        self.fake_agy([])

    def fake_codex(self, data, exit_code=0):
        script = self.bin / "codex"
        script.write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            "assert sys.argv[1:] == ['plugin', 'list', '--available', '--json']\n"
            f"print({json.dumps(data, ensure_ascii=False)!r})\n"
            f"sys.exit({exit_code})\n", encoding="utf-8",
        )
        script.chmod(0o755)

    def fake_agy(self, data, exit_code=0):
        script = self.bin / "agy"
        script.write_text(
            f"#!{sys.executable}\nimport json, sys\n"
            "assert sys.argv[1:] == ['plugin', 'list', '--json']\n"
            f"print({json.dumps(data, ensure_ascii=False)!r})\n"
            f"sys.exit({exit_code})\n", encoding="utf-8",
        )
        script.chmod(0o755)

    def locate(self):
        blocks = bash_blocks(REFERENCE)
        self.assertEqual(len(blocks), 1)
        return subprocess.run(
            ["/bin/bash", "-c", blocks[0] + '\nprintf "%s\\n" "$ROOT"'],
            env=self.env, cwd=self.base, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )

    def test_claude_root_takes_priority(self):
        self.env.update(CLAUDE_PLUGIN_ROOT=str(self.first), PLUGIN_ROOT=str(self.second))
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.first))

    def test_plugin_root_fallback(self):
        (self.second / "scripts").mkdir(parents=True)
        (self.second / "scripts/kb.py").write_text("", encoding="utf-8")
        self.env.update(CLAUDE_PLUGIN_ROOT="", PLUGIN_ROOT=str(self.second))
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.second))

    def test_foreign_plugin_root_env_is_ignored(self):
        self.fake_agy([{"name": "kb", "enabled": True, "path": str(self.third)}])
        self.env.update(PLUGIN_ROOT=str(self.first), ANTIGRAVITY_CONVERSATION_ID="conv-1")
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.third))

    def test_fake_codex_selects_installed_enabled_kb(self):
        self.fake_codex({"installed": [
            {"name": "other", "installed": True, "enabled": True, "source": {"path": str(self.first)}},
            {"name": "kb", "installed": False, "enabled": True, "source": {"path": str(self.first)}},
            {"name": "kb", "installed": True, "enabled": False, "source": {"path": str(self.first)}},
            {"name": "kb", "installed": True, "enabled": True, "source": "invalid"},
            {"name": "kb", "installed": True, "enabled": True, "source": {"path": str(self.second)}},
        ]})
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.second))

    def test_all_sources_fail(self):
        result = self.locate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("kb 无法定位插件根目录", result.stderr)
        self.assertIn("没有列出已启用且带路径的 kb", result.stderr)
        self.assertEqual(result.stdout, "")

    def test_no_codex_executable_fails(self):
        (self.bin / "codex").unlink()
        (self.bin / "agy").unlink()
        self.env["PATH"] = str(self.bin)
        result = self.locate()
        self.assertEqual(result.returncode, 2)
        self.assertIn("也没有 codex 可查询", result.stderr)
        self.assertIn("也没有 agy 可查询", result.stderr)

    def test_fake_agy_selects_enabled_kb(self):
        self.fake_agy([
            {"name": "other", "enabled": True, "path": str(self.first)},
            "invalid",
            {"name": "kb", "enabled": True, "path": str(self.third)},
        ])
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.third))

    def test_fake_agy_disabled_kb_does_not_fallback_to_home(self):
        fallback = self.home / ".gemini/config/plugins/kb"
        (fallback / "scripts").mkdir(parents=True)
        (fallback / "scripts/kb.py").write_text("", encoding="utf-8")
        self.fake_agy([{"name": "kb", "enabled": False, "path": str(fallback)}])
        result = self.locate()
        self.assertEqual(result.returncode, 2)
        self.assertIn("agy 中 kb 已禁用", result.stderr)

    def test_malformed_agy_output_falls_back_to_home_or_fails(self):
        script = self.bin / "agy"
        script.write_text("#!/bin/sh\nprintf '%s' '{broken'\nexit 1\n", encoding="utf-8")
        script.chmod(0o755)
        result = self.locate()
        self.assertEqual(result.returncode, 2)
        self.assertIn("agy plugin list 查询失败", result.stderr)

    def test_agy_default_home_fallback_when_agy_missing(self):
        (self.bin / "codex").unlink()
        (self.bin / "agy").unlink()
        self.env["PATH"] = str(self.bin)
        fallback = self.home / ".gemini/config/plugins/kb"
        (fallback / "scripts").mkdir(parents=True)
        (fallback / "scripts/kb.py").write_text("", encoding="utf-8")
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(fallback))

    def test_agy_session_prefers_agy_over_codex(self):
        self.fake_codex({"installed": [
            {"name": "kb", "installed": True, "enabled": True, "source": {"path": str(self.second)}},
        ]})
        self.fake_agy([
            {"name": "kb", "enabled": True, "path": str(self.third)},
        ])
        self.env["ANTIGRAVITY_CONVERSATION_ID"] = "conv-1"
        result = self.locate()
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), str(self.third))

        self.env.pop("ANTIGRAVITY_CONVERSATION_ID", None)
        result_codex = self.locate()
        self.assertEqual(result_codex.returncode, 0, result_codex.stderr)
        self.assertEqual(result_codex.stdout.strip(), str(self.second))

    def test_malformed_codex_output_fails(self):
        script = self.bin / "codex"
        script.write_text("#!/bin/sh\nprintf '%s' '{broken'\nexit 1\n", encoding="utf-8")
        script.chmod(0o755)
        result = self.locate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("无法解析", result.stderr)

    def test_nonexistent_environment_root_fails(self):
        self.env["CLAUDE_PLUGIN_ROOT"] = str(self.base / "missing")
        result = self.locate()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("插件根目录不存在", result.stderr)

    def test_skill_references_shared_resolver(self):
        skill_text = SKILL.read_text(encoding="utf-8")
        save_text = SAVE_SKILL.read_text(encoding="utf-8")
        self.assertIn("references/locate-plugin-root.md", skill_text)
        self.assertNotIn('ROOT="${CLAUDE_PLUGIN_ROOT}"', skill_text)
        frontmatter = save_text.split("---", 2)[1]
        fields = re.findall(r"^(\w+):", frontmatter, re.MULTILINE)
        self.assertEqual(fields, ["name", "description"])
        self.assertIn('python3 -B "$ROOT/scripts/kb.py" doctor', skill_text)

    def test_every_skill_references_shared_resolver_and_portable_frontmatter(self):
        skills = sorted((ROOT / "plugins/kb/skills").glob("*/SKILL.md"))
        self.assertEqual([s.parent.name for s in skills], ["ask", "compile", "lint", "save"])
        self.assertLessEqual(sum(s.stat().st_size for s in skills), 8500)
        for skill in skills:
            with self.subTest(skill=skill.parent.name):
                text = skill.read_text(encoding="utf-8")
                fields = re.findall(r"^(\w+):", text.split("---", 2)[1], re.MULTILINE)
                self.assertEqual(fields, ["name", "description"])
                self.assertIn("references/locate-plugin-root.md", text)
                self.assertNotIn('ROOT="${CLAUDE_PLUGIN_ROOT}"', text)

    def test_skill_blocks_run_doctor(self):
        config = Path(self.env["KB_CONFIG"])
        config.write_text(json.dumps({"version": 1, "vault": str(self.base)}), encoding="utf-8")
        self.env["CLAUDE_PLUGIN_ROOT"] = str(ROOT / "plugins/kb")
        script = "\n".join([bash_blocks(REFERENCE)[0], bash_blocks(SKILL)[0]])
        result = subprocess.run(
            ["/bin/bash", "-c", script],
            env=self.env, cwd=self.base, text=True,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn(str(self.base), result.stdout)
        self.assertIn("自检通过", result.stdout)


if __name__ == "__main__":
    unittest.main()
