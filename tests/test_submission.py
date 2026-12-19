"""Offline submission archive regressions; no model or network access."""
import json
import copy
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.checkout = Path(temporary.name).resolve() / 'checkout'
        self.copy_checkout(ROOT, self.checkout)

    def copy_checkout(self, source, target):
        target.mkdir()
        for name in ('plugins', 'scripts', '.agents', 'docs'):
            shutil.copytree(source / name, target / name,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
        for name in ('README.md', 'README.zh-CN.md', 'LICENSE'):
            shutil.copy2(source / name, target / name)

    def run_builder(self, *args):
        return subprocess.run([sys.executable, '-B', str(self.checkout / 'scripts/build_submission.py'),
                                *map(str, args)], capture_output=True, text=True, timeout=15)

    def repack(self, source, target, mutate=lambda entries: None):
        with zipfile.ZipFile(source) as archive:
            entries = [(copy.copy(info), archive.read(info)) for info in archive.infolist()]
        mutate(entries)
        with zipfile.ZipFile(target, 'w') as archive:
            for info, data in entries:
                archive.writestr(info, data)

    def test_rejects_syntax_valid_script_edit(self):
        good, bad = self.checkout / 'good.zip', self.checkout / 'bad.zip'
        result = self.run_builder('--output', good)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.repack(good, bad)
        self.assertEqual(bad.read_bytes(), good.read_bytes())
        def mutate(entries):
            for index, (info, data) in enumerate(entries):
                if info.filename == 'skills/dsh-partner/scripts/dispatch.py':
                    entries[index] = (info, data + b'\n# unexpected edit\n')
        self.repack(good, bad, mutate)
        self.assertNotEqual(self.run_builder('--verify', bad).returncode, 0)

    def test_reproducible_transformed_archive_and_no_overwrite(self):
        with tempfile.TemporaryDirectory() as tmp:
            first, second = Path(tmp).resolve() / 'first.zip', Path(tmp).resolve() / 'second.zip'
            for output in (first, second):
                result = self.run_builder('--output', output)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
                result = self.run_builder('--verify', output)
                self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(first.read_bytes(), second.read_bytes())
            before = first.read_bytes()
            self.assertNotEqual(self.run_builder('--output', first).returncode, 0)
            self.assertEqual(first.read_bytes(), before)
            link = Path(tmp).resolve() / 'linked.zip'
            link.symlink_to(first)
            self.assertNotEqual(self.run_builder('--output', link).returncode, 0)
            self.assertNotEqual(self.run_builder('--verify', link).returncode, 0)
            self.assertEqual(first.read_bytes(), before)
            linked_directory = Path(tmp).resolve() / 'linked-directory'
            linked_directory.symlink_to(Path(tmp).resolve(), target_is_directory=True)
            self.assertNotEqual(self.run_builder('--output', linked_directory / 'third.zip').returncode, 0)
            self.assertFalse((Path(tmp) / 'third.zip').exists())
            with zipfile.ZipFile(first) as archive:
                names = archive.namelist()
                manifest = json.loads(archive.read('.codex-plugin/plugin.json'))
                self.assertEqual(manifest['name'], 'dsh-partner')
                expected_manifest = json.loads((self.checkout / 'plugins/codex-dsh-partner/.codex-plugin/plugin.json').read_text())
                expected_manifest['name'] = 'dsh-partner'
                self.assertEqual(manifest, expected_manifest)
                self.assertTrue(manifest['requires_local_executor'])
                self.assertIn('zh-CN', manifest['extensions']['com.openai']['publication']['translations'])
                self.assertIn('skills/dsh-partner/SKILL.md', names)
                skill = archive.read('skills/dsh-partner/SKILL.md').decode()
                self.assertIn('name: dsh-partner\n', skill)
                self.assertNotIn('skills/codex-dsh-partner/', skill)
                agent = archive.read('skills/dsh-partner/agents/openai.yaml').decode()
                self.assertIn('$dsh-partner:dsh-partner', agent)
                self.assertNotIn('$codex-dsh-partner', agent)
                self.assertEqual(manifest['interface']['websiteURL'],
                                 'https://github.com/SivanCola/codex-dsh-partner')
                self.assertIn('LICENSE', names)
                for script in ('dispatch.py', 'branch_surgery.py', 'partner_config.py'):
                    self.assertEqual(archive.read('skills/dsh-partner/scripts/' + script),
                                     (self.checkout / 'plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts' / script).read_bytes())

    def test_rejects_unsafe_archives(self):
        with tempfile.TemporaryDirectory() as tmp:
            good = Path(tmp).resolve() / 'good.zip'
            result = self.run_builder('--output', good)
            self.assertEqual(result.returncode, 0, result.stderr)
            baseline = Path(tmp).resolve() / 'baseline.zip'
            self.repack(good, baseline)
            self.assertEqual(baseline.read_bytes(), good.read_bytes())
            for prefix, suffix in ((b'unexpected', b''), (b'', b'unexpected')):
                extra = Path(tmp).resolve() / 'extra.zip'
                extra.write_bytes(prefix + good.read_bytes() + suffix)
                self.assertNotEqual(self.run_builder('--verify', extra).returncode, 0)
            for bad_name in ('../escape', '/absolute', 'skills\\escape', '.env',
                             '.agents/plugins/marketplace.json', '__pycache__/x.pyc'):
                with self.subTest(name=bad_name):
                    bad = Path(tmp).resolve() / 'bad.zip'
                    def add_entry(entries):
                        info = copy.copy(entries[0][0])
                        info.filename = bad_name
                        entries.append((info, b'fixture'))
                    self.repack(good, bad, add_entry)
                    self.assertNotEqual(self.run_builder('--verify', bad).returncode, 0)
            for mutation in ('duplicate', 'symlink', 'old-id', 'fake-png'):
                with self.subTest(mutation=mutation):
                    bad = Path(tmp).resolve() / 'bad.zip'
                    def mutate(entries):
                        for index, (info, data) in enumerate(entries):
                            if mutation == 'symlink' and info.filename == 'assets/logo.png':
                                info.external_attr = 0o120777 << 16
                            if mutation == 'old-id' and info.filename == '.codex-plugin/plugin.json':
                                data = data.replace(b'"name": "dsh-partner"', b'"name": "codex-dsh-partner"', 1)
                            if mutation == 'fake-png' and info.filename == 'assets/logo.png':
                                data = b'not a PNG'
                            entries[index] = (info, data)
                        if mutation == 'duplicate':
                            entries.append(next((copy.copy(info), data) for info, data in entries if info.filename == 'LICENSE'))
                    import warnings
                    with warnings.catch_warnings():
                        warnings.simplefilter('ignore', UserWarning)
                        self.repack(good, bad, mutate)
                    self.assertNotEqual(self.run_builder('--verify', bad).returncode, 0)

    def test_clean_copy_preserves_host_bytecode(self):
        script_dir = self.checkout / 'plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts'
        result = subprocess.run([sys.executable, '-c',
                                 'import sys; sys.dont_write_bytecode = False; sys.pycache_prefix = None; '
                                 'sys.path.insert(0, sys.argv[1]); import partner_config',
                                 str(script_dir)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        bytecode = list(script_dir.rglob('*.pyc'))
        self.assertTrue(bytecode)
        before = {path: path.read_bytes() for path in bytecode}
        clean = self.checkout.parent / 'clean'
        self.copy_checkout(self.checkout, clean)
        self.checkout = clean
        result = self.run_builder('--output', clean / 'submission.zip')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(before, {path: path.read_bytes() for path in before})


if __name__ == '__main__':
    unittest.main()
