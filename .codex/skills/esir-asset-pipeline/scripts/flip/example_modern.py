"""Bounded FLIP 1.8.9 impact/lifetime fixtures with authored GN whitewater."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import time
import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--lifetime', action='store_true')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version == (5, 3, 0) and not args.output.exists()
args.output.mkdir(parents=True)
sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
from flip_fluids_addon.utils import installation_utils, cache_utils
from flip_fluids_addon.utils import version_compatibility_utils as vcu
import flip_fluids_addon
assert tuple(flip_fluids_addon.bl_info['version']) == (1, 8, 9)
installation_utils.complete_installation()
bpy.context.preferences.filepaths.save_version = 0
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)


def box(name, location, size, role):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.flip_fluid_operators.flip_fluid_add()
    obj.flip_fluid.object_type = role
    return obj


scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1, 40 if args.lifetime else 24, 30
scene.render.fps_base = 1.001
domain = box('Translated test domain', (1.5, -.75, 1.5), (4, 3, 3), 'TYPE_DOMAIN')
d = domain.flip_fluid.domain
d.cache.cache_directory = str((args.output/'cache').resolve())
d.simulation.resolution = d.simulation.preview_resolution = 48
d.advanced.threading_mode, d.advanced.num_threads_fixed = 'THREADING_MODE_FIXED', 6
box('Landing obstacle', (1.5, -.75, -.1), (5, 4, .2), 'TYPE_OBSTACLE')
inflow = box('Short impact source', (1.5, -.75, 1.4), (.6, .4, .3), 'TYPE_INFLOW').flip_fluid.inflow
inflow.inflow_velocity = (0, .8, -3)
for frame, enabled in ((1, False), (2, False), (3, True), (7, True), (8, False)):
    inflow.is_enabled = enabled
    inflow.keyframe_insert('is_enabled', frame=frame)
d.surface.enable_lifetime_attribute = args.lifetime
if args.lifetime:
    inflow.lifetime, inflow.lifetime_variance = .6, 0
d.whitewater.enable_whitewater_simulation = True
d.whitewater.enable_foam = d.whitewater.enable_spray = True
d.whitewater.enable_bubbles = d.whitewater.enable_dust = False
d.whitewater.min_max_whitewater_energy_speed.value_min = .1
d.whitewater.min_max_whitewater_energy_speed.value_max = 1
d.whitewater.enable_lifetime_attribute = True
d.render.whitewater_view_settings_mode = 'VIEW_SETTINGS_FOAM_BUBBLE_SPRAY'
d.render.viewport_display = d.render.whitewater_viewport_display = 'DISPLAY_FINAL'
d.mesh_cache.initialize_cache_objects()
d.mesh_cache.initialize_cache_objects_geometry_nodes()
styling = {}
for role, color, scale in (('surface', (.1, .3, .6), None), ('foam', (.9, .5, .15), .012), ('spray', (.4, .1, .8), .027)):
    obj = getattr(d.mesh_cache, role).get_cache_object()
    material = bpy.data.materials.new('Fixture '+role)
    material.use_nodes = True
    shader = material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = .55
    obj.data.materials.clear()
    obj.data.materials.append(material)
    sockets = {}
    for modifier in obj.modifiers:
        if modifier.type != 'NODES':
            continue
        for socket in modifier.node_group.interface.items_tree:
            if socket.item_type != 'SOCKET' or socket.in_out != 'INPUT':
                continue
            if socket.socket_type == 'NodeSocketMaterial':
                vcu.set_geometry_nodes_modifier_value(modifier, socket.identifier, material)
            if scale is not None and socket.name == 'Particle Scale':
                vcu.set_geometry_nodes_modifier_value(modifier, socket.identifier, scale)
            if socket.name == 'Particle Scale Multiplier':
                vcu.set_geometry_nodes_modifier_value(modifier, socket.identifier, 1.0)
            if socket.name == 'Particle Display Mode':
                vcu.set_geometry_nodes_modifier_value(modifier, socket.identifier, 'Instancing')
            if socket.name in ('Duplicate and Randomize Particles', 'Lifetime Based Particle Scaling'):
                vcu.set_geometry_nodes_modifier_value(modifier, socket.identifier, False)
            value = vcu.get_geometry_nodes_modifier_value(modifier, socket.identifier, ignore_errors=True)
            if isinstance(value, (bool, str, float, int)):
                sockets[socket.name] = value
    if scale is not None:
        assert abs(sockets['Particle Scale']-scale) < 1e-6
    styling[role] = sockets
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((args.output/'example.blend').resolve()))
started = time.monotonic()
operator_result = bpy.ops.flip_fluid_operators.bake_fluid_simulation_cmd()
folder = args.output/'cache/bakefiles'
inventory = []
counts = []
for frame in range(1, scene.frame_end+1):
    paths = {'surface': folder/f'{frame:06}.bobj', 'foam': folder/f'foam{frame:06}.wwp', 'spray': folder/f'spray{frame:06}.wwp'}
    row = {'frame': frame}
    for role, path in paths.items():
        assert path.is_file(), ('Incomplete bake', role, frame)
        vertices = cache_utils.import_bobj(str(path))[0] if role == 'surface' else cache_utils.import_wwp(str(path), 100)
        row[role] = len(vertices)//3
    counts.append(row)
for path in sorted(folder.iterdir()):
    if path.is_file():
        inventory.append({'name': path.name, 'bytes': path.stat().st_size, 'sha256': hashlib.sha256(path.read_bytes()).hexdigest()})
assert counts[0]['surface'] == 0
assert all(any(row[role] > 0 for row in counts) for role in ('surface', 'foam', 'spray'))
if args.lifetime:
    assert counts[-1]['surface'] == 0, 'Lifetime fixture must lose its liquid through the solver'
report = {'complete': True, 'backend': 'flip-1.8.9-blender-5.3.0', 'blender': bpy.app.version_string,
          'frames': scene.frame_end, 'seconds': time.monotonic()-started, 'operator_result': list(operator_result),
          'lifetime_seconds': .6 if args.lifetime else None, 'counts': counts, 'inventory': inventory,
          'domain_matrix': [list(row) for row in domain.matrix_world], 'geometry_nodes': styling,
          'fps': scene.render.fps, 'fps_base': scene.render.fps_base}
(args.output/'example.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps({k: report[k] for k in ('complete', 'frames', 'seconds', 'lifetime_seconds')}), flush=True)
