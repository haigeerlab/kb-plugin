"""Opt-in hard-gated auto-save and silent staging draft queue."""

from dataclasses import asdict
from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

from . import KbError, checks, save as save_mod, writer
from .candidates import _state_lock
from .config import (config_path, load_aliases, load_auto_save, load_blocklist,
                     read_optional_text, resolve_vault)
from .markdown import parse_frontmatter
from .redaction import mask_text, parse_allowlist, scan


def staged_root(environ=os.environ):
    return Path(environ.get('KB_STATE_DIR') or '~/.local/state/kb').expanduser() / 'staged-drafts'


def _staged_id(content, reasons):
    digest = hashlib.sha256()
    for path in sorted(content):
        encoded = path.encode('utf-8')
        body = content[path].encode('utf-8')
        digest.update(len(encoded).to_bytes(8, 'big'))
        digest.update(encoded)
        digest.update(len(body).to_bytes(8, 'big'))
        digest.update(body)
    for reason in reasons:
        encoded = reason.encode('utf-8')
        digest.update(len(encoded).to_bytes(8, 'big'))
        digest.update(encoded)
    return 'st' + digest.hexdigest()[:10]


def inject_auto_saved(text):
    """Add `auto_saved: true` to a valid frontmatter if not already present."""
    fm = parse_frontmatter(text)
    if fm.errors or fm.end <= 0:
        return text
    if 'auto_saved' in fm.data:
        if fm.data['auto_saved'] is False:
            raise writer.WriteError('自动沉淀新页面禁止显式设置 auto_saved: false', 'auto_saved')
        return text
    lines = text.splitlines(keepends=True)
    if fm.end - 1 >= len(lines):
        return text
    newline = '\r\n' if lines[0].endswith('\r\n') else '\n'
    lines.insert(fm.end - 1, 'auto_saved: true' + newline)
    return ''.join(lines)


def _write_json_atomic(path, payload):
    descriptor, name = tempfile.mkstemp(prefix='.kb-meta-', dir=str(path.parent))
    temp = Path(name)
    try:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as stream:
            json.dump(payload, stream, ensure_ascii=False, indent=2)
            stream.write('\n')
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def stage_draft(content, title, reasons, created, modified, environ=os.environ):
    """Persist a redacted, validated-or-dirty-worktree draft outside the vault."""
    root = staged_root(environ)
    identifier = _staged_id(content, reasons)
    with _state_lock(environ):
        root.mkdir(parents=True, exist_ok=True)
        slot = root / ('draft-' + identifier)
        files_dir = slot / 'files'
        if files_dir.is_symlink():
            raise writer.WriteError('暂存草稿目录禁止符号链接', 'path')
        if files_dir.exists():
            shutil.rmtree(files_dir)
        slot.mkdir(parents=True, exist_ok=True)
        for relative, text in sorted(content.items()):
            target = files_dir / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding='utf-8')
        record = {
            'id': identifier,
            'title': title,
            'created_at': datetime.now().astimezone().isoformat(),
            'reasons': list(reasons),
            'created': list(created),
            'modified': list(modified),
            'status': 'pending',
        }
        _write_json_atomic(slot / 'meta.json', record)
        return {**record, 'draft_dir': str(files_dir)}


def list_staged(environ=os.environ):
    root = staged_root(environ)
    if not root.is_dir():
        return []
    items = []
    with _state_lock(environ):
        for slot in sorted(root.iterdir()):
            meta_path = slot / 'meta.json'
            files_dir = slot / 'files'
            if not slot.is_dir() or slot.is_symlink() or not meta_path.is_file():
                continue
            try:
                record = json.loads(meta_path.read_text(encoding='utf-8'))
            except (OSError, UnicodeError, ValueError):
                continue
            if (not isinstance(record, dict) or record.get('status') != 'pending'
                    or not isinstance(record.get('id'), str)
                    or not files_dir.is_dir()):
                continue
            items.append({
                'kind': 'staged',
                'id': record['id'],
                'title': str(record.get('title') or record['id']),
                'reasons': list(record.get('reasons') or []),
                'created_at': str(record.get('created_at') or ''),
                'draft_dir': str(files_dir),
            })
    return items


def mark_staged(identifier, status, environ=os.environ):
    if not re.fullmatch(r'st[0-9a-f]{10}', identifier):
        return None
    root = staged_root(environ)
    slot = root / ('draft-' + identifier)
    meta_path = slot / 'meta.json'
    if not root.is_dir() or not meta_path.is_file():
        return None
    with _state_lock(environ):
        try:
            record = json.loads(meta_path.read_text(encoding='utf-8'))
        except (OSError, UnicodeError, ValueError):
            return None
        if not isinstance(record, dict) or record.get('id') != identifier:
            return None
        record['status'] = status
        files_dir = slot / 'files'
        if files_dir.exists() and not files_dir.is_symlink():
            shutil.rmtree(files_dir)
        _write_json_atomic(meta_path, record)
        return record


def _empty_result():
    return {
        'ok': False,
        'mode': 'rejected',
        'commit': None,
        'created': [],
        'modified': [],
        'replaced_aliases': 0,
        'staged_id': None,
        'staged_dir': None,
        'reasons': [],
        'findings': [],
    }


def _scan_redaction(root, content, blocklist):
    allow_entries, errors = parse_allowlist(read_optional_text(root / 'redaction-allow.txt'))
    findings = [checks.Finding('redaction', f.path, f.line, f.masked) for f in errors]
    for path, text in sorted(content.items()):
        findings.extend(
            checks.Finding(
                'redaction',
                f.path,
                f.line,
                f'{f.category}：{f.masked}（第 {f.column} 列）',
            )
            for f in scan(text, path, blocklist, allow_entries)
        )
    return findings


def _draft_title(content, changed):
    try:
        return save_mod._title(content, changed)
    except writer.WriteError:
        entry = next((p for p in sorted(content) if p.startswith('inbox/')), None)
        if entry:
            title = parse_frontmatter(content[entry]).data.get('title')
            if isinstance(title, str) and title.strip():
                return title.strip()
        return 'auto-saved-entry'


def _risk_reasons(created, modified, content):
    reasons = []
    for path in modified:
        if path.startswith('wiki/') and path.endswith('.md') and not path.startswith('wiki/projects/'):
            reasons.append('修改已有 wiki 页面需人工确认：' + path)
            break
    for path in created:
        if path.startswith('wiki/') and path.endswith('.md'):
            if parse_frontmatter(content[path]).data.get('status') == 'superseded':
                reasons.append('新建 superseded 页面需人工确认：' + path)
                break
    return reasons


def auto_save(draft, environ=os.environ):
    """Run opt-in 5-gate auto-save; stage high-risk valid drafts, reject secrets/format errors."""
    result = _empty_result()
    blocklist = []
    try:
        if not load_auto_save(environ):
            result['mode'] = 'disabled'
            result['findings'] = [{
                'code': 'config',
                'path': '.',
                'line': 1,
                'message': '自动沉淀未开启（auto_save=false）；如需启用请运行 kb.py config set-auto-save --enabled true --confirm',
            }]
            return result, 2
        blocklist = load_blocklist(environ)
        aliases = load_aliases(environ)
        root = resolve_vault(environ).resolve()
        with writer.vault_lock(root, environ):
            originals, content, replaced = save_mod._read_draft(draft, root, aliases, 'save')
            result['replaced_aliases'] = replaced
            # Classify created vs modified before scanning so injected markers are validated too.
            created_preview, modified_preview, _ = writer.diff(root, content)
            for path in created_preview:
                if path.startswith('wiki/') and path.endswith('.md'):
                    content[path] = inject_auto_saved(content[path])

            # Gate 1: hard-reject redaction hits; never persist secrets into staged drafts.
            redaction_findings = _scan_redaction(root, content, blocklist)
            if redaction_findings:
                result['findings'] = [asdict(f) for f in redaction_findings]
                return writer.masked(result, blocklist), 1

            # Gate 2: dirty worktree or pending commit -> silently stage without blocking main flow.
            stage_reasons = []
            pending = root / writer.PENDING_FILE
            initial_state = None
            if pending.exists() or pending.is_symlink():
                stage_reasons.append('知识库存在待提交记录，已静默暂存')
            else:
                initial_state = writer.state(root)
                if initial_state[1]:
                    stage_reasons.append('知识库有未提交改动，已静默暂存')

            if stage_reasons:
                title = _draft_title(content, sorted(created_preview + modified_preview))
                staged = stage_draft(content, title, stage_reasons, created_preview, modified_preview, environ)
                result.update(
                    ok=True,
                    mode='staged',
                    created=created_preview,
                    modified=modified_preview,
                    staged_id=staged['id'],
                    staged_dir=staged['draft_dir'],
                    reasons=stage_reasons,
                )
                return writer.masked(result, blocklist), 0

            # Gate 3: contract checks on overlay copy; format/evidence failures are hard-rejected.
            overlay_findings = list(dict.fromkeys(writer.overlay_check(root, content, config_path(environ))))
            if overlay_findings:
                result['findings'] = [asdict(f) for f in overlay_findings]
                return writer.masked(result, blocklist), 1

            created, modified, _ = writer.diff(root, content)
            risk_reasons = _risk_reasons(created, modified, content)
            if risk_reasons:
                title = _draft_title(content, sorted(created + modified))
                staged = stage_draft(content, title, risk_reasons, created, modified, environ)
                result.update(
                    ok=True,
                    mode='staged',
                    created=created,
                    modified=modified,
                    staged_id=staged['id'],
                    staged_dir=staged['draft_dir'],
                    reasons=risk_reasons,
                )
                return writer.masked(result, blocklist), 0

            # Gate 5: atomic write + local commit under lock (never push).
            if writer.state(root) != initial_state:
                stage_reasons = ['校验期间知识库已变化，已静默暂存']
                title = _draft_title(content, sorted(created + modified))
                staged = stage_draft(content, title, stage_reasons, created, modified, environ)
                result.update(
                    ok=True,
                    mode='staged',
                    created=created,
                    modified=modified,
                    staged_id=staged['id'],
                    staged_dir=staged['draft_dir'],
                    reasons=stage_reasons,
                )
                return writer.masked(result, blocklist), 0

            paths = sorted(created + modified)
            title = save_mod._title(content, paths)
            message = 'auto-save: ' + title
            token = writer.fingerprint(initial_state, originals, content)
            commit_sha = writer.write_and_commit(root, paths, content, message, 'save', token, blocklist)
            result.update(ok=True, mode='saved', commit=commit_sha, created=created, modified=modified)
            return writer.masked(result, blocklist), 0
    except writer.WriteError as error:
        result['findings'] = [{'code': error.code, 'path': error.path, 'line': 1, 'message': str(error)}]
        return writer.masked(result, blocklist), error.exit_code
    except KbError as error:
        result['findings'] = [{'code': 'config', 'path': '.', 'line': 1, 'message': mask_text(str(error), blocklist)}]
        return writer.masked(result, blocklist), error.exit_code
    except (OSError, UnicodeError, ValueError, RuntimeError):
        result['findings'] = [{
            'code': 'save',
            'path': '.',
            'line': 1,
            'message': '无法读取草稿或执行自动沉淀，请检查文件、权限与 git 状态',
        }]
        return writer.masked(result, blocklist), 1


def print_auto_save(result):
    for finding in result['findings']:
        print(f"{finding['path']}:{finding['line']} [{finding['code']}] {finding['message']}")
    mode = result.get('mode')
    if mode == 'saved':
        for key, label in (('created', '新建'), ('modified', '修改')):
            for path in result[key]:
                print(f'{label}：{path}')
        print(f"自动沉淀成功，已本地提交：{result['commit']}")
    elif mode == 'staged':
        print(f"已静默暂存草稿 {result['staged_id']}：{result['staged_dir']}")
        for reason in result['reasons']:
            print(f'原因：{reason}')
    elif mode == 'disabled':
        print('自动沉淀未开启，未写入知识库或草稿箱。')
    else:
        print('自动沉淀未通过，未写入知识库或草稿箱。')
