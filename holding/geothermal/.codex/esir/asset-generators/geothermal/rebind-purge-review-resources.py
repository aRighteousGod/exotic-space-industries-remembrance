"""Refresh only the graphical review adapter binding after per-run storage sizing.

All art, prototype, timing and gameplay fields remain exactly unchanged. The old
catalogue and native receipts remain historical evidence with their old bindings.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound = lambda p: {'path': str(Path(p).resolve().relative_to(ROOT)), 'sha256': sha(p)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = args.catalogue.resolve(strict=True)
    output = args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old = json.loads(source.read_text())
    new = copy.deepcopy(old)
    changes = []
    for row in new['implementation']:
        current = sha(ROOT/row['path'])
        if current != row['sha256']:
            assert row['path'].replace('\\', '/') == 'scripts/qc/geothermal-presentation/render.py'
            changes.append({'path': row['path'], 'before': row['sha256'], 'after': current})
            row['sha256'] = current
    assert len(changes) == 1
    for row in old['files']:
        assert sha(ROOT/row['source']) == row['sha256']
    for row in old['sources']:
        assert sha(ROOT/row['path']) == row['sha256']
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
               'changes': changes, 'added_sources': added, 'media_unchanged': True,
               'prototype_and_gameplay_fields_unchanged': True,
               'reason': 'Per-run graphical scratch estimate passed to managed storage; no shared default change'}
    (output/'resource-binding.json').write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps({'catalogue': str(target), 'changes': changes, 'media_unchanged': True}))


if __name__ == '__main__':
    main()
