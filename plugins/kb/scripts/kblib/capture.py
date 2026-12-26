"""Silent SessionEnd capture of local candidate pointers."""

from collections import deque
from datetime import datetime
import json
import os
from pathlib import Path

from . import KbError, candidates
from .config import load_capture


LOG_LIMIT = 1024 * 1024


def log_error(reason, environ, session_id=None):
    """Logging must never prevent the host from ending its session."""
    try:
        path = candidates.queue_path(environ).parent / 'capture.log'
        path.parent.mkdir(parents=True, exist_ok=True)
        line = datetime.now().astimezone().isoformat() + '\t' + str(reason).replace('\n', ' ').replace('\r', ' ')
        if session_id is not None:
            line += '\t会话=' + json.dumps(session_id, ensure_ascii=False)
        with path.open('a', encoding='utf-8') as stream:
            stream.write(line + '\n')
        size = path.stat().st_size
        if size > LOG_LIMIT:
            with path.open('rb') as stream:
                stream.seek(size // 2)
                tail = stream.read().partition(b'\n')[2]
            path.write_bytes(tail)
    except BaseException:
        pass


def _capture_session(stdin_text, environ):
    session_id = None
    try:
        event = json.loads(stdin_text)
        if not isinstance(event, dict):
            raise KbError('SessionEnd 输入必须是 JSON 对象')
        # Codex sends transcript_path: null; capturing Codex sessions is out of scope.
        if ('transcript_path' in event and event['transcript_path'] is None
                and event.get('hook_event_name') == 'SessionEnd' and isinstance(event.get('session_id'), str)):
            return
        session_id = event.get('session_id')
        for key in ('session_id', 'transcript_path', 'cwd', 'reason'):
            value = event.get(key)
            if not isinstance(value, str) or not value.strip() or '\0' in value:
                raise KbError('SessionEnd 缺少有效字段：' + key)
        settings = load_capture(environ)
        if not settings['session_capture']:
            return
        cwd = Path(event['cwd']).expanduser().resolve()
        for value in settings['capture_ignore_dirs']:
            ignored = Path(value).expanduser().resolve()
            if cwd == ignored or ignored in cwd.parents:
                return
        count = 0
        with Path(event['transcript_path']).expanduser().open('rb') as stream:
            for raw in stream:
                record = json.loads(raw.decode('utf-8'))
                if isinstance(record, dict) and record.get('type') == 'user':
                    texts, _ = candidates._extract(record)
                    count += bool(texts)
                    if count >= settings['capture_min_user_messages']:
                        break
        if count >= settings['capture_min_user_messages']:
            candidates.add(session_id, event['transcript_path'], event['cwd'], event['reason'], environ=environ)
    except BaseException as error:
        reason = str(error) if isinstance(error, KbError) else '采集失败：' + type(error).__name__
        log_error(reason, environ, session_id)


def run_hook(stdin_text, environ):
    _capture_session(stdin_text, environ)
    try:
        from . import delegate_lessons
        if load_capture(environ)['delegate_capture']:
            delegate_lessons.scan(environ, record_empty=False)
    except BaseException as error:
        log_error('delegate 扫描失败：' + type(error).__name__, environ)


def status(environ=os.environ):
    from .delegate_lessons import scan_status
    settings = load_capture(environ)
    try:
        rows, corrupt = candidates._read_queue(environ)
        path = candidates.queue_path(environ).parent / 'capture.log'
        try:
            with path.open(encoding='utf-8') as stream:
                tail = [line.rstrip('\n') for line in deque(stream, maxlen=5)]
        except FileNotFoundError:
            tail = []
    except (OSError, UnicodeError, KbError):
        raise KbError('无法读取采集状态，请检查候选队列与日志的路径和权限') from None
    return {'ok': True, **settings, **scan_status(environ),
            'pending': sum(record is not None and record['status'] == 'pending' for _, record in rows),
            'corrupt_lines': corrupt, 'log': str(path), 'log_tail': tail,
            'notice': 'session_capture 与 delegate_capture 相互独立，均默认开启。capture_ignore_dirs 只适用于普通会话。\n'
                      '普通会话只记录指针（会话 ID、记录路径、工作目录与结束原因），不记录会话内容。\n'
                      '关闭会话采集：kb.py config set-capture --enabled false --confirm。\n'
                      '即使关闭会话采集、命中排除目录或没有可用会话记录，hook 被调用后仍可能扫描 Delegate。\n'
                      'KB 只读 Delegate 原结果（排除 review），另存本机候选快照，可含答复（最多 20000 字）、'
                      '失败命令（每条最多 300 字）和元数据。\n'
                      '停止后续扫描请在配置中设置 delegate_capture: false。关闭采集或将 Delegate 候选标为 '
                      'compiled 或 dropped 都不删除历史快照。\n'
                      '采集不写入知识库。auto_save 默认关闭，显式开启后低风险新增页仍须通过五道门禁。'}


def print_status(result):
    print('普通会话采集：' + ('开启' if result['session_capture'] else '关闭'))
    print(f"用户消息阈值：{result['capture_min_user_messages']}")
    print('普通会话排除目录：' + ('、'.join(result['capture_ignore_dirs']) or '无'))
    print('delegate_capture：' + ('开启' if result['delegate_capture'] else '关闭'))
    print(f"delegate_min_answer_bytes：{result['delegate_min_answer_bytes']}")
    print(f"delegate 最近扫描：{result['delegate_last_scan_at'] or '暂无'}；"
          f"处理 {result['delegate_last_scan_processed']} 个新结果")
    print(f"待处理候选：{result['pending']}；日志：{result['log']}")
    for line in result['log_tail']:
        print(line)
    print(result['notice'])
