"""Offline process-level dispatch contract tests; no real dsh is executable here."""
import fcntl
import errno
import importlib.util
import io
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
DISPATCH = ROOT / 'plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts/dispatch.py'
FAKE = r'''
import json, os, signal, subprocess, sys, time
from pathlib import Path
case = os.environ.get('FAKE_CASE', 'success')
if sys.argv[1:] == ['--help']:
    if case == 'help_fail':
        print('SECRET EPERM unknown-token', file=sys.stderr)
        sys.exit(1)
    if case == 'hang':
        time.sleep(60)
    print('--json --permission-mode --approval-policy' + ('' if case == 'missing' else ' --session-id'))
    sys.exit(0)
assert '--help' not in sys.argv
prompt = sys.stdin.read()
Path('capture.json').write_text(json.dumps({'args': sys.argv[1:], 'prompt': prompt,
    'worker': os.getenv('CODEX_DSH_WORKER'),
    'git': {k:v for k,v in os.environ.items() if k.startswith('GIT_CONFIG_')}}))
def emit(event):
    print(json.dumps(event), flush=True)
sid = sys.argv[sys.argv.index('--session-id')+1] if '--session-id' in sys.argv else 'session-fake'
if case in ('error', 'resume_error', 'resume_dir'):
    emit({'type':'error','code':'SECRET','message': 'session SECRET was recorded in SECRET' if case == 'resume_dir' else 'SECRET'})
    print('SECRET dsh: PRIVATE_TOKEN: SECRET EACCES profiles/headless/ SECRET', file=sys.stderr)
    sys.exit(1)
if case == 'no_session':
    emit({'type':'final'})
    sys.exit(0)
if case in ('hang', 'orphan', 'descendant'):
    child = subprocess.Popen([sys.executable, '-c',
        "import fcntl,signal,time; signal.signal(signal.SIGTERM,signal.SIG_IGN); f=open('child.lock','w'); fcntl.flock(f,fcntl.LOCK_EX); print('ready',flush=True); time.sleep(60)"], stdout=subprocess.PIPE)
    child.stdout.readline()
    child.stdout.close()
    # An additional child inherits stdout when the leader exits.
    if case == 'orphan':
        subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'])
emit({'type':'session','sessionId': 'different' if case == 'wrong_sid' else sid,
      'cwd': '/wrong' if case == 'wrong_cwd' else os.getcwd()})
if case == 'streaming':
    for event in ({'type':'status','phase':'turn_start'},
                  {'type':'status','phase':'step_start'},
                  {'type':'thinking','text':'SECRET_THINKING'},
                  {'type':'text','text':'SECRET_TEXT'}):
        emit(event)
if case == 'hang':
    time.sleep(60)
if case == 'orphan':
    sys.exit(0)
if case == 'duplicate_session':
    emit({'type':'session','sessionId':sid,'cwd':os.getcwd()})
if case == 'invalid':
    print('SECRET not-json', flush=True)
    sys.exit(0)
if case == 'invalid_utf8':
    sys.stdout.buffer.write(b'\xff\n'); sys.stdout.buffer.flush(); sys.exit(0)
if case == 'duplicate_key':
    print('{"type":"final","type":"SECRET"}', flush=True); sys.exit(0)
if case == 'nan':
    print('{"type":"tool_call","value":NaN}', flush=True); sys.exit(0)
if case == 'non_object':
    print('[]', flush=True); sys.exit(0)
if case == 'unknown':
    emit({'type':'SECRET'})
if case == 'oversized':
    print('x' * (4*1024*1024+1), flush=True); sys.exit(0)
if case == 'bad_status':
    emit({'type':'tool_result','status':'SECRET'})
emit({'type':'tool_call','name':'fake'})
emit({'type':'tool_result','status':'error' if case == 'tool_error' else
      ('completed' if case == 'streaming' else 'success')})
if case == 'streaming':
    emit({'type':'status','phase':'step_end','detail':'SECRET_STATUS'})
    emit({'type':'status','phase':'turn_end'})
if case == 'no_final':
    sys.exit(0)
final = {'type':'final','sessionId':sid,'reason':{'kind':'completed'},'text':'Checked local fixture.'}
if case == 'incomplete': final['reason']['kind'] = 'cancelled'
if case == 'empty_report': final['text'] = ' '
if case == 'wrong_final': final['sessionId'] = 'other'
if case == 'bad_reason': final['reason'] = []
if case == 'no_newline':
    sys.stdout.write(json.dumps(final)); sys.stdout.flush(); sys.exit(0)
emit(final)
if case == 'after_final': emit({'type':'tool_call'})
sys.exit(7 if case == 'nonzero' else 0)
'''


class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name).resolve()
        self.bin = self.base / 'bin'
        self.bin.mkdir()
        # Python invoked as "dsh headless ..." executes this local fixture.
        # No chmod, real executable discovery or worker-marker bypass outside fixtures.
        (self.bin / 'dsh').symlink_to(sys.executable)
        self.work = self.base / 'project'
        self.work.mkdir()
        (self.work / 'headless').write_text(FAKE)
        # No inherited Git configuration or private values belong in captures.
        self.env = {key: value for key, value in os.environ.items()
                    if not key.startswith('GIT_CONFIG_')}
        self.env['PATH'] = str(self.bin)
        self.env['PYTHONDONTWRITEBYTECODE'] = '1'
        self.assertEqual((self.bin / 'dsh').resolve(), Path(sys.executable).resolve())
        self.env.pop('CODEX_DSH_WORKER', None)

    def run_dispatch(self, case='success', args=(), task='Implement fixture only.', cwd=None, env=None):
        child_env = dict(self.env if env is None else env, FAKE_CASE=case)
        result = subprocess.run([sys.executable, '-B', str(DISPATCH), *args],
                                input=task, text=True, capture_output=True,
                                cwd=cwd or self.work, env=child_env, timeout=10)
        records = [json.loads(line) for line in result.stdout.splitlines()]
        self.assertEqual(result.stderr, '', result.stderr)
        return result, records

    def test_success_contract_and_git_environment(self):
        env = dict(self.env, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='x.y',
                   GIT_CONFIG_VALUE_0='private', GIT_CONFIG_KEY_9='orphan', GIT_CONFIG_NOSYSTEM='1')
        result, records = self.run_dispatch(env=env)
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r['status'] for r in records], ['running', 'needs_review'])
        self.assertEqual(records[-1]['calls'], 1)
        self.assertEqual(records[-1]['tool_errors'], 0)
        capture = json.loads((self.work / 'capture.json').read_text())
        self.assertEqual(capture['git'], {'GIT_CONFIG_NOSYSTEM':'1'})
        self.assertEqual(capture['worker'], '1')
        self.assertEqual(capture['args'], ['--json', '--permission-mode', 'workspace-write', '--approval-policy', 'never', '-'])
        self.assertIn('不要再调度其他代理', capture['prompt'])
        self.assertIn('Implement fixture only.', capture['prompt'])

    def test_read_only_and_resume(self):
        result, records = self.run_dispatch(args=('--read-only', '--resume', 'session-original'))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(records[0]['mode'], 'read-only')
        self.assertEqual(records[-1]['session'], 'session-original')
        capture = json.loads((self.work / 'capture.json').read_text())
        self.assertIn('本轮只读', capture['prompt'])
        self.assertIn('--session-id', capture['args'])

    def test_realistic_streaming_events_are_private(self):
        result, records = self.run_dispatch('streaming', args=('--read-only',))
        self.assertEqual(result.returncode, 0)
        self.assertEqual([r['status'] for r in records], ['running', 'needs_review'])
        self.assertEqual(records[-1]['calls'], 1)
        self.assertEqual(records[-1]['tool_errors'], 0)
        self.assertNotIn('SECRET', result.stdout + result.stderr)

    def test_protocol_failures_never_echo_untrusted_logs(self):
        cases = ('invalid', 'invalid_utf8', 'duplicate_key', 'nan', 'non_object', 'unknown',
                 'oversized', 'bad_status', 'no_session', 'wrong_cwd', 'duplicate_session',
                 'no_final', 'incomplete', 'empty_report', 'wrong_final', 'bad_reason',
                 'no_newline', 'after_final', 'nonzero', 'error')
        for case in cases:
            with self.subTest(case=case):
                result, records = self.run_dispatch(case)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(records[-1]['status'], 'failed')
                self.assertNotIn('SECRET', result.stdout + result.stderr)
                self.assertNotIn('PRIVATE_TOKEN', result.stdout)
                self.assertFalse(any(r['status'] == 'needs_review' for r in records))

    def test_allowlisted_diagnostics(self):
        result, records = self.run_dispatch('error')
        self.assertEqual(records[-1]['diagnostics'], ['EACCES'])
        self.assertEqual(records[-1]['hint'], 'Host denied access to the DSH headless profile')

    def test_resume_rejections(self):
        for case, error in (('resume_error', 'resume_rejected'),
                            ('resume_dir', 'resume_workspace_mismatch'),
                            ('wrong_sid', 'session_workspace_mismatch')):
            result, records = self.run_dispatch(case, args=('--resume', 'session-original'))
            self.assertEqual(result.returncode, 1)
            self.assertEqual(records[-1]['error'], error)
            self.assertNotIn('SECRET', result.stdout)

    def test_tool_errors_require_review(self):
        result, records = self.run_dispatch('tool_error')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(records[-1]['tool_errors'], 1)

    def test_doctor_help_only(self):
        result, records = self.run_dispatch(args=('--doctor',), task='')
        self.assertEqual(result.returncode, 0)
        self.assertEqual(records[-1]['status'], 'ready')
        self.assertFalse(records[-1]['model_called'])
        self.assertFalse((self.work / 'capture.json').exists())
        for case, error in (('missing', 'doctor_missing_options'), ('help_fail', 'doctor_help_failed')):
            result, records = self.run_dispatch(case, args=('--doctor',), task='')
            self.assertEqual(result.returncode, 1)
            self.assertEqual(records[-1]['error'], error)
            self.assertNotIn('SECRET', result.stdout)

    def test_guards(self):
        cases = [((), '', self.env, 'empty_task'),
                 (('--timeout','0'), 'x', self.env, 'invalid_timeout'),
                 (('--resume',' '), 'x', self.env, 'invalid_session_id'),
                 (('--doctor','--read-only'), '', self.env, 'doctor_incompatible_options'),
                 ((), 'x', dict(self.env, CODEX_DSH_WORKER='1'), 'recursive_dispatch_forbidden')]
        for args, task, env, error in cases:
            result, records = self.run_dispatch(args=args, task=task, env=env)
            self.assertEqual(result.returncode, 1)
            self.assertEqual(records[-1]['error'], error)
        self.assertFalse((self.work / 'capture.json').exists())

    def test_missing_executable_safe_error(self):
        empty_bin = self.base / 'empty-bin'
        empty_bin.mkdir()
        result, records = self.run_dispatch(env=dict(self.env, PATH=str(empty_bin)))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(records[-1]['diagnostics'], ['ENOENT'])
        self.assertEqual(records[-1]['error'], 'io_or_startup_failed')

    def assert_child_released(self):
        with (self.work / 'child.lock').open() as stream:
            fcntl.flock(stream, fcntl.LOCK_EX | fcntl.LOCK_NB)

    def test_timeout_cleans_group_even_after_leader_exits(self):
        for case in ('hang', 'orphan'):
            with self.subTest(case=case):
                result, records = self.run_dispatch(case, args=('--timeout','1'))
                self.assertEqual(result.returncode, 1)
                self.assertEqual(records[-1]['error'], 'timeout')
                self.assert_child_released()
        result, _ = self.run_dispatch()
        self.assertEqual(result.returncode, 0, 'lock must be released after failure')

    def test_normal_completion_cleans_descendants(self):
        result, _ = self.run_dispatch('descendant')
        self.assertEqual(result.returncode, 0)
        self.assert_child_released()

    def test_doctor_timeout(self):
        result, records = self.run_dispatch('hang', args=('--doctor','--timeout','1'), task='')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(records[-1]['error'], 'timeout')

    def start_hanging(self):
        process = subprocess.Popen([sys.executable, '-B', str(DISPATCH), '--timeout','8'],
                                   stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                   text=True, cwd=self.work, env=dict(self.env, FAKE_CASE='hang'))
        self.addCleanup(lambda: process.poll() is None and process.kill())
        process.stdin.write('fixture')
        process.stdin.close()
        process.stdin = None
        self.assertEqual(json.loads(process.stdout.readline())['status'], 'running')
        return process

    def test_directory_lock_and_symlink_alias(self):
        process = self.start_hanging()
        alias = self.base / 'alias'
        alias.symlink_to(self.work, target_is_directory=True)
        result, records = self.run_dispatch(cwd=alias)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(records[-1]['error'], 'directory_locked')
        process.send_signal(signal.SIGTERM)
        output, errors = process.communicate(timeout=6)
        self.assertEqual(errors, '')
        self.assertEqual(json.loads(output)['error'], 'interrupted')
        self.assert_child_released()

    def test_interrupt_signals_clean_group_and_allow_recovery(self):
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP):
            with self.subTest(signal=sig):
                process = self.start_hanging()
                process.send_signal(sig)
                output, errors = process.communicate(timeout=6)
                self.assertEqual(process.returncode, 1)
                self.assertEqual(errors, '')
                self.assertEqual(json.loads(output)['error'], 'interrupted')
                self.assert_child_released()
                result, _ = self.run_dispatch(args=('--resume','session-fake'))
                self.assertEqual(result.returncode, 0)


class CleanupFailureTests(unittest.TestCase):
    def setUp(self):
        spec = importlib.util.spec_from_file_location('partner_dispatch_test', DISPATCH)
        self.module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.module)

    def test_permission_denial_is_explicit_and_does_not_echo_exception(self):
        # Pure mocks: do not repeat process-control operations denied by a host.
        module = self.module
        process = Mock(pid=123)
        with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                patch.object(module.os, 'killpg', side_effect=PermissionError('SECRET')):
            with self.assertRaises(module.Failure) as raised:
                module.stop(process)
        self.assertEqual(str(raised.exception), 'process_group_cleanup_denied')
        process.wait.assert_not_called()

    def test_live_or_already_reaped_leader_does_not_allow_eperm_retry(self):
        module = self.module
        for before, after in ((None, None), (0, 0)):
            with self.subTest(before=before):
                process = Mock(pid=123)
                process.poll.side_effect = [before, after]
                with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                        patch.object(module.os, 'killpg', side_effect=PermissionError(errno.EPERM, 'SECRET')) as killpg:
                    with self.assertRaisesRegex(module.Failure, '^process_group_cleanup_denied$'):
                        module.stop(process)
                killpg.assert_called_once_with(123, signal.SIGTERM)
                process.wait.assert_not_called()

    def test_reaps_zombie_before_term_without_skipping_descendants(self):
        module = self.module
        process = Mock(pid=123)
        process.poll.return_value = 0
        order = []
        with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                patch.object(module.os, 'killpg', side_effect=lambda pid, sig: order.append(sig)), \
                patch.object(module.time, 'sleep', side_effect=lambda delay: order.append(delay)):
            process.poll.side_effect = lambda: order.append('poll') or 0
            module.stop(process)
        self.assertEqual(order, ['poll', signal.SIGTERM, 1, 'poll', signal.SIGKILL])
        process.wait.assert_called_once_with()

    def test_mac_exit_race_retries_once_after_reaping(self):
        module = self.module
        for race_signal in (signal.SIGTERM, signal.SIGKILL):
            for descendants in (False, True):
                with self.subTest(signal=race_signal, descendants=descendants):
                    process = Mock(pid=123)
                    process.poll.side_effect = ([None, 0, 0] if race_signal == signal.SIGTERM
                                                else [None, None, 0])
                    calls = []
                    def killpg(pid, sig):
                        calls.append(sig)
                        if sig == race_signal and calls.count(sig) == 1:
                            raise PermissionError(errno.EPERM, 'SECRET')
                        if sig == race_signal and not descendants:
                            raise ProcessLookupError
                    with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                            patch.object(module.os, 'killpg', side_effect=killpg), \
                            patch.object(module.time, 'sleep') as sleep:
                        module.stop(process)
                    expected = ([signal.SIGTERM, signal.SIGTERM] if race_signal == signal.SIGTERM
                                else [signal.SIGTERM, signal.SIGKILL, signal.SIGKILL])
                    if race_signal == signal.SIGTERM and descendants:
                        expected.append(signal.SIGKILL)
                    self.assertEqual(calls, expected)
                    process.wait.assert_called_once_with()
                    if race_signal == signal.SIGTERM and not descendants:
                        sleep.assert_not_called()
                    else:
                        sleep.assert_called_once_with(1)

    def test_eperm_after_race_retry_is_not_hidden(self):
        module = self.module
        for sig in (signal.SIGTERM, signal.SIGKILL):
            with self.subTest(signal=sig):
                process = Mock(pid=123)
                process.poll.side_effect = ([None, 0] if sig == signal.SIGTERM else [None, None, 0])
                errors = [PermissionError(errno.EPERM, 'SECRET')] * 2
                if sig == signal.SIGKILL:
                    errors.insert(0, None)
                with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                        patch.object(module.os, 'killpg', side_effect=errors) as killpg, \
                        patch.object(module.time, 'sleep'):
                    with self.assertRaisesRegex(module.Failure, '^process_group_cleanup_denied$'):
                        module.stop(process)
                self.assertEqual(killpg.call_count, len(errors))
                process.wait.assert_not_called()

    def test_absent_group_waits_without_sleep_or_sigkill(self):
        module = self.module
        process = Mock(pid=123)
        with patch.object(module.signal, 'signal', return_value=signal.SIG_DFL), \
                patch.object(module.os, 'killpg', side_effect=ProcessLookupError) as killpg, \
                patch.object(module.time, 'sleep') as sleep:
            module.stop(process)
        killpg.assert_called_once_with(123, signal.SIGTERM)
        process.wait.assert_called_once_with()
        sleep.assert_not_called()

    def test_doctor_does_not_emit_before_cleanup(self):
        module = self.module
        args = Mock(timeout=10)
        for denied in (False, True):
            with self.subTest(cleanup_denied=denied):
                process = Mock()
                process.wait.return_value = 0
                def launch(*args, **kwargs):
                    kwargs['stdout'].write(' '.join(module.REQUIRED_OPTIONS).encode())
                    return process
                order = []
                def cleanup(process):
                    order.append('cleanup')
                    if denied:
                        raise module.Failure('process_group_cleanup_denied')
                with patch.object(module.subprocess, 'Popen', side_effect=launch), \
                        patch.object(module, 'child_env', return_value={}), \
                        patch.object(module.signal, 'alarm'), \
                        patch.object(module, 'stop', side_effect=cleanup), \
                        patch.object(module, 'emit', side_effect=lambda **record: order.append(record)):
                    if denied:
                        with self.assertRaises(module.Failure):
                            module.doctor(args)
                        self.assertEqual(order, ['cleanup'])
                    else:
                        self.assertEqual(module.doctor(args), 0)
                        self.assertEqual(order[0], 'cleanup')
                        self.assertEqual(order[1]['status'], 'ready')


class ProtocolTests(unittest.TestCase):
    """In-memory protocol regression; real child-process coverage is retained above."""
    setUp = CleanupFailureTests.setUp

    def run_events(self, events):
        module = self.module
        process = Mock()
        process.stdin = io.BytesIO()
        process.stdout = io.BytesIO(b''.join(json.dumps(e).encode() + b'\n' for e in events))
        process.wait.return_value = 0
        records = []
        args = Mock(read_only=True, resume=None, timeout=10)
        with patch.object(module.subprocess, 'Popen', return_value=process), \
                patch.object(module, 'child_env', return_value={}), \
                patch.object(module.signal, 'alarm'), patch.object(module, 'stop'), \
                patch.object(module, 'emit', side_effect=lambda **r: records.append(r)):
            try:
                module.run(args, 'fixture task', dict(calls=0, tool_errors=0))
            except module.Failure as exc:
                return records, str(exc)
        return records, None

    def session(self):
        return {'type':'session', 'sessionId':'session-fixture', 'cwd':os.getcwd()}

    def final(self):
        return {'type':'final', 'sessionId':'session-fixture',
                'reason':{'kind':'completed'}, 'text':'Reviewed fixture report'}

    def test_rc4_stream_and_tool_statuses(self):
        for status, errors in (('completed', 0), ('success', 0), ('error', 1)):
            with self.subTest(status=status):
                events = [self.session(), {'type':'status','phase':'turn_start'},
                          {'type':'status','phase':'step_start'},
                          {'type':'thinking','text':'SECRET_THINKING'},
                          {'type':'text','text':'SECRET_TEXT'}, {'type':'tool_call'},
                          {'type':'tool_result','status':status},
                          {'type':'status','phase':'step_end','detail':'SECRET_STATUS'},
                          {'type':'status','phase':'turn_end'}, self.final()]
                records, error = self.run_events(events)
                self.assertIsNone(error)
                self.assertEqual([r['status'] for r in records], ['running', 'needs_review'])
                self.assertEqual(records[-1]['calls'], 1)
                self.assertEqual(records[-1]['tool_errors'], errors)
                self.assertNotIn('SECRET', json.dumps(records))

    def test_streaming_does_not_relax_sequence_or_unknown_checks(self):
        for kind in ('status', 'thinking', 'text'):
            event = {'type':kind,'text':'SECRET'}
            self.assertEqual(self.run_events([event])[1], 'missing_session')
            self.assertEqual(self.run_events([self.session(), self.final(), event])[1], 'event_after_final')
        records, error = self.run_events([self.session(), {'type':'unrecognized','text':'SECRET'}])
        self.assertEqual(error, 'unknown_event')
        self.assertNotIn('SECRET', json.dumps(records))

    def test_child_env_preserves_nonindexed_git_configuration(self):
        fixture = {'GIT_CONFIG_GLOBAL':'/fixture/global', 'GIT_CONFIG_COUNT':'1',
                   'GIT_CONFIG_KEY_0':'fixture.key', 'GIT_CONFIG_VALUE_0':'fixture-value',
                   'CODEX_DSH_WORKER':'1'}
        with patch.dict(self.module.os.environ, fixture, clear=True):
            self.assertEqual(self.module.child_env(),
                             {'GIT_CONFIG_GLOBAL':'/fixture/global', 'CODEX_DSH_WORKER':'1'})

    def test_subprocess_fixture_does_not_capture_host_git_configuration(self):
        with patch.dict(os.environ, {'GIT_CONFIG_GLOBAL':'HOST_PRIVATE_FIXTURE',
                                     'GIT_CONFIG_VALUE_7':'HOST_PRIVATE_FIXTURE'}):
            test = DispatchTests()
            try:
                test.setUp()
                self.assertFalse(any(key.startswith('GIT_CONFIG_') for key in test.env))
                self.assertNotIn('HOST_PRIVATE_FIXTURE', test.env.values())
            finally:
                test.doCleanups()


if __name__ == '__main__':
    unittest.main()
