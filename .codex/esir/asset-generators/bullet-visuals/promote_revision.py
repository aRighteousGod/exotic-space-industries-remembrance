"""Prepare or execute an exact replacement of the existing bullet sprite family."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import shutil
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[4]
SHIPPING = ROOT/'../salvo-projectile-effects/salvo-projectile-effects/graphics/bullet-visuals'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run(root, execute=False):
    packed = root/'packed'
    manifest = json.loads((packed/'manifest.json').read_text())
    assert manifest['quality'] == 'ultra' and len(manifest['families']) == 11
    sheets = [s for f in manifest['families'] for s in f['sheets']]
    expected = 75 if manifest.get('separate_body') else 53
    assert len(sheets) == expected and len({s['filename'] for s in sheets}) == expected
    names = {s['filename'] for s in sheets}
    existing = {p.name for p in SHIPPING.glob('*.png')}
    body_names = {s['filename'] for s in sheets if s['kind'] == 'body'}
    assert existing == names or existing == names-body_names, 'Unexpected shipping files'
    copies = []
    for sheet in sheets:
        name = sheet['filename']
        assert Path(name).name == name and sheet['lossless_verified']
        source, target = packed/name, SHIPPING/name
        assert sha(source) == sheet['sha256']
        copies.append((source, target))
    table = packed/'bullet-visual-assets.lua'
    content = table.read_bytes()
    current = re.sub(rb'ei_graphics_6_path\s*\.\.\s*"graphics/bullet-', b'"__salvo-projectile-effects__/graphics/bullet-', content)
    if current != content:
        # Keep the historical export intact. The prepared inventory hashes
        # the actual module that will ship with this version of the library.
        table = root/'salvo-bullet-visual-assets.lua'
        table.write_bytes(current)
    copies.append((table, SHIPPING.parents[1]/'lib/bullet-visual-assets.lua'))
    rows = [{'source':str(s.relative_to(ROOT)), 'target':str(t.relative_to(ROOT)),
             'before_sha256':sha(t) if t.exists() else None, 'after_sha256':sha(s)} for s, t in copies]
    inventory = root/'replacement.json'
    if execute:
        prepared = json.loads(inventory.read_text())
        assert prepared['status'] == 'prepared' and prepared['files'] == rows, 'Source or target changed after preparation'
        for (source, target), row in zip(copies, rows):
            assert (sha(target) if target.exists() else None) == row['before_sha256']
            shutil.copyfile(source, target)
            assert sha(target) == row['after_sha256']
    result = {'status':'applied' if execute else 'prepared', 'timestamp':datetime.now(timezone.utc).isoformat(),
              'quality':manifest['quality'], 'revision':manifest['presentation_revision'],
              'families':11, 'atlases':expected, 'added':len(names-existing), 'retired':0, 'files':rows}
    (root/('replacement-applied.json' if execute else 'replacement.json')).write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k != 'files'}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--execute', action='store_true')
    args = parser.parse_args()
    run(args.root.resolve(), args.execute)
