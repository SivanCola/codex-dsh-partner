"""Offline structural checks for the portable skill-only package."""
import argparse
import json
from pathlib import Path
import stat
import sys
import zlib
from package_validation import MAX_FILE, check_payload, expected_files, SOURCE_ID

ROOT = Path(__file__).resolve().parents[1]
PLUGIN = ROOT / 'plugins/codex-dsh-partner'
EXPECTED = expected_files(SOURCE_ID)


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
    if any((PLUGIN / name).stat().st_size > MAX_FILE for name in EXPECTED):
        raise ValueError('package file too large')
    version = check_payload({name: (PLUGIN / name).read_bytes() for name in EXPECTED}, SOURCE_ID)
    marketplace = json.loads((ROOT / '.agents/plugins/marketplace.json').read_text())
    if (marketplace.get('interface', {}).get('displayName') != 'DSH Partner'
            or marketplace['name'] != 'codex-dsh-partner' or not any(
            p['name'] == 'codex-dsh-partner' and p['source']['path'] == './plugins/codex-dsh-partner'
            for p in marketplace['plugins'])):
        raise ValueError('invalid marketplace source')
    for name in ('README.md', 'README.zh-CN.md'):
        readme_path = ROOT / name
        if readme_path.is_symlink():
            raise ValueError('README must not be a symlink')
        readme = readme_path.read_text(encoding='utf-8')
        if 'version-v' + version + '-blue' not in readme:
            raise ValueError('README version badge mismatch')
        for term in ('# DSH Partner', 'SivanCola', 'macOS/Linux', 'Python 3.9+',
                     'dsh', 'codex plugin add codex-dsh-partner@codex-dsh-partner',
                     'docs/privacy.md', 'docs/support.md', 'docs/terms.md',
                     '/releases', 'DSH Partner'):
            if term not in readme:
                raise ValueError('README missing required item: ' + term)
    docs = ROOT / 'docs'
    if docs.is_symlink() or not docs.is_dir():
        raise ValueError('docs must be a real directory')
    for name in ('privacy', 'support', 'terms', 'submission'):
        path = docs / (name + '.md')
        if path.is_symlink() or not path.is_file():
            raise ValueError('missing policy/submission document: ' + name)
        text = path.read_text(encoding='utf-8')
        if 'English' not in text or '中文' not in text:
            raise ValueError('policy/submission document must be bilingual: ' + name)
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
    except (ValueError, OSError, KeyError, TypeError, SyntaxError, zlib.error) as exc:
        print('[check-plugin-package] ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print('[check-plugin-package] All checks passed for codex-dsh-partner ' + version + ' (skill-only).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
