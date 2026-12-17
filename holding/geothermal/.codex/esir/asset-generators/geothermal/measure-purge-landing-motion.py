"""Measure rigid per-pose landing registration from retained clean geometry.

The developing primary surface stays centered until the declared held pose.
The held anchor then remains fixed through the fade, independent of alpha holes.
This reads existing geometry and camera data; it never saves or renders a scene.
"""
import argparse
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[4]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound = lambda p: {'path': str(Path(p).resolve().relative_to(ROOT)), 'sha256': sha(p)}


def measure(prepared, pose_number):
    pose = prepared['poses'][pose_number - 1]
    items = [o for o in pose['objects'] if o['type'] == 'MESH' and o['source'].startswith('nxMesher_mesh')]
    if len(items) != 1:
        raise ValueError('Expected one declared primary surface')
    original = bpy.data.objects[items[0]['name']]
    scene = next(s for s in bpy.data.scenes if original.name in s.objects)
    bpy.context.window.scene = scene
    scene.frame_set(pose_number)
    bpy.context.view_layer.update()
    obj = original.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh = obj.data
    first = prepared['presentation_preparation']['held_components'][obj.name.removeprefix('landing_')]['first_vertex']
    if first is None:
        raise ValueError('Visible spreading pose has no declared grounded component')
    parent = list(range(len(mesh.vertices)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for edge in mesh.edges:
        a, b = (find(i) for i in edge.vertices)
        parent[b] = a
    group = find(first)
    selected = np.asarray([find(i) == group for i in range(len(parent))])
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get('co', points)
    points = points.reshape(-1, 3)
    matrix = np.asarray(obj.matrix_world)
    if not np.allclose(matrix, items[0]['matrix_world'], atol=1e-6, rtol=0):
        raise ValueError('Evaluated geometry matrix differs from preparation')
    points = points @ matrix[:3, :3].T + matrix[:3, 3]
    limit = prepared['presentation_preparation']['ground_contact_height']
    if not selected.any() or points[selected, 2].min() > limit:
        raise ValueError('Selected primary component is not grounded')
    mesh.calc_loop_triangles()
    triangles = np.asarray([t.vertices[:] for t in mesh.loop_triangles], dtype=np.int64)
    triangles = triangles[selected[triangles].all(axis=1)]
    vertices = points[triangles]
    a, b = vertices[:, 1, :2] - vertices[:, 0, :2], vertices[:, 2, :2] - vertices[:, 0, :2]
    area = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) * .25
    if area.sum() <= 0:
        raise ValueError('Primary surface has no projected area')
    centroid = np.average(vertices.mean(axis=1), axis=0, weights=area)
    centroid[2] = 0
    return {'pose': pose_number, 'source_frame': pose['source_frame'], 'component': obj.name,
            'first_vertex': first, 'vertices': int(selected.sum()), 'triangles': len(triangles),
            'projected_shell_area': float(area.sum()), 'ground_anchor_world': centroid.tolist(),
            'ground_contact_limit': limit, 'evaluated_matrix': matrix.tolist(),
            'evaluated_scene': scene.name, 'evaluated_pose': scene.frame_current}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--anchors', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    out = args.output.resolve()
    if not out.is_relative_to(ROOT / 'output') or out.exists():
        raise ValueError('Use a fresh task-owned output receipt')
    record = json.loads(args.anchors.read_text())
    if record['kind'] != 'purge-landing-anchor' or record['neXus_loaded'] is not False:
        raise ValueError('Expected existing clean grounded-anchor evidence')
    for item in [record['generator'], *[r[k] for r in record['variants'] for k in
                ('preparation', 'blend', 'render_manifest', 'render_completion', 'crop_manifest', 'atlas', 'preset')]]:
        if sha(ROOT / item['path']) != item['sha256']:
            raise ValueError('Existing anchor evidence changed: ' + item['path'])
    variants = []
    for row in record['variants']:
        prepared = json.loads((ROOT / row['preparation']['path']).read_text())
        render = json.loads((ROOT / row['render_manifest']['path']).read_text())
        if render['normalization']['enabled'] or render['directions'] != 1 or render['initial_angle'] != 0:
            raise ValueError('Expected unchanged unrotated landing geometry')
        held = row['pose']
        if prepared['poses'][held - 1]['source_frame'] != prepared['presentation_preparation']['collapse_source_frame']:
            raise ValueError('Fixed anchor must be the declared held pose')
        transparent = prepared['presentation_preparation']['declared_transparent_poses']
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / row['blend']['path']), use_scripts=False)
        measurements = [measure(prepared, pose) for pose in range(1, held + 1) if pose not in transparent]
        if not np.allclose(measurements[-1]['ground_anchor_world'], row['geometry']['ground_anchor_world'], atol=1e-7, rtol=0):
            raise ValueError('Held centroid no longer reproduces original measurement')
        bpy.ops.wm.open_mainfile(filepath=str(ROOT / row['preset']['path']), use_scripts=False)
        scene = bpy.context.scene
        rotator = bpy.data.objects.get('Rotation by Frames & Directions')
        if rotator and rotator.animation_data:
            rotator.animation_data_clear()
        scene.frame_set(1)
        scene.camera.data.type = 'ORTHO'
        scene.camera.data.ortho_scale = render['ortho_scale']
        width, height = row['canvas_dimensions']
        scene.render.resolution_x, scene.render.resolution_y = width, height
        scene.render.resolution_percentage = 100
        for item in measurements:
            p = world_to_camera_view(scene, scene.camera, Vector(item['ground_anchor_world']))
            item['anchor_pixels'] = [p.x * width, (1 - p.y) * height]
            item['translation_pixels'] = [round(a - b) for a, b in zip(row['anchor_pixels'], item['anchor_pixels'])]
            item['registration_error_pixels'] = [b + d - a for a, b, d in zip(
                row['anchor_pixels'], item['anchor_pixels'], item['translation_pixels'])]
        if max(abs(a - b) for a, b in zip(measurements[-1]['anchor_pixels'], row['anchor_pixels'])) > .001:
            raise ValueError('Held projection no longer matches existing camera evidence')
        lookup = {item['pose']: item for item in measurements}
        poses = []
        for number, pose in enumerate(prepared['poses'], 1):
            translation = lookup[number]['translation_pixels'] if number in lookup else [0, 0]
            if number < held and number not in lookup and number not in transparent:
                raise ValueError('Unmeasured visible spreading pose')
            poses.append({'pose': number, 'source_frame': pose['source_frame'], 'translation_pixels': translation,
                          'basis': 'measured grounded centroid' if number in lookup else
                          ('declared transparent pose' if number in transparent else 'frozen held-pose registration')})
        variants.append({'variant': row['variant'], 'held_pose': held, 'fixed_anchor': row,
                         'measurements': measurements, 'poses': poses})
        print(json.dumps({'variant': row['variant'], 'translations': [p['translation_pixels'] for p in poses]}), flush=True)
    if any(k.startswith('bl_ext.') and 'nexus' in k.lower() for k in sys.modules):
        raise ValueError('Measurement requires clean Blender without NeXus')
    result = {'schema': 1, 'kind': 'purge-landing-motion-registration', 'generator': bound(__file__),
              'source_anchors': bound(args.anchors), 'neXus_loaded': False,
              'method': 'Grounded primary XY area centroid at Z=0; rigid integer pixel translation through held pose; fixed afterward',
              'variants': variants, 'rendered': False, 'appearance': 'unreviewed derivative'}
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=2) + '\n')


if __name__ == '__main__':
    main()
