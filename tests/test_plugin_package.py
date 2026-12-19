"""Portable package/installer tests in isolated copies; never invoke real Codex."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/codex-dsh-partner'
IGNORE_BYTECODE = shutil.ignore_patterns('__pycache__', '*.pyc')
FAKE_CODEX = r'''
import json, os, shutil, sys
from pathlib import Path
root = Path.cwd()
args = sys.argv[1:]
home = Path(os.environ['CODEX_HOME'])
with (home / 'calls.jsonl').open('a') as f:
    f.write(json.dumps(args) + '\n')
case = os.getenv('FAKE_INSTALL_CASE', '')
if args[:2] == ['marketplace', 'remove']:
    if case in ('first', 'similar', 'wrong_code'):
        text = 'Error: marketplace `codex-dsh-partner` is not configured or installed'
        print(text + (' extra failure' if case == 'similar' else ''), file=sys.stderr)
        sys.exit(2 if case == 'wrong_code' else 1)
    if case == 'marketplace_error':
        print('Error: permission denied', file=sys.stderr)
        sys.exit(3)
if args[:2] == ['marketplace', 'add'] and case == 'add_error':
    sys.exit(4)
if args == ['remove', 'codex-dsh-partner@codex-dsh-partner'] and case == 'plugin_error':
    sys.exit(5)
if args == ['add', 'codex-dsh-partner@codex-dsh-partner']:
    if case == 'plugin_add_error':
        sys.exit(6)
    source = root / 'plugins/codex-dsh-partner'
    version = json.loads((source / '.codex-plugin/plugin.json').read_text())['version']
    target = home / 'plugins/cache/codex-dsh-partner/codex-dsh-partner' / version
    shutil.copytree(source, target)
    if case == 'bad_cache':
        (target / '.mcp.json').write_text('{}')
'''


class PluginPackageTests(unittest.TestCase):
    def copy_repo(self, base):
        target = base / 'checkout'
        target.mkdir()
        for name in ('plugins', 'scripts', '.agents'):
            shutil.copytree(ROOT / name, target / name, ignore=IGNORE_BYTECODE)
        for name in ('README.md', 'README.zh-CN.md'):
            shutil.copy2(ROOT / name, target / name)
        return target

    def check(self, root, *args):
        return subprocess.run([shutil.which('bash'), str(root / 'scripts/check-plugin-package.sh'), *args],
                              capture_output=True, text=True, timeout=10)

    def version(self, root, version):
        manifest = root / 'plugins/codex-dsh-partner/.codex-plugin/plugin.json'
        data = json.loads(manifest.read_text())
        old = data['version']
        data['version'] = version
        manifest.write_text(json.dumps(data))
        for name in ('README.md', 'README.zh-CN.md'):
            path = root / name
            path.write_text(path.read_text().replace('version-v' + old + '-blue',
                                                     'version-v' + version + '-blue'))

    def test_check_source_package(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = self.check(self.copy_repo(Path(tmp)))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_copy_ignores_host_bytecode_without_removing_it(self):
        # Synthetic host, so no user file is ever deleted or changed by the test.
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            synthetic = self.copy_repo(base)
            cache = synthetic / 'plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts/__pycache__'
            cache.mkdir()
            sentinel = cache / 'host.pyc'
            sentinel.write_bytes(b'protected')
            from unittest.mock import patch
            destination = base / 'destination'
            destination.mkdir()
            with patch.dict(self.copy_repo.__globals__, ROOT=synthetic):
                root = self.copy_repo(destination)
            self.assertEqual(sentinel.read_bytes(), b'protected')
            self.assertFalse(list((root / 'plugins').rglob('*.pyc')))
            self.assertEqual(self.check(root).returncode, 0)

    def test_check_cleanup_and_reject_dead_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_repo(Path(tmp))
            plugin = root / 'plugins/codex-dsh-partner'
            bytecode = plugin / 'skills/codex-dsh-partner/scripts/__pycache__'
            bytecode.mkdir()
            (bytecode / 'sentinel.pyc').write_bytes(b'fixture')
            (plugin / 'loose.pyc').write_bytes(b'fixture')
            self.assertNotEqual(self.check(root).returncode, 0)
            result = self.check(root, '--clean')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertFalse(bytecode.exists())
            self.assertFalse((plugin / 'loose.pyc').exists())
            (plugin / '.mcp.json').write_text('{}')
            self.assertNotEqual(self.check(root).returncode, 0)

    def test_cleanup_rejects_symlink_roots_without_touching_external_content(self):
        for relative in ('plugins', 'plugins/codex-dsh-partner'):
            with self.subTest(root=relative), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp).resolve()
                root = self.copy_repo(base)
                original = root / relative
                external = base / 'external-package'
                # Both move endpoints are verified temporary test paths.
                self.assertIn(base, original.resolve().parents)
                self.assertIn(base, external.resolve().parents)
                original.rename(external)
                protected = external / 'protected.pyc'
                protected.write_bytes(b'keep outside link')
                original.symlink_to(external, target_is_directory=True)
                result = self.check(root, '--clean')
                self.assertNotEqual(result.returncode, 0)
                self.assertIn('symlink', result.stderr)
                self.assertEqual(protected.read_bytes(), b'keep outside link')

    def test_check_never_follows_internal_cleanup_symlinks(self):
        for kind in ('file', 'directory', 'dangling'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as tmp:
                base = Path(tmp)
                root = self.copy_repo(base)
                outside = base / 'outside'
                outside.mkdir()
                protected = outside / 'protected.pyc'
                protected.write_text('keep')
                target = {'file': protected, 'directory': outside,
                          'dangling': base / 'missing'}[kind]
                link = root / 'plugins/codex-dsh-partner/__pycache__'
                link.symlink_to(target, target_is_directory=kind == 'directory')
                self.assertNotEqual(self.check(root, '--clean').returncode, 0)
                self.assertEqual(protected.read_text(), 'keep')

    def test_cleanup_preserves_unexpected_content_and_pyc_directories(self):
        for relative in ('ordinary.pyc', '__pycache__', 'ordinary-directory'):
            with self.subTest(directory=relative), tempfile.TemporaryDirectory() as tmp:
                root = self.copy_repo(Path(tmp))
                plugin = root / 'plugins/codex-dsh-partner'
                directory = plugin / relative
                directory.mkdir()
                protected = directory / 'notes.txt'
                protected.write_text('keep')
                bytecode = plugin / 'safe-to-clean.pyc'
                bytecode.write_bytes(b'also keep on preflight failure')
                self.assertNotEqual(self.check(root, '--clean').returncode, 0)
                self.assertEqual(protected.read_text(), 'keep')
                self.assertTrue(bytecode.exists())

    def test_dynamic_version_and_badge_mismatch(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = self.copy_repo(Path(tmp))
            self.version(root, '0.4.2')
            result = self.check(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('0.4.2', result.stdout)
            readme = root / 'README.md'
            readme.write_text(readme.read_text().replace('version-v0.4.2-blue', 'version-v0.1.0-blue'))
            self.assertNotEqual(self.check(root).returncode, 0)

    def install_fixture(self, base, case='', dry_run=False, version=None):
        root = self.copy_repo(base)
        if version:
            self.version(root, version)
        home = base / 'missing-codex-home'
        fakebin = base / 'bin'
        fakebin.mkdir()
        for command in ('codex', 'python3'):
            (fakebin / command).symlink_to(sys.executable)
        for command in ('dirname', 'bash', 'mkdir'):
            (fakebin / command).symlink_to(shutil.which(command))
        (root / 'plugin').write_text(FAKE_CODEX)
        env = dict(os.environ, PATH=str(fakebin), CODEX_HOME=str(home), FAKE_INSTALL_CASE=case)
        command = [shutil.which('bash'), str(root / 'scripts/reinstall-local-plugin.sh')]
        if dry_run:
            command.append('--dry-run')
        before = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
        result = subprocess.run(command, cwd=root, env=env, text=True, capture_output=True, timeout=10)
        after = {str(p.relative_to(root)): p.read_bytes() for p in root.rglob('*') if p.is_file()}
        self.assertEqual(before, after)
        return root, home, result

    def test_installer_dry_run_changes_nothing_and_never_calls_codex(self):
        with tempfile.TemporaryDirectory() as tmp:
            root, home, result = self.install_fixture(Path(tmp), dry_run=True, version='0.4.2')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn(str(home), result.stdout)
            self.assertIn('0.4.2', result.stdout)
            self.assertFalse(home.exists())

    def test_fake_install_verifies_dynamic_cache_and_rejects_stale_files(self):
        for case in ('', 'first', 'bad_cache'):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root, home, result = self.install_fixture(Path(tmp), case=case, version='0.4.2')
                self.assertEqual(result.returncode, 1 if case == 'bad_cache' else 0,
                                 result.stdout + result.stderr)
                calls = [json.loads(line) for line in (home / 'calls.jsonl').read_text().splitlines()]
                self.assertEqual(calls, [['marketplace', 'remove', 'codex-dsh-partner'],
                                         ['marketplace', 'add', str(root)],
                                         ['remove', 'codex-dsh-partner@codex-dsh-partner'],
                                         ['add', 'codex-dsh-partner@codex-dsh-partner']])
                self.assertTrue((home / 'plugins/cache/codex-dsh-partner/codex-dsh-partner/0.4.2').is_dir())

    def test_installer_stops_on_every_substantive_cli_error(self):
        for case, code, count in (('similar', 1, 1), ('wrong_code', 2, 1),
                                  ('marketplace_error', 3, 1), ('add_error', 4, 2),
                                  ('plugin_error', 5, 3), ('plugin_add_error', 6, 4)):
            with self.subTest(case=case), tempfile.TemporaryDirectory() as tmp:
                root, home, result = self.install_fixture(Path(tmp), case=case)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                self.assertEqual(len((home / 'calls.jsonl').read_text().splitlines()), count)
                self.assertFalse((home / 'plugins/cache').exists())

    def test_skill_is_portable_without_global_resources(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            portable = base / 'portable-plugin'
            shutil.copytree(PLUGIN, portable, ignore=IGNORE_BYTECODE)
            dispatch = portable / 'skills/codex-dsh-partner/scripts/dispatch.py'
            result = subprocess.run([sys.executable, '-B', str(dispatch), '--help'],
                                    cwd=base, env=dict(os.environ, CODEX_HOME=str(base / 'empty-home')),
                                    capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 0)
            self.assertIn('--doctor', result.stdout)
            agent = (portable / 'skills/codex-dsh-partner/agents/openai.yaml').read_text()
            self.assertIn('allow_implicit_invocation: true', agent)
            self.assertIn('$codex-dsh-partner:codex-dsh-partner', agent)


if __name__ == '__main__':
    unittest.main()
