"""Project signed low-foundation cross-sections into retained idle-capture pixels.

Read-only geometry/camera inspection. No saving, rendering or mesh modification.
The native origin is specific to the retained 640x640, zoom-2 idle fixture.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

ROOT = Path(__file__).resolve().parents[4]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
bound = lambda p: {'path': str(Path(p).resolve().relative_to(ROOT)), 'sha256': sha(p)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--prepared', type=Path, required=True)
    parser.add_argument('--render', type=Path, required=True)
    parser.add_argument('--crop', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    if not output.is_relative_to(ROOT / 'output') or output.exists():
        raise ValueError('Use a fresh task-owned measurement')
    prepared = json.loads(args.prepared.with_suffix('.json').read_text())
    render = json.loads(args.render.read_text())
    crop = json.loads(args.crop.read_text())
    if sha(args.prepared) != prepared['prepared_sha256'] or sha(args.render) != crop['source_manifest_sha256']:
        raise ValueError('Expected exact retained preparation and rendered crop')
    if render['normalization']['enabled'] or render['directions'] != 8:
        raise ValueError('Expected unnormalized eight-facing base')
    inputs = [args.prepared, args.prepared.with_suffix('.json'), args.render, args.crop, Path(render['preset_blend'])]
    bindings = [bound(p) for p in inputs]
    bpy.ops.wm.open_mainfile(filepath=str(args.prepared.resolve()), use_scripts=False)
    obj = bpy.data.objects['geo_fixed_authored_chassis']
    mesh = obj.data
    points = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get('co', points)
    points = points.reshape(-1, 3)
    matrix = np.asarray(obj.matrix_world)
    points = points @ matrix[:3, :3].T + matrix[:3, 3]
    mesh.calc_loop_triangles()
    triangles = np.asarray([t.vertices[:] for t in mesh.loop_triangles], dtype=np.int64)
    vertices = points[triangles]
    sections = []
    for height in (.025, .075, .15, .25, .35, .40):
        indices = np.where((vertices[:, :, 2].min(axis=1) <= height) & (vertices[:, :, 2].max(axis=1) > height))[0]
        segments = []
        for index in indices:
            tri = vertices[index]
            intersections = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                if (tri[a, 2] <= height < tri[b, 2]) or (tri[b, 2] <= height < tri[a, 2]):
                    t = (height - tri[a, 2]) / (tri[b, 2] - tri[a, 2])
                    intersections.append((tri[a] + t * (tri[b] - tri[a])).tolist())
            if len(intersections) != 2:
                raise ValueError('Expected two intersections at a nondegenerate cross-section')
            segments.append({'triangle': int(index), 'vertex_indices': triangles[index].tolist(), 'world': intersections})
        sections.append({'height': height, 'segments': segments})
    bpy.ops.wm.open_mainfile(filepath=render['preset_blend'], use_scripts=False)
    scene = bpy.context.scene
    rotator = bpy.data.objects.get('Rotation by Frames & Directions')
    if rotator and rotator.animation_data:
        rotator.animation_data_clear()
    scene.frame_set(1)
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = render['ortho_scale']
    width, height = crop['source_dimensions']
    scene.render.resolution_x, scene.render.resolution_y = width, height
    scene.render.resolution_percentage = 100
    origin = (320, 352)
    scale = crop['scale'] * 2
    summaries = []
    for facing in range(8):
        angle = -facing * math.pi / 4
        rotation = np.asarray([[math.cos(angle), -math.sin(angle), 0], [math.sin(angle), math.cos(angle), 0], [0, 0, 1]])
        facing_rows = []
        for section in sections:
            projected = []
            axis = []
            for segment in section['segments']:
                native = []
                for xyz in segment['world']:
                    p = world_to_camera_view(scene, scene.camera, Vector(rotation @ xyz))
                    native.append([origin[0] + (p.x * width - width / 2) * scale,
                                   origin[1] + ((1 - p.y) * height - height / 2) * scale])
                projected.append(native)
                a, b = native
                if min(a[0], b[0]) <= origin[0] <= max(a[0], b[0]) and abs(b[0] - a[0]) > 1e-8:
                    t = (origin[0] - a[0]) / (b[0] - a[0])
                    axis.append({'y': a[1] + t * (b[1] - a[1]), 'triangle': segment['triangle'],
                                 'vertex_indices': segment['vertex_indices'], 'world_segment': segment['world']})
            front = max(axis, key=lambda r: r['y']) if axis else None
            near = [p for segment in projected for p in segment if front and abs(p[1] - front['y']) < 2]
            facing_rows.append({'height': section['height'], 'front_axis': front,
                                'near_front_span_x': [min(p[0] for p in near), max(p[0] for p in near)] if near else None})
        summaries.append({'facing': facing + 1, 'angle_degrees': -facing * 45, 'sections': facing_rows})
    if any(sha(ROOT / item['path']) != item['sha256'] for item in bindings):
        raise ValueError('An immutable source changed during inspection')
    result = {'schema': 1, 'generator': bound(__file__), 'inputs': bindings, 'native_origin': origin,
              'native_zoom': 2, 'fixture_dimensions': [640, 640], 'source_sections': sections, 'facings': summaries,
              'boundary': 'Signed surface cross-sections only; no mesh changes or native fit acceptance'}
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output': str(output), 'front_axis_y': [[round(s['front_axis']['y'], 3) if s['front_axis'] else None
          for s in row['sections']] for row in summaries]}))


if __name__ == '__main__':
    main()
