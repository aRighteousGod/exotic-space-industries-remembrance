"""Small animated Alembic/USD export and clean reopen check for Blender 5.3."""
import argparse
import json
from pathlib import Path
import sys
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version == (5, 3, 0) and not args.output.exists()
args.output.mkdir(parents=True)


def clear():
    for obj in list(bpy.data.objects):
        bpy.data.objects.remove(obj, do_unlink=True)


def bounds():
    scene = bpy.context.scene
    records = []
    for frame in (1, 2, 3):
        scene.frame_set(frame)
        bpy.context.view_layer.update()
        graph = bpy.context.evaluated_depsgraph_get()
        points = [obj.matrix_world @ v.co for original in scene.objects if original.type == 'MESH'
                  for obj in [original.evaluated_get(graph)] for v in obj.data.vertices]
        assert points
        records.append([[min(v[i] for v in points) for i in range(3)], [max(v[i] for v in points) for i in range(3)]])
    return records


clear()
scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1, 3, 30
bpy.ops.mesh.primitive_cube_add(size=1, location=(.5, -.25, 1))
cube = bpy.context.object
cube.name = 'Interchange fixture'
cube.scale = (.7, 1.2, .9)
cube.keyframe_insert('location', frame=1)
cube.location.x = 1.5
cube.keyframe_insert('location', frame=3)
material = bpy.data.materials.new('Interchange blue')
material.diffuse_color = (.1, .3, .6, 1)
material.use_nodes = True
material.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value = material.diffuse_color
cube.data.materials.append(material)
expected = bounds()
abc, usd = args.output/'fixture.abc', args.output/'fixture.usdc'
bpy.ops.wm.alembic_export(filepath=str(abc.resolve()), start=1, end=3, selected=True, as_background_job=False)
bpy.ops.wm.usd_export(filepath=str(usd.resolve()), export_animation=True, selected_objects_only=True, export_materials=True)
result = {}
for kind, path in (('alembic', abc), ('usd', usd)):
    clear()
    if kind == 'alembic':
        bpy.ops.wm.alembic_import(filepath=str(path.resolve()), as_background_job=False)
    else:
        bpy.ops.wm.usd_import(filepath=str(path.resolve()))
    actual = bounds()
    error = max(abs(a-b) for aa, bb in zip(actual, expected) for x, y in zip(aa, bb) for a, b in zip(x, y))
    assert error < .0001, (kind, error)
    meshes = [o for o in scene.objects if o.type == 'MESH']
    assert len(meshes) == 1 and len(meshes[0].data.uv_layers) == 1
    if kind == 'usd':
        assert len(meshes[0].data.materials) == 1
    result[kind] = {'passed': True, 'bytes': path.stat().st_size, 'frames': 3,
                    'world_bounds_max_error': error, 'uv_layers': 1,
                    'materials': len(meshes[0].data.materials)}
(args.output/'verification.json').write_text(json.dumps({'blender': bpy.app.version_string, 'formats': result}, indent=2)+'\n')
print(json.dumps(result), flush=True)
