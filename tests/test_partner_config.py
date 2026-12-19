"""Report directory defaults, legacy compatibility and override precedence."""
import os
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] /
                       'plugins/codex-dsh-partner/skills/codex-dsh-partner/scripts'))
import partner_config as config


class PartnerConfigTests(unittest.TestCase):
    def artifact_dir(self, env):
        with patch.dict(os.environ, env, clear=True):
            return config.get_artifact_dir()

    def test_default_base_uses_new_identity(self):
        result = self.artifact_dir({})
        self.assertEqual(result.parents[2], Path(tempfile.gettempdir()) / 'codex-dsh-partner')

    def test_legacy_override_is_compatible(self):
        result = self.artifact_dir({'DEEPSEEK_FORGE_ARTIFACT_DIR': '/tmp/legacy-reports'})
        self.assertEqual(result.parents[2], Path('/tmp/legacy-reports'))

    def test_new_override_takes_priority_over_legacy(self):
        result = self.artifact_dir({
            'CODEX_DSH_PARTNER_ARTIFACT_DIR': '/tmp/partner-reports',
            'DEEPSEEK_FORGE_ARTIFACT_DIR': '/tmp/legacy-reports',
        })
        self.assertEqual(result.parents[2], Path('/tmp/partner-reports'))

    def test_new_override_preserves_isolation_without_creating_directories(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp) / 'reports'
            env = {'CODEX_DSH_PARTNER_ARTIFACT_DIR': str(base),
                   'CODEX_THREAD_ID': 'thread/with spaces'}
            first, second = self.artifact_dir(env), self.artifact_dir(env)
            self.assertEqual(first.parents[2], base)
            self.assertEqual(first.parent.name, 'thread-with-spaces')
            self.assertEqual(first.parent, second.parent)
            self.assertNotEqual(first, second)
            self.assertFalse(base.exists())
