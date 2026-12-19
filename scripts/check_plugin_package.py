"""Offline structural checks for the portable skill-only package."""
import argparse
import ast
import json
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/codex-dsh-partner'
EXPECTED = {
    '.codex-plugin/plugin.json',
    'skills/codex-dsh-partner/SKILL.md',
    'skills/codex-dsh-partner/agents/openai.yaml',
    'skills/codex-dsh-partner/scripts/dispatch.py',
    'skills/codex-dsh-partner/scripts/branch_surgery.py',
    'skills/codex-dsh-partner/scripts/partner_config.py',
}


def check(clean=False):
    # Check the traversal roots before enumerating anything below them.
    for path in (ROOT / 'plugins', PLUGIN):
        if path.is_symlink() or not path.is_dir():
            raise ValueError('plugin roots must be real directories, not symlinks')
    paths = list(PLUGIN.rglob('*'))
    files, directories = set(), set()
    bytecode, caches = [], []
    expected_dirs = {str(parent) for name in EXPECTED
                     for parent in Path(name).parents if str(parent) != '.'}
    for path in paths:
        if path.is_symlink():
            raise ValueError('symlinks are not allowed in the plugin package')
        relative = str(path.relative_to(PLUGIN))
        mode = path.lstat().st_mode
        if stat.S_ISREG(mode):
            if path.suffix == '.pyc':
                bytecode.append(path)
            else:
                files.add(relative)
        elif stat.S_ISDIR(mode):
            if path.name == '__pycache__':
                caches.append(path)
            else:
                directories.add(relative)
        else:
            raise ValueError('unexpected non-regular package entry: ' + relative)
    # Validate all entries before cleanup; never recursively delete directories.
    if files != EXPECTED or directories - expected_dirs:
        raise ValueError('unexpected or missing plugin entries: ' +
                         str(sorted((files ^ EXPECTED) | (directories - expected_dirs))))
    if not clean and (bytecode or caches):
        raise ValueError('plugin contains bytecode; use --clean')
    manifest = json.loads((PLUGIN / '.codex-plugin/plugin.json').read_text())
    version = manifest['version']
    if (manifest['name'] != 'codex-dsh-partner' or not isinstance(version, str)
            or not re.fullmatch(r'\d+\.\d+\.\d+(?:-[A-Za-z0-9.-]+)?(?:\+[A-Za-z0-9.-]+)?', version)
            or manifest['skills'] != './skills' or 'mcpServers' in manifest):
        raise ValueError('manifest must describe a versioned codex-dsh-partner skill-only package')
    marketplace = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
    if marketplace['name'] != 'codex-dsh-partner' or not any(
            p['name'] == 'codex-dsh-partner' and p['source']['path'] == './plugins/codex-dsh-partner'
            for p in marketplace['plugins']):
        raise ValueError('invalid marketplace source')
    skill = (PLUGIN / 'skills/codex-dsh-partner/SKILL.md').read_text()
    if not skill.startswith('---\nname: codex-dsh-partner\n') or '\ndescription:' not in skill:
        raise ValueError('missing skill frontmatter')
    agent = (PLUGIN / 'skills/codex-dsh-partner/agents/openai.yaml').read_text()
    if 'allow_implicit_invocation: true' not in agent or '$codex-dsh-partner:codex-dsh-partner' not in agent:
        raise ValueError('missing agent trigger policy')
    for path in PLUGIN.rglob('*.py'):
        ast.parse(path.read_text(), filename=str(path), feature_version=(3, 9))
    for name in ('README.md', 'README.zh-CN.md'):
        if 'version-v' + version + '-blue' not in (ROOT / name).read_text():
            raise ValueError('README version badge mismatch')
    for name in ('.codex-plugin', '.mcp.json', 'skills', 'mcp'):
        if (ROOT / name).exists():
            raise ValueError('runtime files must live inside plugin')
    for name in ('check-plugin-package.sh', 'reinstall-local-plugin.sh'):
        if not (ROOT / 'scripts' / name).stat().st_mode & 0o111:
            raise ValueError('shell entrypoint must remain executable')
    if clean:
        for path in bytecode:
            if not stat.S_ISREG(path.lstat().st_mode):
                raise ValueError('cleanup target changed type')
            path.unlink()
        for path in sorted(caches, key=lambda p: len(p.parts), reverse=True):
            # rmdir only removes an empty directory; it never removes contents.
            if path.is_symlink():
                raise ValueError('cleanup target changed type')
            path.rmdir()
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--clean', action='store_true', help='remove plugin bytecode before checking')
    args = parser.parse_args()
    try:
        version = check(args.clean)
    except (ValueError, OSError, KeyError, SyntaxError) as exc:
        print('[check-plugin-package] ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print('[check-plugin-package] All checks passed for codex-dsh-partner ' + version + ' (skill-only).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
