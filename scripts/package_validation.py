"""Shared offline package contract (Python 3.9+, standard library only)."""
import ast
import json
from pathlib import PurePosixPath
import re
import struct
from urllib.parse import urlsplit
import zlib

REPOSITORY = 'https://github.com/SivanCola/codex-dsh-partner'
SOURCE_ID = 'codex-dsh-partner'
SUBMISSION_ID = 'dsh-partner'
MAX_FILE = 5 * 1024 * 1024


def expected_files(identity):
    return {'.codex-plugin/plugin.json', 'assets/logo.png', 'assets/composer.png',
            *('skills/' + identity + '/' + name for name in (
                'SKILL.md', 'agents/openai.yaml', 'scripts/dispatch.py',
                'scripts/branch_surgery.py', 'scripts/partner_config.py'))}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check_text(value, limit, field):
    require(isinstance(value, str) and bool(value.strip()) and len(value) <= limit,
            'invalid ' + field + ': expected nonempty text of at most ' + str(limit) + ' characters')


def load_json(data):
    def pairs(items):
        result = {}
        for key, value in items:
            require(key not in result, 'duplicate JSON key: ' + key)
            result[key] = value
        return result
    return json.loads(data, object_pairs_hook=pairs)


def check_png(data):
    """Check chunk CRCs and bounded, complete PNG scanlines, including Adam7."""
    require(len(data) <= MAX_FILE and data.startswith(b'\x89PNG\r\n\x1a\n'), 'invalid PNG signature/size')
    offset, chunks, compressed = 8, [], bytearray()
    while offset < len(data):
        require(offset + 12 <= len(data), 'truncated PNG chunk')
        length, kind = struct.unpack('>I4s', data[offset:offset + 8])
        end = offset + 12 + length
        require(end <= len(data), 'truncated PNG payload')
        payload = data[offset + 8:end - 4]
        crc = struct.unpack('>I', data[end - 4:end])[0]
        require(zlib.crc32(kind + payload) & 0xffffffff == crc, 'invalid PNG CRC')
        require(kind not in (b'acTL', b'fcTL', b'fdAT'), 'animated PNG is not an icon')
        require(kind in (b'IHDR', b'PLTE', b'IDAT', b'IEND') or kind[0] & 32,
                'unknown critical PNG chunk')
        chunks.append((kind, payload))
        if kind == b'IDAT':
            compressed.extend(payload)
        offset = end
    kinds = [kind for kind, _ in chunks]
    require(kinds and kinds[0] == b'IHDR' and kinds[-1] == b'IEND'
            and kinds.count(b'IHDR') == kinds.count(b'IEND') == 1
            and chunks[-1][1] == b'' and len(chunks[0][1]) == 13, 'invalid PNG structure')
    width, height, depth, color, compression, filtering, interlace = struct.unpack('>IIBBBBB', chunks[0][1])
    depths = {0: (1, 2, 4, 8, 16), 2: (8, 16), 3: (1, 2, 4, 8), 4: (8, 16), 6: (8, 16)}
    require(width == height and 48 <= width <= 4096, 'PNG must be square, 48-4096 pixels')
    require(depth in depths.get(color, ()) and compression == filtering == 0
            and interlace in (0, 1), 'unsupported PNG header')
    require(b'IDAT' in kinds, 'PNG has no image data')
    first, last = kinds.index(b'IDAT'), len(kinds) - 1 - kinds[::-1].index(b'IDAT')
    require(all(kind == b'IDAT' for kind in kinds[first:last + 1]), 'nonconsecutive PNG image data')
    if color == 3:
        palettes = [payload for kind, payload in chunks if kind == b'PLTE']
        require(len(palettes) == 1 and 0 < len(palettes[0]) <= 3 * (2 ** depth)
                and len(palettes[0]) % 3 == 0 and kinds.index(b'PLTE') < first, 'invalid PNG palette')
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color]
    passes = [(0, 0, 1, 1)] if not interlace else [
        (0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4),
        (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
    rows = []
    for x, y, dx, dy in passes:
        w, h = max(0, (width - x + dx - 1) // dx), max(0, (height - y + dy - 1) // dy)
        if w and h:
            rows.extend([1 + (w * channels * depth + 7) // 8] * h)
    expected = sum(rows)
    decoder = zlib.decompressobj()
    pixels = decoder.decompress(bytes(compressed), expected + 1)
    require(len(pixels) == expected and decoder.eof and not decoder.unused_data
            and not decoder.unconsumed_tail, 'invalid PNG pixel stream')
    cursor = 0
    for size in rows:
        require(pixels[cursor] <= 4, 'invalid PNG scanline filter')
        cursor += size


def check_manifest(manifest, identity):
    require(isinstance(manifest, dict), 'manifest must be an object')
    require(manifest.get('name') == identity and manifest.get('skills') == './skills'
            and manifest.get('requires_local_executor') is True, 'invalid skill/local executor identity')
    version = manifest.get('version')
    require(isinstance(version, str) and re.fullmatch(
        r'(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)\.(?:0|[1-9]\d*)(?:-[A-Za-z0-9.-]+)?(?:\+[A-Za-z0-9.-]+)?', version),
        'invalid semantic version')
    require(not set(manifest) - {'name', 'version', 'description', 'author', 'license',
            'homepage', 'repository', 'requires_local_executor', 'skills', 'interface', 'extensions'},
            'unexpected manifest fields; package must remain skill-only')
    require(manifest.get('license') == 'MIT' and manifest.get('repository') == REPOSITORY
            and manifest.get('homepage') == REPOSITORY
            and manifest.get('author') == {'name': 'SivanCola', 'url': REPOSITORY}, 'invalid license/author/repository')
    interface = manifest.get('interface', {})
    require(isinstance(interface, dict), 'invalid interface')
    for key, expected in {'displayName': 'DSH Partner', 'developerName': 'SivanCola',
                          'category': 'Developer Tools', 'capabilities': [],
                          'logo': './assets/logo.png', 'composerIcon': './assets/composer.png',
                          'websiteURL': REPOSITORY}.items():
        require(interface.get(key) == expected, 'invalid interface.' + key)
    for key, limit in (('shortDescription', 30), ('defaultPrompt', 128)):
        check_text(interface.get(key), limit, 'interface.' + key)
    prompt = interface['defaultPrompt']
    require(prompt.isascii() and '@' not in prompt and '$' not in prompt, 'defaultPrompt must be a short English request')
    for key, doc in (('supportURL', 'support'), ('privacyPolicyURL', 'privacy'), ('termsOfServiceURL', 'terms')):
        require(interface.get(key) == REPOSITORY + '/blob/main/docs/' + doc + '.md', 'invalid interface.' + key)
    for key, value in interface.items():
        if key.endswith('URL'):
            parsed = urlsplit(value)
            require(parsed.scheme == 'https' and parsed.netloc and not parsed.username
                    and not parsed.password, 'URLs must be public HTTPS URLs')
    extensions = manifest.get('extensions', {})
    require(isinstance(extensions, dict) and set(extensions) == {'com.openai'}, 'invalid publication extension')
    openai = extensions['com.openai']
    require(isinstance(openai, dict) and set(openai) == {'publication'}, 'invalid com.openai extension')
    publication = openai['publication']
    require(isinstance(publication, dict) and set(publication) == {'translations', 'release_notes'}, 'invalid publication fields')
    translations = publication['translations']
    require(isinstance(translations, dict) and set(translations) == {'zh-CN'}, 'invalid translations')
    chinese = translations['zh-CN']
    require(isinstance(chinese, dict) and set(chinese) == {'subtitle', 'description'}, 'translation must contain only subtitle/description')
    check_text(chinese['subtitle'], 30, 'Chinese subtitle')
    check_text(manifest.get('description'), 4000, 'description')
    check_text(interface.get('longDescription'), 4000, 'interface.longDescription')
    check_text(chinese['description'], 4000, 'Chinese description')
    notes = publication['release_notes']
    require(isinstance(notes, str) and notes.strip() and notes.isascii(), 'release_notes must be English')
    return version


def check_payload(files, identity, with_license=False):
    expected = expected_files(identity) | ({'LICENSE'} if with_license else set())
    require(set(files) == expected, 'unexpected or missing package files: ' + str(sorted(set(files) ^ expected)))
    for name, data in files.items():
        require(isinstance(data, bytes) and len(data) <= MAX_FILE, 'package file too large: ' + name)
        require(str(PurePosixPath(name)) == name and '..' not in PurePosixPath(name).parts
                and not name.startswith('/') and '\\' not in name, 'unsafe package path')
    version = check_manifest(load_json(files['.codex-plugin/plugin.json']), identity)
    for icon in ('logo', 'composer'):
        check_png(files['assets/' + icon + '.png'])
    prefix = 'skills/' + identity + '/'
    skill = files[prefix + 'SKILL.md'].decode('utf-8')
    require(skill.startswith('---\nname: ' + identity + '\n') and '\ndescription:' in skill, 'invalid skill frontmatter')
    agent = files[prefix + 'agents/openai.yaml'].decode('utf-8')
    require('display_name: "DSH Partner"' in agent and 'allow_implicit_invocation: true' in agent
            and '$' + identity + ':' + identity in agent, 'invalid skill agent metadata')
    if identity == SUBMISSION_ID:
        for text in (skill, agent):
            require(not any(old in text for old in (
                '$codex-dsh-partner', 'skills/codex-dsh-partner/', 'plugins/codex-dsh-partner/',
                'name: codex-dsh-partner')), 'unconverted submission reference')
    for name, data in files.items():
        if name.endswith('.py'):
            ast.parse(data.decode('utf-8'), filename=name, feature_version=(3, 9))
    if with_license:
        require(files['LICENSE'].startswith(b'MIT License\n') and b'SivanCola' in files['LICENSE'], 'missing MIT license')
    return version
