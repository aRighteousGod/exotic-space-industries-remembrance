"""Bind the native side-cover correction to the accepted, unmodified turret art.

The original eight base views, all heads and accepted top-facing foam are reused.
The withdrawn two-view foundation derivative is not an input to this catalogue.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ALLOWED = {
    'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
    'scripts/qc/geothermal-presentation/render.py',
    'scripts/qc/geothermal-presentation/visual-purge.lua',
}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def bound(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path.relative_to(ROOT)), 'sha256': digest(path)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.catalogue.resolve(strict=True)
    output = args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old = json.loads(source.read_text())
    assert old['landing_facing'] == 'authored-top-toward-source'
    assert old['purge']['base']['height'] == 235, 'Use original foundation crop'
    new = copy.deepcopy(old)
    changes = []
    for row in new['implementation']:
        current = digest(ROOT/row['path'])
        if current != row['sha256']:
            assert row['path'].replace('\\', '/') in ALLOWED
            changes.append({'path': row['path'], 'before': row['sha256'], 'after': current})
            row['sha256'] = current
    assert {r['path'].replace('\\', '/') for r in changes} == ALLOWED
    for row in old['files']:
        assert digest(ROOT/row['source']) == row['sha256']
    for row in old['sources']:
        assert digest(ROOT/row['path']) == row['sha256']
    added = [bound(p) for p in (source, Path(__file__), ROOT/'scripts/qc/native-tests/managed.ps1',
                               ROOT/'scripts/esir-housekeeping.ps1')]
    new['sources'] += added
    check = copy.deepcopy(new)
    check['sources'] = old['sources']
    check['implementation'] = old['implementation']
    assert check == old
    output.mkdir(parents=True)
    target = output/'native-catalogue.json'
    target.write_text(json.dumps(new, indent=2)+'\n')
    receipt = {'schema': 1, 'source_catalogue': bound(source), 'catalogue': bound(target),
               'changes': changes, 'added_sources': added, 'all_media_unchanged': True,
               'catalogue_presentation_fields_unchanged': True,
               'foundation_derivative': 'withdrawn; original eight views retained',
               'prototype_change': 'E/W covers outward .5 tile; 3x3 selection; collision and real ports unchanged',
               'acceptance': 'Small diagonal overhang accepted by user; native verification pending'}
    (output/'cover-edge-binding.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'catalogue': str(target), 'changes': len(changes), 'all_media_unchanged': True}))


if __name__ == '__main__':
    main()
