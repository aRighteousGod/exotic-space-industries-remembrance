"""Stage a centered landing derivative using completed RGBA renders unchanged.

Only integer translations and transparent padding are allowed. The original
catalogue, atlas, crop, preparation and fixed-anchor evidence remain immutable.
The resulting catalogue stays unpromoted and needs fresh native appearance review.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / '.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, write_frame

sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound = lambda p: {'path': str(Path(p).resolve().relative_to(ROOT)), 'sha256': sha(p)}


def checked(item):
    path = (ROOT / item['path']).resolve()
    if not path.is_relative_to(ROOT) or sha(path) != item['sha256']:
        raise ValueError('Evidence changed: ' + str(path))
    return path


def registration(path):
    record = json.loads(path.read_text())
    if record['kind'] != 'purge-landing-motion-registration' or record['neXus_loaded'] is not False:
        raise ValueError('Expected clean geometry registration')
    checked(record['generator'])
    anchors = json.loads(checked(record['source_anchors']).read_text())
    checked(anchors['generator'])
    if {r['variant'] for r in record['variants']} != {r['variant'] for r in anchors['variants']}:
        raise ValueError('Registration does not cover every fixed-anchor variant')
    for row in record['variants']:
        fixed = row['fixed_anchor']
        if fixed != next(r for r in anchors['variants'] if r['variant'] == row['variant']):
            raise ValueError('Fixed anchor differs from immutable input')
        for key in ('preparation', 'blend', 'render_manifest', 'render_completion', 'crop_manifest', 'atlas', 'preset'):
            checked(fixed[key])
        prep = json.loads(checked(fixed['preparation']).read_text())
        held = row['held_pose']
        if held != fixed['pose'] or len(row['poses']) != 32:
            raise ValueError('Expected complete original frame inventory')
        declared = prep['presentation_preparation']['declared_transparent_poses']
        measurements = {m['pose']: m for m in row['measurements']}
        if set(measurements) != set(range(1, held + 1)) - set(declared):
            raise ValueError('Missing or extra developing-pose measurements')
        for number, pose in enumerate(row['poses'], 1):
            if pose['pose'] != number or pose['source_frame'] != prep['poses'][number - 1]['source_frame']:
                raise ValueError('Pose order or source age changed')
            delta = pose['translation_pixels']
            if len(delta) != 2 or any(type(v) is not int for v in delta):
                raise ValueError('Translations must be integer pixel pairs')
            if number in measurements:
                item = measurements[number]
                expected = [round(a - b) for a, b in zip(fixed['anchor_pixels'], item['anchor_pixels'])]
                if delta != expected or item['translation_pixels'] != delta:
                    raise ValueError('Translation differs from measured centroid')
                component = next(o for o in prep['poses'][number - 1]['objects'] if o['name'] == item['component'])
                first = prep['presentation_preparation']['held_components'][item['component'].removeprefix('landing_')]['first_vertex']
                if (first != item['first_vertex'] or not np.allclose(component['matrix_world'], item['evaluated_matrix'], atol=1e-6, rtol=0)
                        or item['ground_anchor_world'][2] != 0 or item['evaluated_pose'] != number):
                    raise ValueError('Measurement lost source geometry identity')
            elif delta != [0, 0]:
                raise ValueError('Transparent/fade poses must retain fixed registration')
        if row['poses'][held - 1]['translation_pixels'] != [0, 0]:
            raise ValueError('Held footprint must not move')
    return record


def translated(pixels, part, poses):
    width, height, columns = part['width'], part['height'], part['columns']
    if pixels.shape[:2] != (height * 4, width * columns) or columns != 8 or len(poses) != 32:
        raise ValueError('Expected complete 8 by 4 landing atlas')
    offsets = np.asarray([p['translation_pixels'] for p in poses], dtype=int)
    low, high = offsets.min(axis=0), offsets.max(axis=0)
    padding = -low
    size = np.asarray([width, height]) + high - low
    if max(size * [8, 4]) > 8192:
        raise ValueError('Derivative exceeds native atlas limit')
    result = np.zeros((size[1] * 4, size[0] * 8, pixels.shape[2]), dtype=np.uint8)
    placements = []
    for index, delta in enumerate(offsets):
        x, y = index % 8, index // 8
        px, py = padding + delta
        result[y * size[1] + py:y * size[1] + py + height,
               x * size[0] + px:x * size[0] + px + width] = pixels[y * height:(y + 1) * height, x * width:(x + 1) * width]
        placements.append([int(px), int(py)])
    shift = [a + b * part['scale'] / 32 for a, b in zip(part['shift'], (size - [width, height]) / 2 - padding)]
    return result, {'width': int(size[0]), 'height': int(size[1]), 'columns': 8,
                    'scale': part['scale'], 'shift': shift}, placements


def stage(catalogue_path, registration_path, output):
    source = json.loads(catalogue_path.read_text())
    if source.get('promotion') is not False:
        raise ValueError('Only derive a staged, unpromoted candidate')
    measurements = registration(registration_path)
    for item in source['files']:
        checked({'path': item['source'], 'sha256': item['sha256']})
    for item in source['sources'] + source['implementation']:
        checked(item)
    catalogue = copy.deepcopy(source)
    records = []
    rows = [catalogue['purge']['foam']['splash'], *catalogue['purge']['foam']['additional_splashes']]
    if len(rows) != len(measurements['variants']):
        raise ValueError('Catalogue variant count differs from registration')
    for part, row in zip(rows, measurements['variants']):
        fixed = row['fixed_anchor']
        file = next(f for f in catalogue['files'] if f['target'] == part['body'])
        if (ROOT / file['source']).resolve() != checked(fixed['atlas']) or part['shift'] != fixed['final_shift']:
            raise ValueError('Candidate does not use the measured existing pixels and shift')
        original = copy.deepcopy(part)
        pixels, depth, metadata = read_frame(ROOT / file['source'])
        shifted, geometry, placements = translated(pixels, original, row['poses'])
        target = output / row['variant'] / 'object.png'
        write_frame(target, shifted, depth, metadata)
        actual, actual_depth, actual_metadata = read_frame(target)
        if not np.array_equal(actual, shifted) or actual_depth != depth or actual_metadata != metadata:
            raise ValueError('Lossless PNG roundtrip failed')
        for index, (px, py) in enumerate(placements):
            x, y = index % 8, index // 8
            patch = actual[y * geometry['height'] + py:y * geometry['height'] + py + original['height'],
                           x * geometry['width'] + px:x * geometry['width'] + px + original['width']]
            if not np.array_equal(patch, pixels[y * original['height']:(y + 1) * original['height'],
                                               x * original['width']:(x + 1) * original['width']]):
                raise ValueError('Source RGBA bytes were changed or clipped')
        records.append({'variant': row['variant'], 'source': bound(ROOT / file['source']), 'output': bound(target),
                        'original': original, 'derived': geometry, 'placements': placements, 'depth': depth,
                        'preserved_rgba_frames': 32, 'color_metadata_preserved': True, 'roundtrip_exact': True})
        file['source'], file['sha256'] = str(target.relative_to(ROOT)), sha(target)
        part.update(geometry)
        print(json.dumps({'variant': row['variant'], 'geometry': geometry, 'preserved_rgba_frames': 32}), flush=True)
    receipt = {'schema': 1, 'kind': 'purge-centered-landing-derivative', 'source_catalogue': bound(catalogue_path),
               'registration': bound(registration_path), 'generator': bound(__file__),
               'operation': 'Rigid integer translation of each whole RGBA frame; transparent padding; no filtering or interpolation',
               'variants': records, 'gameplay_changed': False, 'rendered': False, 'appearance': 'unreviewed'}
    receipt_path = output / 'derivative.json'
    receipt_path.write_text(json.dumps(receipt, indent=2) + '\n')
    catalogue['sources'].extend([bound(catalogue_path), bound(registration_path), bound(receipt_path)])
    catalogue['implementation'].append(bound(__file__))
    catalogue['landing_motion_registration'] = bound(receipt_path)
    catalogue['native_appearance'] = 'unverified'
    catalogue['impact_footprint']['status'] = 'unverified'
    (output / 'native-catalogue.json').write_text(json.dumps(catalogue, indent=2) + '\n')


def validate(path):
    receipt = json.loads(path.read_text())
    checked(receipt['generator'])
    checked(receipt['source_catalogue'])
    measurements = registration(checked(receipt['registration']))
    for row, measured in zip(receipt['variants'], measurements['variants']):
        if row['variant'] != measured['variant']:
            raise ValueError('Derivative variant order changed')
        original, depth, metadata = read_frame(checked(row['source']))
        actual, actual_depth, actual_metadata = read_frame(checked(row['output']))
        expected, geometry, placements = translated(original, row['original'], measured['poses'])
        if (row['derived'] != geometry or row['placements'] != placements or actual_depth != depth
                or actual_metadata != metadata or not np.array_equal(actual, expected)):
            raise ValueError('Derivative differs from declared lossless translation')
    return {'verified_variants': len(receipt['variants']), 'verified_frames': 32 * len(receipt['variants']), 'rendered': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue', type=Path)
    parser.add_argument('--registration', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--validate', type=Path)
    args = parser.parse_args()
    if args.validate:
        print(json.dumps(validate(args.validate)))
        return
    if not all((args.catalogue, args.registration, args.output)):
        parser.error('Staging requires --catalogue, --registration and --output')
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'output') or output.exists():
        raise ValueError('Use a fresh task-owned derivative directory')
    output.mkdir(parents=True)
    stage(args.catalogue.resolve(), args.registration.resolve(), output)


if __name__ == '__main__':
    main()
