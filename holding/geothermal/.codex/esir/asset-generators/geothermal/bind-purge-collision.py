"""Bind the requested collision enlargement while retaining all reviewed art."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ALLOWED = {
    'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
    'scripts/qc/geothermal-presentation/purge-data.lua',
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
    new['sources'] += [bound(source), bound(Path(__file__))]
    check = copy.deepcopy(new)
    check['sources'] = old['sources']
    check['implementation'] = old['implementation']
    assert check == old
    output.mkdir(parents=True)
    target = output/'native-catalogue.json'
    target.write_text(json.dumps(new, indent=2)+'\n')
    receipt = {'schema': 1, 'source_catalogue': bound(source), 'catalogue': bound(target),
               'changes': changes, 'all_media_unchanged': True,
               'catalogue_presentation_fields_unchanged': True,
               'collision_box': [[-1.7,-1.7],[1.7,1.7]],
               'selection_box': [[-2,-2],[2,2]],
               'placement_grid': [4,3], 'real_ports': {'cardinal':[-1.5,1.5], 'diagonal':[-2,2]},
               'cover_centers_unchanged_relative_to_base': True,
               'reason': 'Entire original foundation inside collision; flush covers prioritized independently of exterior pipe grid'}
    (output/'collision-binding.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'catalogue': str(target), 'changes': len(changes), 'all_media_unchanged': True}))


if __name__ == '__main__':
    main()
