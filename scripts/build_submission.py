"""Build or verify a reproducible, offline DSH Partner submission ZIP."""
import argparse
import io
import json
import os
from pathlib import Path
import stat
import sys
import zipfile
import zlib

import check_plugin_package as source
from package_validation import SOURCE_ID, SUBMISSION_ID, check_payload, load_json, require

MAX_ARCHIVE = 16 * 1024 * 1024


def reject_symlink_components(path):
    # Check lexical components before resolving; do not follow even in-tree links.
    absolute = Path(os.path.abspath(path))
    for component in (absolute, *absolute.parents):
        require(not component.is_symlink(), 'symlink path components are not allowed')
    return absolute


def submission_files():
    source.check()
    files = {}
    for name in sorted(source.EXPECTED):
        data = (source.PLUGIN / name).read_bytes()
        target = name.replace('skills/' + SOURCE_ID + '/', 'skills/' + SUBMISSION_ID + '/', 1)
        if name == '.codex-plugin/plugin.json':
            manifest = load_json(data)
            manifest['name'] = SUBMISSION_ID
            data = (json.dumps(manifest, ensure_ascii=False, indent=2) + '\n').encode('utf-8')
        elif name.endswith(('SKILL.md', 'openai.yaml')):
            text = data.decode('utf-8')
            for old, new in (
                ('$' + SOURCE_ID + ':' + SOURCE_ID, '$' + SUBMISSION_ID + ':' + SUBMISSION_ID),
                ('name: ' + SOURCE_ID + '\n', 'name: ' + SUBMISSION_ID + '\n'),
                ('plugins/' + SOURCE_ID + '/skills/' + SOURCE_ID + '/', 'skills/' + SUBMISSION_ID + '/'),
                ('skills/' + SOURCE_ID + '/', 'skills/' + SUBMISSION_ID + '/'),
            ):
                text = text.replace(old, new)
            # Environment variables and runtime artifact directory names are compatibility APIs.
            data = text.encode('utf-8')
        files[target] = data
    license_path = reject_symlink_components(source.ROOT / 'LICENSE')
    require(license_path.is_file(), 'missing source MIT LICENSE')
    files['LICENSE'] = license_path.read_bytes()
    check_payload(files, SUBMISSION_ID, with_license=True)
    return files


def standard_archive():
    """Generate the only accepted bytes from this checkout, without filesystem writes."""
    files = submission_files()
    buffer = io.BytesIO()
    # Stored entries avoid compression-library version differences.
    with zipfile.ZipFile(buffer, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(files.items()):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = (stat.S_IFREG | 0o644) << 16
            archive.writestr(info, data)
    data = buffer.getvalue()
    require(len(data) <= MAX_ARCHIVE, 'archive too large')
    # Read back only our own archive; never parse or execute a candidate ZIP.
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        require({info.filename: archive.read(info) for info in archive.infolist()} == files,
                'generated archive differs from package files')
    return data, load_json(files['.codex-plugin/plugin.json'])['version']


def build(output):
    data, version = standard_archive()
    target = reject_symlink_components(output)
    require(target.parent.is_dir(), 'output parent must already exist')
    require(not target.exists(), 'output already exists; refusing to overwrite')
    require(not target.is_relative_to(source.PLUGIN), 'output must be outside the plugin directory')
    # Exclusive creation also rejects an existing target introduced after preflight.
    with target.open('xb') as stream:
        stream.write(data)
    return version


def verify(path):
    target = reject_symlink_components(path)
    require(target.is_file() and target.stat().st_size <= MAX_ARCHIVE, 'invalid archive file/size')
    with target.open('rb') as stream:
        candidate = stream.read(MAX_ARCHIVE + 1)
    require(len(candidate) <= MAX_ARCHIVE, 'archive too large')
    standard, version = standard_archive()
    require(candidate == standard, 'archive does not exactly match the current checkout')
    return version


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--output', type=Path, help='create a new ZIP; never overwrite')
    mode.add_argument('--verify', type=Path, help='require exact ZIP byte equality with this checkout')
    args = parser.parse_args()
    try:
        version = build(args.output) if args.output is not None else verify(args.verify)
    except (ValueError, OSError, KeyError, TypeError, SyntaxError, zipfile.BadZipFile,
            RuntimeError, UnicodeError, zlib.error) as exc:
        print('[build-submission] ERROR: ' + str(exc), file=sys.stderr)
        return 1
    print('[build-submission] Validated DSH Partner ' + version + ' (offline; no official approval implied).')
    return 0


if __name__ == '__main__':
    sys.exit(main())
