import json
import os
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from vault_support import VaultTestCase


class AutoSaveTests(VaultTestCase):
    def setUp(self):
        super().setUp()
        self.state_dir = self.base / 'state'
        self.env['KB_STATE_DIR'] = str(self.state_dir)
        self.env['KB_DELEGATE_DIR'] = str(self.base / 'delegate')
        self.git('config', 'user.name', 'Auto Save Tests')
        self.git('config', 'user.email', 'autosave@example.invalid')
        self.git('config', 'core.hooksPath', '/dev/null')
        self.git('config', 'commit.gpgsign', 'false')

    def set_auto_save(self, enabled):
        data = json.loads(self.config.read_text(encoding='utf-8'))
        data['auto_save'] = enabled
        self.config.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def make_draft(
        self,
        name='draft-1',
        slug='auto-example',
        title='自动保存示例',
        fact='当前方案已经通过回归验证。',
        *,
        status='current',
        superseded_by=None,
        modify_project=False,
        modify_existing_pitfall=False,
        extra_files=None,
        secret=None,
        missing_section=False,
        bad_evidence=False,
    ):
        draft = self.base / name
        draft.mkdir(parents=True, exist_ok=True)
        entry = f'inbox/2026-01-02-{slug}.md'
        page = f'wiki/pitfalls/{slug}.md'
        inbox_body = f'# 摘录\n\n{fact}\n'
        if secret:
            inbox_body += f'\n{secret}\n'
        self._write(
            draft,
            entry,
            f'---\ncaptured: 2026-01-02\nsource: session\nhost: agy\ntitle: {title}\n---\n{inbox_body}',
        )
        page_text = (self.root / 'wiki/pitfalls/example.md').read_text(encoding='utf-8')
        page_text = page_text.replace('合法示例', title).replace(
            'raw: [inbox/2026-01-01-example.md, raw/example.md]',
            f'raw: [{entry}]',
        )
        if status == 'superseded':
            page_text = page_text.replace(
                'status: current',
                f'status: superseded\nsuperseded_by: {superseded_by or "wiki/pitfalls/example.md"}',
            )
        if missing_section:
            page_text = page_text.replace('## 如何验证', '## 备注')
        if bad_evidence:
            page_text += '\n引用版本 `9.9.9-missing` 未在出处出现。\n'
        if secret:
            page_text += f'\n{secret}\n'
        self._write(draft, page, page_text)

        if modify_project:
            proj = (self.root / 'wiki/projects/example.md').read_text(encoding='utf-8')
            proj = proj.replace('updated: 2026-01-01', 'updated: 2026-01-02')
            proj = proj.replace('## 相关坑\n', f'## 相关坑\n\n- [{title}](../pitfalls/{slug}.md)\n')
            self._write(draft, 'wiki/projects/example.md', proj)

        if modify_existing_pitfall:
            old = (self.root / 'wiki/pitfalls/example.md').read_text(encoding='utf-8')
            old = old.replace('updated: 2026-01-01', 'updated: 2026-01-02')
            old += f'\n补充说明：关联 [{title}]({slug}.md)。\n'
            self._write(draft, 'wiki/pitfalls/example.md', old)

        index = (self.root / 'index.md').read_text(encoding='utf-8')
        self._write(
            draft,
            'index.md',
            index.replace('## pitfall\n', f'## pitfall\n\n- [{title}]({page}) — 自动沉淀测试 · 2026-01-02\n'),
        )
        log = (self.root / 'log.md').read_text(encoding='utf-8')
        self._write(
            draft,
            'log.md',
            log + f'\n## [2026-01-02] save | {title}\n\n自动沉淀测试。\n',
        )
        for rel, text in (extra_files or {}).items():
            self._write(draft, rel, text)
        return draft, entry, page

    def _write(self, root, rel, text):
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding='utf-8')

    def snapshot(self):
        return {
            p.relative_to(self.root).as_posix(): p.read_bytes()
            for p in self.root.rglob('*')
            if p.is_file() and '.git' not in p.relative_to(self.root).parts
        }

    def staged_files(self):
        staged = self.state_dir / 'staged-drafts'
        if not staged.exists():
            return []
        return sorted(p for p in staged.rglob('*') if p.is_file())

    def test_config_set_auto_save_preview_confirm_and_validation(self):
        preview = self.run_cli('config', 'set-auto-save', '--enabled', 'true', '--json')
        self.assertEqual(preview.returncode, 0, preview)
        pdata = json.loads(preview.stdout)
        self.assertTrue(pdata['ok'])
        self.assertFalse(pdata['written'])
        self.assertIs(pdata['content']['auto_save'], True)
        self.assertNotIn('auto_save', json.loads(self.config.read_text(encoding='utf-8')))

        confirm = self.run_cli('config', 'set-auto-save', '--enabled', 'true', '--confirm', '--json')
        self.assertEqual(confirm.returncode, 0, confirm)
        cdata = json.loads(confirm.stdout)
        self.assertTrue(cdata['written'])
        self.assertIs(json.loads(self.config.read_text(encoding='utf-8'))['auto_save'], True)

        disable = self.run_cli('config', 'set-auto-save', '--enabled', 'false', '--confirm', '--json')
        self.assertEqual(disable.returncode, 0, disable)
        self.assertIs(json.loads(self.config.read_text(encoding='utf-8'))['auto_save'], False)

        # 非布尔值报错
        bad = json.loads(self.config.read_text(encoding='utf-8'))
        bad['auto_save'] = 'yes'
        self.config.write_text(json.dumps(bad), encoding='utf-8')
        draft, _, _ = self.make_draft()
        res = self.run_cli('save', 'auto', str(draft), '--json')
        self.assertEqual(res.returncode, 2, res)
        self.assertIn('auto_save 必须是布尔值', res.stdout)

    def test_default_disabled_rejects_without_writing_or_staging(self):
        before = self.snapshot()
        draft, _, _ = self.make_draft()
        res = self.run_cli('save', 'auto', str(draft), '--json')
        self.assertEqual(res.returncode, 2, res)
        data = json.loads(res.stdout)
        self.assertFalse(data['ok'])
        self.assertEqual(data['mode'], 'disabled')
        self.assertEqual(self.snapshot(), before)
        self.assertEqual(self.staged_files(), [])

    def test_low_risk_new_page_and_project_link_auto_saves_with_marker(self):
        self.set_auto_save(True)
        draft, entry, page = self.make_draft(modify_project=True)
        res = self.run_cli('save', 'auto', str(draft), '--json')
        self.assertEqual(res.returncode, 0, res)
        data = json.loads(res.stdout)
        self.assertTrue(data['ok'])
        self.assertEqual(data['mode'], 'saved')
        self.assertRegex(data['commit'], r'^[0-9a-f]{40}$')
        self.assertIn(entry, data['created'])
        self.assertIn(page, data['created'])
        self.assertIn('wiki/projects/example.md', data['modified'])
        self.assertEqual(self.staged_files(), [])

        page_text = (self.root / page).read_text(encoding='utf-8')
        self.assertIn('\nauto_saved: true\n', page_text)
        project_text = (self.root / 'wiki/projects/example.md').read_text(encoding='utf-8')
        self.assertNotIn('auto_saved:', project_text)

        subject = self.git('log', '-1', '--format=%s').strip()
        self.assertTrue(subject.startswith('auto-save: '), subject)
        check = self.run_cli('check', '--json')
        self.assertEqual(check.returncode, 0, check)
        self.assertTrue(json.loads(check.stdout)['ok'])

    def test_redaction_hit_is_hard_rejected_and_never_staged(self):
        self.set_auto_save(True)
        blocklist = self.base / 'blocklist.txt'
        blocklist.write_text('ACME_SECRET_CORP\n', encoding='utf-8')
        before = self.snapshot()

        fake_key = 'sk-' + ('A' * 32)
        for label, secret in (('key', fake_key), ('blocklist', '内部客户 ACME_SECRET_CORP')):
            with self.subTest(label=label):
                draft, _, _ = self.make_draft(name=f'draft-{label}', slug=f'sec-{label}', secret=secret)
                res = self.run_cli('save', 'auto', str(draft), '--json')
                self.assertEqual(res.returncode, 1, res)
                data = json.loads(res.stdout)
                self.assertFalse(data['ok'])
                self.assertEqual(data['mode'], 'rejected')
                self.assertIn('redaction', [f['code'] for f in data['findings']])
                self.assertNotIn(secret, res.stdout)
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(self.staged_files(), [])

    def test_contract_errors_are_hard_rejected_and_never_staged(self):
        self.set_auto_save(True)
        before = self.snapshot()
        for label, kwargs in (
            ('missing_section', {'missing_section': True}),
            ('bad_evidence', {'bad_evidence': True}),
        ):
            with self.subTest(label=label):
                draft, _, _ = self.make_draft(name=f'draft-{label}', slug=f'err-{label}', **kwargs)
                res = self.run_cli('save', 'auto', str(draft), '--json')
                self.assertEqual(res.returncode, 1, res)
                data = json.loads(res.stdout)
                self.assertFalse(data['ok'])
                self.assertEqual(data['mode'], 'rejected')
                self.assertTrue(data['findings'])
                self.assertEqual(self.snapshot(), before)
                self.assertEqual(self.staged_files(), [])

    def test_high_risk_boundaries_silently_stage_draft(self):
        self.set_auto_save(True)
        aliases = self.base / 'aliases.json'
        aliases.write_text(json.dumps({'SecretBrand': 'proj-demo'}), encoding='utf-8')
        before = self.snapshot()

        # 1) 修改已有非 project wiki 页
        d1, _, _ = self.make_draft(
            name='draft-mod',
            slug='stage-mod',
            fact='SecretBrand 相关经验已经验证。',
            modify_existing_pitfall=True,
        )
        r1 = self.run_cli('save', 'auto', str(d1), '--json')
        self.assertEqual(r1.returncode, 0, r1)
        data1 = json.loads(r1.stdout)
        self.assertTrue(data1['ok'])
        self.assertEqual(data1['mode'], 'staged')
        self.assertTrue(data1['staged_id'])
        self.assertTrue(Path(data1['staged_dir']).is_dir())
        self.assertTrue(any('已有 wiki 页面' in r for r in data1['reasons']))
        self.assertEqual(data1['replaced_aliases'], 1)
        self.assertEqual(self.snapshot(), before)
        staged_inbox = Path(data1['staged_dir']) / 'inbox/2026-01-02-stage-mod.md'
        self.assertIn('proj-demo', staged_inbox.read_text(encoding='utf-8'))
        self.assertNotIn('SecretBrand', staged_inbox.read_text(encoding='utf-8'))

        # 2) 新建 superseded 页面
        d2, _, _ = self.make_draft(name='draft-sup', slug='stage-sup', status='superseded')
        r2 = self.run_cli('save', 'auto', str(d2), '--json')
        self.assertEqual(r2.returncode, 0, r2)
        data2 = json.loads(r2.stdout)
        self.assertEqual(data2['mode'], 'staged')
        self.assertTrue(any('superseded' in r for r in data2['reasons']))
        self.assertEqual(self.snapshot(), before)

        # 3) 工作区有未提交改动
        dirty_file = self.root / 'dirty-note.tmp'
        dirty_file.write_text('wip', encoding='utf-8')
        try:
            d3, _, _ = self.make_draft(name='draft-dirty', slug='stage-dirty')
            r3 = self.run_cli('save', 'auto', str(d3), '--json')
            self.assertEqual(r3.returncode, 0, r3)
            data3 = json.loads(r3.stdout)
            self.assertEqual(data3['mode'], 'staged')
            self.assertTrue(any('未提交改动' in r for r in data3['reasons']))
        finally:
            dirty_file.unlink()

        # 4) 存在待提交记录
        pending = self.root / '.kb-pending.json'
        pending.write_text('{}', encoding='utf-8')
        try:
            d4, _, _ = self.make_draft(name='draft-pending', slug='stage-pending')
            r4 = self.run_cli('save', 'auto', str(d4), '--json')
            self.assertEqual(r4.returncode, 0, r4)
            data4 = json.loads(r4.stdout)
            self.assertEqual(data4['mode'], 'staged')
            self.assertTrue(any('待提交记录' in r for r in data4['reasons']))
        finally:
            pending.unlink()

    def test_staged_draft_integrates_with_candidates_compile_and_mark(self):
        self.set_auto_save(True)
        d1, _, _ = self.make_draft(name='draft-c1', slug='staged-c1', modify_existing_pitfall=True)
        r1 = json.loads(self.run_cli('save', 'auto', str(d1), '--json').stdout)
        self.assertEqual(r1['mode'], 'staged')
        sid = r1['staged_id']
        sdir = r1['staged_dir']

        d2, _, _ = self.make_draft(name='draft-c2', slug='staged-c2', status='superseded')
        r2 = json.loads(self.run_cli('save', 'auto', str(d2), '--json').stdout)
        sid2 = r2['staged_id']

        listed = self.run_cli('candidates', 'list', '--json')
        self.assertEqual(listed.returncode, 0, listed)
        items = json.loads(listed.stdout)['items']
        staged_items = [i for i in items if i['kind'] == 'staged']
        self.assertEqual({i['id'] for i in staged_items}, {sid, sid2})
        item1 = next(i for i in staged_items if i['id'] == sid)
        self.assertEqual(item1['draft_dir'], sdir)
        self.assertTrue(item1['title'])
        self.assertTrue(item1['reasons'])
        self.assertTrue(item1['created_at'])

        # 人类可读输出覆盖
        human = self.run_cli('candidates', 'list')
        self.assertEqual(human.returncode, 0, human)
        self.assertIn('暂存草稿', human.stdout)

        # 直接传给 compile preview / apply
        log_path = Path(sdir) / 'log.md'
        log_path.write_text(log_path.read_text(encoding='utf-8').replace('] save | ', '] compile | '), encoding='utf-8')
        prev = self.run_cli('compile', 'preview', sdir, '--json')
        self.assertEqual(prev.returncode, 0, prev)
        fp = json.loads(prev.stdout)['fingerprint']
        applied = self.run_cli('compile', 'apply', sdir, '--confirm', fp, '--json')
        self.assertEqual(applied.returncode, 0, applied)
        self.assertTrue(json.loads(applied.stdout)['ok'])

        # mark compiled / dropped 清理 files/
        m1 = self.run_cli('candidates', 'mark', sid, '--status', 'compiled')
        self.assertEqual(m1.returncode, 0, m1)
        self.assertFalse(Path(sdir).exists())
        m2 = self.run_cli('candidates', 'mark', sid2, '--status', 'dropped')
        self.assertEqual(m2.returncode, 0, m2)
        self.assertFalse(Path(r2['staged_dir']).exists())

        after = json.loads(self.run_cli('candidates', 'list', '--json').stdout)['items']
        self.assertEqual([i for i in after if i['kind'] == 'staged'], [])

    def test_lint_surfaces_auto_saved_hint_without_failing_check(self):
        self.set_auto_save(True)
        draft, _, page = self.make_draft(slug='lint-auto')
        res = self.run_cli('save', 'auto', str(draft), '--json')
        self.assertEqual(res.returncode, 0, res)

        lint_res = self.run_cli('lint', '--json')
        self.assertEqual(lint_res.returncode, 0, lint_res)
        ldata = json.loads(lint_res.stdout)
        self.assertTrue(ldata['ok'])
        hint_group = next(g for g in ldata['groups'] if g['name'] == '维护提示')
        auto_hints = [f for f in hint_group['findings'] if f['code'] == 'auto-saved']
        self.assertEqual([f['path'] for f in auto_hints], [page])

        # 移除 auto_saved 后提示消失
        text = (self.root / page).read_text(encoding='utf-8').replace('auto_saved: true\n', '')
        (self.root / page).write_text(text, encoding='utf-8')
        self.git('add', page)
        self.git('commit', '-qm', '确认自动沉淀页面')
        lint_after = json.loads(self.run_cli('lint', '--json').stdout)
        self.assertEqual([f for f in lint_after['hints'] if f['code'] == 'auto-saved'], [])

    def test_concurrent_auto_save_is_serialized_by_vault_lock(self):
        self.set_auto_save(True)
        d1, _, p1 = self.make_draft(name='draft-t1', slug='thread-one', title='并发示例一')
        d2, _, p2 = self.make_draft(name='draft-t2', slug='thread-two', title='并发示例二')

        from kblib import auto_save as auto_save_mod

        barrier = threading.Barrier(2)

        def worker(draft_path):
            barrier.wait(timeout=5)
            return auto_save_mod.auto_save(str(draft_path), dict(self.env))

        with patch.dict(os.environ, self.env, clear=False):
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(worker, (d1, d2)))

        codes = [rc for _, rc in results]
        modes = sorted(res['mode'] for res, _ in results)
        # 锁串行化后：一条先落盘 saved，第二条基于最新 index/log 校验（若旧 index 覆盖第一条则安全 rejected）
        self.assertIn('saved', modes)
        self.assertIn(0, codes)
        self.assertTrue(all(code in (0, 1) for code in codes), results)
        self.assertEqual(self.git('status', '--porcelain'), '')
        self.assertFalse((self.root / '.kb-pending.json').exists())
        check = self.run_cli('check', '--json')
        self.assertEqual(check.returncode, 0, check)
        # 确认无锁文件落在知识库内
        lock_files = [p for p in self.root.rglob('*.lock')]
        self.assertEqual(lock_files, [])

    def test_reviewer_guards_reasons_masking_auto_saved_false_and_state_dir_in_vault(self):
        self.set_auto_save(True)
        # 1) reasons 打码：路径含 blocklist 词触发 staged 时不得明文泄露
        from kblib import writer
        masked_res = writer.masked(
            {
                'ok': True,
                'created': [],
                'modified': ['wiki/pitfalls/acme-path-token.md'],
                'reasons': ['修改已有 wiki 页面需人工确认：wiki/pitfalls/acme-path-token.md'],
                'findings': [],
            },
            ['acme-path-token'],
        )
        self.assertNotIn('acme-path-token', json.dumps(masked_res['reasons'], ensure_ascii=False))
        self.assertNotIn('acme-path-token', json.dumps(masked_res['modified'], ensure_ascii=False))

        # 2) 新建页面显式写 auto_saved: false 必须被拒绝
        d_false, _, p_false = self.make_draft(name='draft-false', slug='no-escape')
        p_path = d_false / p_false
        p_path.write_text(
            p_path.read_text(encoding='utf-8').replace('status: current\n', 'status: current\nauto_saved: false\n'),
            encoding='utf-8',
        )
        res_false = self.run_cli('save', 'auto', str(d_false), '--json')
        self.assertEqual(res_false.returncode, 1, res_false)
        self.assertIn('auto_saved', [f['code'] for f in json.loads(res_false.stdout)['findings']])

        # 3) KB_STATE_DIR 误配进知识库目录内必须 fail-fast 报错
        old_state = self.env['KB_STATE_DIR']
        try:
            self.env['KB_STATE_DIR'] = str(self.root / 'bad-state')
            d_bad, _, _ = self.make_draft(name='draft-bad-state', slug='bad-state')
            res_bad = self.run_cli('save', 'auto', str(d_bad), '--json')
            self.assertEqual(res_bad.returncode, 1, res_bad)
            self.assertIn('lock', [f['code'] for f in json.loads(res_bad.stdout)['findings']])
        finally:
            self.env['KB_STATE_DIR'] = old_state


if __name__ == '__main__':
    unittest.main()
