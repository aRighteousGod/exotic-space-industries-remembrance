"""Replace only chassis facings4/8; losslessly pad the six retained atlas cells."""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, write_frame
spec = importlib.util.spec_from_file_location('crop_render', Path(__file__).with_name('pack-render.py'))
crop_render = importlib.util.module_from_spec(spec); spec.loader.exec_module(crop_render)
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound = lambda p: {'path': str(Path(p).resolve().relative_to(ROOT)), 'sha256': sha(p)}


def checked(row):
    path = (ROOT/row['path']).resolve()
    assert path.is_relative_to(ROOT) and sha(path) == row['sha256']
    return path


def validate(path):
    receipt = json.loads(path.read_text())
    for row in receipt['inputs']:
        checked(row)
    source = json.loads(checked(receipt['source_catalogue']).read_text())
    actual = json.loads(checked(receipt['catalogue']).read_text())
    expected = copy.deepcopy(source)
    old = source['purge']['base']; new = receipt['new_part']
    original_crop = json.loads(checked(receipt['original_crop']).read_text())
    assert receipt['old_crop'] == original_crop['crop']
    l, t, r, b = receipt['crop']; ol, ot, ora, ob = receipt['old_crop']
    assert 0 <= l <= ol < ora <= r <= 618 and 0 <= t <= ot < ob <= b <= 618
    assert new == {**old, 'width': r-l, 'height': b-t,
                   'shift': [old['shift'][0]+(l+r-ol-ora)/2*old['scale']/32,
                             old['shift'][1]+(t+b-ot-ob)/2*old['scale']/32]}
    assert len(receipt['passes']) == 2 and {p['role'] for p in receipt['passes']} == {'body', 'shadow'}
    expected['purge']['base'] = new
    expected['foundation_contact_fit'] = receipt['fit']
    expected['sources'] += receipt['added_sources']
    offset = receipt['old_cell_offset']
    assert offset == [ol-l, ot-t]
    # Equal affine pixel-center placement proves every retained pixel's position.
    for axis, size in enumerate(('width', 'height')):
        displacement = ((offset[axis]-(new[size]-old[size])/2)*old['scale']/32
                        + new['shift'][axis]-old['shift'][axis])
        assert abs(displacement) < 1e-12
    for role in receipt['passes']:
        assert set(role['replacements']) == {'4', '8'}
        pixels, depth, metadata = read_frame(checked(role['old']))
        result, result_depth, result_metadata = read_frame(checked(role['new']))
        assert depth == result_depth == 16 and metadata == result_metadata
        assert result.shape[:2] == (new['height'], new['width']*8)
        for index in range(8):
            cell = result[:, index*new['width']:(index+1)*new['width']]
            if index in (3, 7):
                raw, d, m = read_frame(checked(role['replacements'][str(index+1)]))
                l, t, r, b = receipt['crop']
                assert d == depth and m == metadata and np.array_equal(cell, raw[t:b, l:r])
            else:
                restored = np.zeros_like(cell)
                restored[offset[1]:offset[1]+old['height'], offset[0]:offset[0]+old['width']] = pixels[:, index*old['width']:(index+1)*old['width']]
                assert np.array_equal(cell, restored)
        entry = next(f for f in expected['files'] if f['target'] == old[role['role']])
        entry.update(source=role['new']['path'], sha256=role['new']['sha256'])
    assert expected == actual
    for row in actual['files']:
        assert sha(ROOT/row['source']) == row['sha256']
    for row in actual['sources']+actual['implementation']:
        checked(row)
    return {'changed_facings': [4, 8], 'unchanged_facings': [1, 2, 3, 5, 6, 7],
            'passes': 2, 'exact_retained_rgba': True, 'retained_world_displacement': 0,
            'corrected_cells_match_completed_render_crop': True, 'gameplay_changed': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path)
    parser.add_argument('--old-crop', type=Path)
    parser.add_argument('--render', type=Path)
    parser.add_argument('--fit', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--validate', type=Path)
    args = parser.parse_args()
    if args.validate:
        print(json.dumps(validate(args.validate.resolve()))); return
    if not all((args.catalogue, args.old_crop, args.render, args.fit, args.output)):
        parser.error('Need catalogue, old crop, completed two-view render, fit and fresh output')
    output = args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    source = args.catalogue.resolve(strict=True)
    catalogue = json.loads(source.read_text())
    old = copy.deepcopy(catalogue['purge']['base'])
    crop = json.loads(args.old_crop.read_text())
    fit = json.loads(args.fit.read_text())
    manifest_path = args.render/'factorio-preset-render-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    journal_path = args.render/'frame-journal.json'
    journal = json.loads(journal_path.read_text())
    assert journal['frames'] == [1, 2] and set(journal['complete']) == {'1', '2'}
    assert journal['folders'] == ['Object', 'Shadow']
    assert all(set(row) == {'Object', 'Shadow'} for row in journal['complete'].values())
    contract = journal['contract']
    assert contract['role'] == 'base' and contract['camera_ortho'] == manifest['ortho_scale']
    argv = contract['argv']
    for name, value in {'--frames': '2', '--directions': '2', '--animation-frames': '1',
                        '--initial-angle': '135', '--rotation-denominator': '2',
                        '--ortho-scale': '9.65625', '--resolution': '618',
                        '--quality': 'ultra', '--passes': 'object,shadow'}.items():
        assert argv[argv.index(name)+1] == value
    assert '--no-normalize' in argv and Path(argv[argv.index('--input')+1]) == Path(manifest['source'])
    for path, digest in contract['bindings'].items():
        assert sha(path) == digest
    assert sha(manifest['source']) == fit['prepared_sha256']
    assert manifest['frames'] == manifest['directions'] == 2 and manifest['initial_angle'] == 135
    assert manifest['rotation_denominator'] == 2 and manifest['ortho_scale'] == 9.65625
    assert manifest['animation_frames'] == 1 and manifest['normalization']['enabled'] is False
    assert manifest['quality'] == 'ultra' and manifest['scene']['render_quality']['output_dimensions'] == [618, 618]
    assert manifest['geothermal_asset_role'] == 'base' and manifest['geothermal_source_sha256'] == fit['prepared_sha256']
    assert manifest['preflight']['passed'] and not manifest['preflight']['framing']['framing_risk']
    assert set(manifest['passes']) == {'object', 'shadow'}
    assert old['columns'] == 8 and old['width'] == crop['frame_width'] and old['height'] == crop['frame_height']
    assert old['scale'] == crop['scale'] and old['shift'] == crop['shift']
    for row in catalogue['files']:
        assert sha(ROOT/row['source']) == row['sha256']
    for row in catalogue['sources']+catalogue['implementation']:
        checked(row)
    rectangle = list(crop['crop'])
    replacements = {}
    for role, folder in (('body', 'Object'), ('shadow', 'Shadow')):
        replacements[role] = {}
        for frame, facing in ((1, 4), (2, 8)):
            path = args.render/folder/f'{frame:04d}.png'
            assert sha(path) == journal['complete'][str(frame)][folder]['sha256']
            pixels, depth, metadata = read_frame(path)
            assert pixels.shape == (618, 618, 8) and depth == 16
            bounds = crop_render.visible_bounds(pixels, depth, folder)
            assert bounds and min(bounds[0], bounds[1], 618-bounds[2], 618-bounds[3]) >= 4
            rectangle = [min(rectangle[0], bounds[0]-4), min(rectangle[1], bounds[1]-4),
                         max(rectangle[2], bounds[2]+4), max(rectangle[3], bounds[3]+4)]
            replacements[role][str(facing)] = bound(path)
    l, t, r, b = rectangle
    ol, ot, ora, ob = crop['crop']
    offset = [ol-l, ot-t]
    new = {**old, 'width': r-l, 'height': b-t,
           'shift': [old['shift'][0]+(l+r-ol-ora)/2*old['scale']/32,
                     old['shift'][1]+(t+b-ot-ob)/2*old['scale']/32]}
    output.mkdir(parents=True)
    passes = []
    for role, name in (('body', 'base.png'), ('shadow', 'base_shadow.png')):
        entry = next(f for f in catalogue['files'] if f['target'] == old[role])
        old_path = ROOT/entry['source']
        pixels, depth, metadata = read_frame(old_path)
        assert pixels.shape == (old['height'], old['width']*8, 8)
        result = np.zeros((new['height'], new['width']*8, 8), dtype=np.uint8)
        for index in range(8):
            cell = result[:, index*new['width']:(index+1)*new['width']]
            if index in (3, 7):
                raw, d, m = read_frame(checked(replacements[role][str(index+1)]))
                assert d == depth and m == metadata
                cell[:] = raw[t:b, l:r]
            else:
                cell[offset[1]:offset[1]+old['height'], offset[0]:offset[0]+old['width']] = pixels[:, index*old['width']:(index+1)*old['width']]
        target = output/name
        write_frame(target, result, depth, metadata)
        passes.append({'role': role, 'old': bound(old_path), 'new': bound(target), 'replacements': replacements[role]})
        entry.update(source=str(target.relative_to(ROOT)), sha256=sha(target))
    catalogue['purge']['base'] = new
    catalogue['foundation_contact_fit'] = bound(args.fit)
    added = [bound(p) for p in (source, args.old_crop, manifest_path, journal_path, args.fit, Path(__file__),
                                Path(crop_render.__file__), ROOT/'.codex/skills/meshy-blender-spritesheet/scripts/png_frames.py')]
    catalogue['sources'] += added
    destination = output/'native-catalogue.json'
    destination.write_text(json.dumps(catalogue, indent=2)+'\n')
    receipt = {'schema': 1, 'source_catalogue': bound(source), 'catalogue': bound(destination),
               'fit': bound(args.fit), 'inputs': added, 'added_sources': added, 'passes': passes,
               'crop': rectangle, 'old_crop': crop['crop'], 'original_crop': bound(args.old_crop),
               'old_cell_offset': offset, 'new_part': new,
               'native_fit_acceptance': 'pending'}
    path = output/'base-replacement.json'
    path.write_text(json.dumps(receipt, indent=2)+'\n')
    print(json.dumps(validate(path)))


if __name__ == '__main__':
    main()
