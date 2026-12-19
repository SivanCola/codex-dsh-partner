#!/usr/bin/env python3
"""Run one supervised DSH turn. A successful report still requires independent review."""

import argparse
import errno
import fcntl
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import tempfile
import time

ROLE = """你是本次实现任务的执行者。Codex 负责规划、审查、独立验收和对外交付。
只执行下方任务，遵守项目规则和指定文件范围，保留已有改动。不要再调度其他代理。
禁止暂存、提交、切换分支、推送、发布、发送消息、读取密钥或更改权限及全局配置。
遇到权限限制或需要扩大范围时停止相关操作并说明。不要关闭沙箱或绕过检查。
简洁报告实际改动、检查命令与结果、阻塞项和未验证项。不能执行时明确说明。
"""
REQUIRED_OPTIONS = ('--json', '--permission-mode', '--approval-policy', '--session-id')
SAFE_CODES = ('EPERM', 'EACCES', 'ENOENT', 'ENOTFOUND', 'ECONNREFUSED', 'ETIMEDOUT')
MAX_EVENT = 4 * 1024 * 1024


class Failure(Exception):
    """Only fixed, public messages belong in this exception."""


def emit(**record):
    print(json.dumps(record, ensure_ascii=False), flush=True)


def interrupted(signum, frame):
    raise Failure('timeout' if signum == signal.SIGALRM else 'interrupted')


def child_env():
    # DSH strips indexed Git keys; removing the count too prevents broken Git calls.
    env = {k: v for k, v in os.environ.items()
           if not re.fullmatch(r'GIT_CONFIG_(COUNT|(?:KEY|VALUE)_\d+)', k)}
    env['CODEX_DSH_WORKER'] = '1'
    return env


def stop(process):
    """Terminate the group even when its leader exited and children hold pipes open."""
    def send_group(sig):
        # macOS can report EPERM for an unreaped zombie leader. Reap before
        # every signal, but still signal the group to reach surviving children.
        before = process.poll()
        try:
            try:
                os.killpg(process.pid, sig)
            except PermissionError as exc:
                # Retry exactly once only if this poll just reaped a leader
                # that exited between the first poll and the group signal.
                if exc.errno != errno.EPERM or before is not None or process.poll() is None:
                    raise
                os.killpg(process.pid, sig)
        except ProcessLookupError:
            return False
        return True

    previous = {sig: signal.signal(sig, signal.SIG_IGN)
                for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGALRM)}
    try:
        if not send_group(signal.SIGTERM):
            process.wait()
            return
        # A bounded grace period gives descendants time to stop even when the
        # leader has already exited. Do not rely on a signal-0 liveness probe.
        time.sleep(1)
        send_group(signal.SIGKILL)
        process.wait()
    except PermissionError:
        # Do not claim cleanup succeeded when the host rejected group control.
        raise Failure('process_group_cleanup_denied') from None
    finally:
        for sig, handler in previous.items():
            signal.signal(sig, handler)


def diagnostics(errors, state):
    errors.seek(0)
    log = errors.read(65536)
    codes = sorted({code for code in SAFE_CODES
                    if re.search(rb'\b' + code.encode() + rb'\b', log)})
    if codes:
        state['diagnostics'] = codes
    if b'profiles/headless/' in log and {'EPERM', 'EACCES'}.intersection(codes):
        state['hint'] = 'Host denied access to the DSH headless profile'


def decode_event(line):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise Failure('invalid_event')
            result[key] = value
        return result
    try:
        if len(line) > MAX_EVENT or not line.endswith(b'\n'):
            raise Failure('invalid_event')
        event = json.loads(line.decode('utf-8'), object_pairs_hook=unique,
                           parse_constant=lambda _: (_ for _ in ()).throw(Failure('invalid_event')))
    except (ValueError, UnicodeError, RecursionError):
        raise Failure('invalid_event') from None
    if not isinstance(event, dict) or not isinstance(event.get('type'), str):
        raise Failure('invalid_event')
    return event


def run(args, task, state):
    mode = 'read-only' if args.read_only else 'workspace-write'
    command = ['dsh', 'headless', '--json', '--permission-mode', mode,
               '--approval-policy', 'never']
    if args.resume:
        command.extend(['--session-id', args.resume])
    command.append('-')
    prompt = ROLE + ('本轮只读，不得写文件。\n' if args.read_only else '') + '\n' + task
    final = None
    with tempfile.TemporaryFile() as errors:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                   stderr=errors, start_new_session=True, env=child_env())
        try:
            signal.alarm(args.timeout)
            with process.stdin as stream:
                stream.write(prompt.encode('utf-8'))
            while True:
                line = process.stdout.readline(MAX_EVENT + 1)
                if not line:
                    break
                event = decode_event(line)
                kind = event['type']
                if final is not None:
                    raise Failure('event_after_final')
                if kind == 'error':
                    # Classify without echoing arbitrary server messages or error codes.
                    message = event.get('message', '')
                    if args.resume and isinstance(message, str) and 'was recorded in' in message:
                        raise Failure('resume_workspace_mismatch')
                    raise Failure('resume_rejected' if args.resume else 'dsh_error')
                if kind == 'session':
                    sid = event.get('sessionId')
                    if (state.get('session') or not isinstance(sid, str) or not sid.strip()
                            or len(sid) > 256 or any(ord(c) < 32 for c in sid)
                            or (args.resume and sid != args.resume)
                            or event.get('cwd') != os.getcwd()):
                        raise Failure('session_workspace_mismatch')
                    state['session'] = sid
                    emit(status='running', mode=mode, cwd=os.getcwd(), session=sid)
                elif not state.get('session'):
                    raise Failure('missing_session')
                elif kind in ('status', 'thinking', 'text'):
                    # Normal streaming events are private; never forward their payloads.
                    pass
                elif kind == 'tool_call':
                    state['calls'] += 1
                elif kind == 'tool_result':
                    if event.get('status') not in ('completed', 'success', 'error'):
                        raise Failure('invalid_tool_result')
                    if event['status'] == 'error':
                        state['tool_errors'] += 1
                elif kind == 'final':
                    final = event
                else:
                    raise Failure('unknown_event')
            state['exit'] = process.wait()
            if state['exit'] or final is None:
                raise Failure('dsh_failed_or_missing_final')
            reason = final.get('reason')
            if (final.get('sessionId') != state['session'] or not isinstance(reason, dict)
                    or reason.get('kind') != 'completed' or not isinstance(final.get('text'), str)
                    or not final['text'].strip()):
                raise Failure('incomplete_final')
            state['reason'] = 'completed'
        finally:
            signal.alarm(0)
            try:
                stop(process)
            finally:
                process.stdout.close()
                diagnostics(errors, state)
    emit(status='needs_review', report=final['text'], **state)


def doctor(args):
    """Probe help only; do not start a model session or read a task."""
    with tempfile.TemporaryFile() as output:
        process = subprocess.Popen(['dsh', 'headless', '--help'], stdout=output,
                                   stderr=subprocess.DEVNULL, env=child_env(), start_new_session=True)
        try:
            signal.alarm(args.timeout)
            code = process.wait()
            output.seek(0)
            help_text = output.read(1024 * 1024).decode('utf-8', errors='replace')
            if code:
                raise Failure('doctor_help_failed')
            missing = [option for option in REQUIRED_OPTIONS
                       if not re.search(r'(?<![\w-])' + re.escape(option) + r'(?![\w-])', help_text)]
        finally:
            signal.alarm(0)
            stop(process)
    if missing:
        emit(status='failed', error='doctor_missing_options', missing=missing)
        return 1
    emit(status='ready', options=list(REQUIRED_OPTIONS), model_called=False)
    return 0


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--resume', metavar='SESSION')
    parser.add_argument('--read-only', action='store_true')
    parser.add_argument('--doctor', action='store_true')
    parser.add_argument('--timeout', type=int, default=1200, help='seconds (default: 1200)')
    args = parser.parse_args()
    state = dict(calls=0, tool_errors=0)
    directory = None
    for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP, signal.SIGALRM):
        signal.signal(sig, interrupted)
    try:
        if os.getenv('CODEX_DSH_WORKER'):
            raise Failure('recursive_dispatch_forbidden')
        if not 0 < args.timeout <= 2147483647:
            raise Failure('invalid_timeout')
        if args.resume is not None and (not args.resume.strip() or len(args.resume) > 256
                                       or any(ord(c) < 32 for c in args.resume)):
            raise Failure('invalid_session_id')
        if args.doctor:
            if args.resume or args.read_only:
                raise Failure('doctor_incompatible_options')
            return doctor(args)
        if Path.cwd() in (Path('/'), Path.home().resolve()):
            raise Failure('project_directory_required')
        directory = os.open('.', os.O_RDONLY)
        try:
            fcntl.flock(directory, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise Failure('directory_locked') from None
        task = sys.stdin.read().strip()
        if not task:
            raise Failure('empty_task')
        run(args, task, state)
    except Failure as exc:
        emit(status='failed', error=str(exc), **state)
        return 1
    except OSError as exc:
        code = errno.errorcode.get(exc.errno)
        if code in SAFE_CODES:
            state['diagnostics'] = [code]
        emit(status='failed', error='io_or_startup_failed', **state)
        return 1
    except Exception:
        # Neither exception strings nor tracebacks are safe diagnostics.
        emit(status='failed', error='unexpected_failure', **state)
        return 1
    finally:
        if directory is not None:
            os.close(directory)
    return 0


if __name__ == '__main__':
    sys.exit(main())
