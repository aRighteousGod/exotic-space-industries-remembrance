"""Center verified NeXus flight poses for an unchanged-material preset comparison.

This first inspection preserves geometry and every source attribute. It does not
invent a loop, hide particle breakup, or qualify native link/packet composition.
The native stream owns travel; production preparation follows this source review.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

import bpy
from mathutils import Matrix, Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.input, args.output = args.input.resolve(), args.output.resolve()
repo = Path(__file__).resolve().parents[4]
if not args.output.is_relative_to(repo/'output') or args.output.exists() or args.output.with_suffix('.json').exists():
    raise ValueError('Use a fresh task-owned comparison output')
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
record = json.loads(args.input.with_suffix('.json').read_text())
if not record.get('independent') or record.get('presentation_preparation') or record['blend_sha256'] != digest(args.input):
    raise ValueError('Expected an immutable independent source')
sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_transfer import verify, witness

bpy.ops.wm.open_mainfile(filepath=str(args.input), use_scripts=False)
checked = verify(args.input.with_suffix('.json'))
if not checked['passed']:
    raise ValueError('Source verification failed: '+json.dumps(checked))
source = next(s for s in bpy.data.scenes if record['poses'][0]['objects'][0]['name'] in s.objects)
selected = {item['name'] for pose in record['poses'] for item in pose['objects']}
bounds = []
for name in sorted(selected):
    obj = source.objects[name]
    if obj.type not in {'MESH', 'POINTCLOUD'}:
        raise ValueError('Unsupported flight component: '+obj.type)
    # Body geometry establishes the fixed framing origin; fine spray cannot
    # shift the body from pose to pose. All objects still contribute to preflight.
    if obj.type == 'MESH' and obj.data.vertices:
        points = [obj.matrix_world@vertex.co for vertex in obj.data.vertices]
        bounds.append(([min(p[i] for p in points) for i in range(3)],
                       [max(p[i] for p in points) for i in range(3)]))
if not bounds:
    raise ValueError('No primary surface in the flight source')
low = Vector(min(b[0][i] for b in bounds) for i in range(3))
high = Vector(max(b[1][i] for b in bounds) for i in range(3))
center = (low+high)*.5
target = bpy.data.scenes.new('NeXus independent poses flight comparison')
target.frame_start, target.frame_end = 1, len(record['poses'])
target.render.fps, target.render.fps_base = record['fps'], record['fps_base']
target.render.threads_mode, target.render.threads = 'FIXED', 6
target.unit_settings.scale_length = record['unit_scale']
result = copy.deepcopy(record)
result['poses'] = []
for pose in record['poses']:
    row = {key: value for key, value in pose.items() if key != 'objects'}
    row['objects'] = []
    for item in pose['objects']:
        original = source.objects[item['name']]
        obj = bpy.data.objects.new('flight_'+original.name, original.data.copy())
        target.collection.objects.link(obj)
        obj.matrix_world = Matrix.Translation(-center)@original.matrix_world
        for frame in range(1, len(record['poses'])+1):
            obj.hide_render = obj.hide_viewport = frame != pose['pose']
            obj.keyframe_insert('hide_render', frame=frame)
            obj.keyframe_insert('hide_viewport', frame=frame)
        obj['nexus_transfer_pose'] = pose['pose']
        obj['nexus_source_frame'] = pose['source_frame']
        actual = witness(obj)
        if actual['geometry_hash'] != item['geometry_hash'] or actual['attributes'] != item['attributes']:
            raise ValueError('Flight comparison altered source geometry or attributes')
        row['objects'].append({'name': obj.name, 'source': item['source'], **actual})
    result['poses'].append(row)
target.frame_set(1)
args.output.parent.mkdir(parents=True, exist_ok=True)
bpy.data.libraries.write(str(args.output), {target}, path_remap='RELATIVE_ALL', fake_user=True, compress=True)
result['blend_sha256'] = digest(args.output)
result['presentation_preparation'] = {
    'generator_sha256': digest(Path(__file__)), 'input': str(args.input),
    'input_sha256': digest(args.input), 'source_verification': checked,
    'fixed_source_center': list(center), 'body_bounds': [list(low), list(high)],
    'geometry_policy': 'Fixed translation only; geometry, attributes and materials preserved',
    'source_to_sprite': 'Sparse steady-state comparison; no loop or native timing claim',
    'declared_transparent_poses': [p['pose'] for p in result['poses'] if p['declared_empty']],
    'appearance': 'unverified', 'native_composition': 'unverified',
}
args.output.with_suffix('.json').write_text(json.dumps(result, indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(args.output), use_scripts=False)
verified = verify(args.output.with_suffix('.json'))
verified.update(input_sha256=digest(args.output), manifest_sha256=digest(args.output.with_suffix('.json')))
args.output.with_name(args.output.stem+'-verification.json').write_text(json.dumps(verified, indent=2)+'\n')
if not verified['passed']:
    raise ValueError('Prepared flight verification failed: '+json.dumps(verified))
print(json.dumps({'output': str(args.output), 'poses': len(result['poses']), 'body_bounds': [list(low), list(high)]}))
