"""Minimal report-path configuration for the standalone branch planner only."""

import hashlib
import os
from pathlib import Path
import re
import tempfile
import uuid


def _component(value):
    return re.sub(r'[^A-Za-z0-9_.-]+', '-', value).strip('.-') or 'session'


def get_artifact_dir():
    """Return an isolated report directory without creating it.

    CODEX_DSH_PARTNER_ARTIFACT_DIR overrides the temporary base, falling back
    to DEEPSEEK_FORGE_ARTIFACT_DIR for compatibility. CODEX_THREAD_ID groups
    reports. Each invocation gets a distinct run directory.
    """
    base = Path(os.environ.get('CODEX_DSH_PARTNER_ARTIFACT_DIR',
                              os.environ.get('DEEPSEEK_FORGE_ARTIFACT_DIR',
                                             str(Path(tempfile.gettempdir()) / 'codex-dsh-partner')))).expanduser()
    repo = hashlib.sha256(str(Path.cwd().resolve()).encode()).hexdigest()[:12]
    thread = _component(os.environ.get('CODEX_THREAD_ID', 'local'))
    return base / repo / thread / ('run-' + uuid.uuid4().hex[:12])
