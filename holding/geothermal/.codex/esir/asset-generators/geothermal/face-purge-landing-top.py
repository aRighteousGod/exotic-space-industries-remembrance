"""Select the authored top-facing basis from the verified compact centered art.

The previous bottom-facing candidate is an exact half-turn of these same pixels.
Reuse the protected compact PNGs without copying or re-encoding any image.
"""
import argparse
import copy
import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
spec = importlib.util.spec_from_file_location('landing_basis', Path(__file__).with_name('orient-purge-landing.py'))
basis = importlib.util.module_from_spec(spec)
spec.loader.exec_module(basis)


def validate(path):
    receipt = json.loads(path.read_text())
    basis.checked(receipt['generator'])
    previous = basis.checked(receipt['previous_orientation'])
    basis.validate(previous)
    source = json.loads(basis.checked(receipt['previous_catalogue']).read_text())
    actual = json.loads(basis.checked(receipt['catalogue']).read_text())
    expected = copy.deepcopy(source)
    foam = expected['purge']['foam']
    parts = [foam['splash']] + foam['additional_splashes']
    old = json.loads(previous.read_text())
    for part, row in zip(parts, old['variants']):
        assert part == row['derived_part']
        part.clear(); part.update(row['source_part'])
        entry = next(f for f in expected['files'] if f['target'] == part['body'])
        original = basis.checked(row['source'])
        entry.update(source=str(original.relative_to(ROOT)), sha256=basis.sha(original))
    expected['sources'] += [receipt['previous_catalogue'], receipt['generator']]
    for change in receipt['implementation_changes']:
        assert change['path'].replace('\\', '/') == 'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua'
        entry = next(r for r in expected['implementation'] if r['path'] == change['path'])
        assert entry['sha256'] == change['before']
        entry['sha256'] = change['after']
    expected.pop('landing_orientation')
    expected['landing_facing'] = 'authored-top-toward-source'
    assert expected == actual and foam['oriented_splashes'] is True
    for row in actual['files']:
        assert basis.sha(ROOT / row['source']) == row['sha256']
    for row in actual['sources'] + actual['implementation']:
        basis.checked(row)
    return {'variants': 3, 'frames': 96, 'top_faces_source': True,
            'exact_previous_half_turn': True, 'original_compact_files_reused': True,
            'gameplay_changed': False, 'rendered': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--validate', type=Path)
    args = parser.parse_args()
    if args.validate:
        print(json.dumps(validate(args.validate.resolve()))); return
    if not args.catalogue or not args.output:
        parser.error('Need the previous bottom-facing catalogue and a fresh output')
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / 'output') and not output.exists()
    source = args.catalogue.resolve(strict=True)
    catalogue = json.loads(source.read_text())
    previous = basis.checked(catalogue['landing_orientation'])
    basis.validate(previous)
    for row in catalogue['files']:
        assert basis.sha(ROOT / row['source']) == row['sha256']
    for row in catalogue['sources']:
        basis.checked(row)
    changes = []
    for row in catalogue['implementation']:
        digest = basis.sha(ROOT / row['path'])
        if digest != row['sha256']:
            assert row['path'].replace('\\', '/') == 'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua'
            changes.append({'path': row['path'], 'before': row['sha256'], 'after': digest})
            row['sha256'] = digest
    foam = catalogue['purge']['foam']
    parts = [foam['splash']] + foam['additional_splashes']
    for part, row in zip(parts, json.loads(previous.read_text())['variants']):
        assert part == row['derived_part']
        part.clear(); part.update(row['source_part'])
        original = basis.checked(row['source'])
        entry = next(f for f in catalogue['files'] if f['target'] == part['body'])
        entry.update(source=str(original.relative_to(ROOT)), sha256=basis.sha(original))
    catalogue.pop('landing_orientation')
    catalogue['landing_facing'] = 'authored-top-toward-source'
    for path in (source, Path(__file__).resolve()):
        catalogue['sources'].append(basis.bound(path))
    output.mkdir(parents=True)
    destination = output / 'native-catalogue.json'
    destination.write_text(json.dumps(catalogue, indent=2) + '\n')
    receipt = {'schema': 1, 'generator': basis.bound(Path(__file__)),
               'previous_catalogue': basis.bound(source), 'previous_orientation': basis.bound(previous),
               'catalogue': basis.bound(destination), 'implementation_changes': changes,
               'native_axis_run': 'e880c1a28479470ca0fe6c25c954cc95',
               'motion_acceptance': 'pending', 'rendered': False}
    receipt_path = output / 'top-facing.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps(validate(receipt_path)))


if __name__ == '__main__':
    main()
