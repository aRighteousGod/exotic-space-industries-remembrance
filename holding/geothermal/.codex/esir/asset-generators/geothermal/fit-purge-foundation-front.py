"""Calibrate the two south-port diagonal chassis views to the stock cover seat.

This derivative is ONLY for atlas facings4/8 (SE/NW); keep the other six original
base views. Native grid Y and the preset's projected ground Y differ. The existing
grey perimeter is adjusted locally; no connector mesh, port or upper assembly moves.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def smooth(value):
    value = np.clip(value, 0, 1)
    return value * value * (3 - 2 * value)


def section(points, triangles, z):
    vertices = points[triangles]
    hit = (vertices[:, :, 2].min(axis=1) <= z) & (vertices[:, :, 2].max(axis=1) > z)
    segments = []
    for tri in vertices[hit]:
        ends = []
        for a, b in ((0, 1), (1, 2), (2, 0)):
            if (tri[a, 2] <= z < tri[b, 2]) or (tri[b, 2] <= z < tri[a, 2]):
                ends.append(tri[a] + (z-tri[a, 2])/(tri[b, 2]-tri[a, 2])*(tri[b]-tri[a]))
        assert len(ends) == 2
        segments.append(ends)
    return np.asarray(segments)


def projected(sections, facing):
    angle = -(facing-1)*math.pi/4
    rotation = np.array([[math.cos(angle), -math.sin(angle), 0],
                         [math.sin(angle), math.cos(angle), 0], [0, 0, 1]])
    world = sections @ rotation.T
    pixels = np.stack((320+64*world[:, :, 0], 352-64/math.sqrt(2)*(world[:, :, 1]+world[:, :, 2])), axis=-1)
    axis = []
    for a, b in pixels:
        if min(a[0], b[0]) <= 320 <= max(a[0], b[0]) and abs(a[0]-b[0]) > 1e-8:
            axis.append(a[1]+(320-a[0])/(b[0]-a[0])*(b[1]-a[1]))
    front = max(axis)
    near = pixels[np.abs(pixels[:, :, 1]-front) < 2]
    span = [float(near[:, 0].min()), float(near[:, 0].max())]
    return {'front_axis_y': float(front), 'near_front_span_x': span, 'span_center_x': sum(span)/2}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', type=Path, required=True)
    parser.add_argument('--projection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--save-blend', action='store_true')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    output = args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    reference = json.loads(args.projection.read_text())
    assert sha(args.prepared) == reference['inputs'][0]['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(args.prepared.resolve()), use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    obj = bpy.data.objects['geo_fixed_authored_chassis']
    assert np.array_equal(np.asarray(obj.matrix_world), np.eye(4))
    mesh = obj.data
    before = np.empty(len(mesh.vertices)*3, dtype=np.float64)
    mesh.vertices.foreach_get('co', before)
    before = before.reshape(-1, 3)
    mesh.calc_loop_triangles()
    triangles = np.asarray([t.vertices[:] for t in mesh.loop_triangles])
    # Full correction only on the low opposing (+,+)/(-,-) chamfers. Smooth
    # transitions along the existing walls and up to z=.5 preserve upper detail.
    weight = smooth((np.abs(before[:, :2]).min(axis=1)-.85)/.30)
    weight *= 1-smooth((before[:, 2]-.30)/.20)
    weight *= (before[:, 0]*before[:, 1] > 0)
    after = before.copy()
    after[:, 0] += np.sign(before[:, 0]) * .235 * weight
    after[:, 1] += np.sign(before[:, 1]) * .035 * weight
    assert np.array_equal(before[before[:, 2] >= .5], after[before[:, 2] >= .5])
    assert np.array_equal(before[:, 2], after[:, 2])
    rows = []
    for z in (.025, .075, .15, .25, .35, .40):
        old, new = section(before, triangles, z), section(after, triangles, z)
        for facing in range(1, 9):
            original = projected(old, facing)
            known = next(s for s in reference['facings'][facing-1]['sections'] if s['height'] == z)
            assert abs(original['front_axis_y']-known['front_axis']['y']) < .002
            rows.append({'facing': facing, 'height': z, 'before': original,
                         'candidate': projected(new, facing), 'use_derivative': facing in (4, 8)})
    for row in rows:
        if row['height'] == .025 and row['use_derivative']:
            assert abs(row['candidate']['front_axis_y']-449.68) < 1.1, row
            assert abs(row['candidate']['span_center_x']-320) < 2, row
    changed = np.flatnonzero(weight > 0)
    output.mkdir(parents=True)
    result = {'schema': 1, 'generator_sha256': sha(__file__), 'source_sha256': sha(args.prepared),
              'projection_sha256': sha(args.projection), 'atlas_facings': [4, 8],
              'retained_original_facings': [1, 2, 3, 5, 6, 7], 'vertex_count': len(before),
              'changed_vertices': len(changed), 'max_displacement': float(np.linalg.norm(after-before, axis=1).max()),
              'full_corner_delta': [.235, .035, 0], 'height_full': .3, 'height_unchanged': .5,
              'new_geometry': False, 'upper_geometry_unchanged': True, 'ports_unchanged': True,
              'uvs_and_materials_unchanged': True, 'projection': rows,
              'boundary': 'Measured staged view correction only; rendered/native fit pending'}
    if args.save_blend:
        mesh.vertices.foreach_set('co', after.ravel())
        mesh.update()
        target = output/'prepared.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(target))
        result['prepared_sha256'] = sha(target)
    assert sha(args.prepared) == result['source_sha256']
    (output/'fit.json').write_text(json.dumps(result, indent=2)+'\n')
    print(json.dumps({'output': str(output), 'changed_vertices': len(changed),
                      'front_contacts': [r for r in rows if r['height'] == .025 and r['use_derivative']]}))


if __name__ == '__main__':
    main()
