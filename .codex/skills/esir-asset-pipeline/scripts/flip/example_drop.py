"""Small independent FLIP transfer fixture: translated domain, distinct materials/scales."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not args.output.exists()
args.output.mkdir(parents=True)
sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
from flip_fluids_addon.utils import installation_utils
installation_utils.complete_installation()
bpy.context.preferences.filepaths.save_version = 0
bpy.context.preferences.filepaths.use_save_preview_images = False
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)


def box(name, position, size, role):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    obj = bpy.context.object
    obj.name, obj.scale = name, size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.flip_fluid_operators.flip_fluid_add()
    obj.flip_fluid.object_type = role
    return obj


scene = bpy.context.scene
scene.frame_start, scene.frame_end, scene.render.fps = 1, 24, 30
scene.render.fps_base = 1.001
domain = box('Independent translated domain', (1.5, -.75, 1.5), (4, 3, 3), 'TYPE_DOMAIN')
d = domain.flip_fluid.domain
d.cache.cache_directory = str((args.output/'cache').resolve())
d.simulation.resolution = d.simulation.preview_resolution = 48
d.advanced.threading_mode = 'THREADING_MODE_FIXED'
d.advanced.num_threads_fixed = 6
box('Landing obstacle', (1.5, -.75, -.1), (5, 4, .2), 'TYPE_OBSTACLE')
drop = box('Independent short inflow', (1.5, -.75, 1.4), (.6, .4, .3), 'TYPE_INFLOW')
drop.flip_fluid.inflow.inflow_velocity = (0, .8, -3)
for frame, enabled in ((1, False), (2, False), (3, True), (7, True), (8, False)):
    drop.flip_fluid.inflow.is_enabled = enabled
    drop.flip_fluid.inflow.keyframe_insert('is_enabled', frame=frame)
d.whitewater.enable_whitewater_simulation = True
d.whitewater.enable_foam = d.whitewater.enable_spray = True
d.whitewater.enable_bubbles = d.whitewater.enable_dust = False
d.whitewater.min_max_whitewater_energy_speed.value_min = .1
d.whitewater.min_max_whitewater_energy_speed.value_max = 1
d.render.whitewater_view_settings_mode = 'VIEW_SETTINGS_FOAM_BUBBLE_SPRAY'
d.render.whitewater_particle_object_settings_mode = 'WHITEWATER_OBJECT_SETTINGS_FOAM_BUBBLE_SPRAY'
d.render.foam_particle_scale, d.render.spray_particle_scale = .012, .027
for name, color, field in (
    ('Example blue liquid', (.1, .3, .6), 'surface_material'),
    ('Example warm foam', (.9, .5, .15), 'whitewater_foam_material'),
    ('Example violet spray', (.4, .1, .8), 'whitewater_spray_material')):
    material = bpy.data.materials.new(name)
    material.use_nodes = True
    material.use_fake_user = True
    node = material.node_tree.nodes.get('Principled BSDF')
    node.inputs['Base Color'].default_value = (*color, 1)
    node.inputs['Roughness'].default_value = .7
    setattr(d.materials, field, name)
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((args.output/'example.blend').resolve()))
started = time.monotonic()
result = bpy.ops.flip_fluid_operators.bake_fluid_simulation_cmd()
count = len(list((args.output/'cache/bakefiles').glob('??????.bobj')))
report = {'complete': count == 24, 'frames': count, 'seconds': time.monotonic()-started,
          'operator_result': list(result), 'domain_matrix': [list(row) for row in domain.matrix_world],
          'foam_scale': d.render.foam_particle_scale, 'spray_scale': d.render.spray_particle_scale,
          'fps': scene.render.fps, 'fps_base': scene.render.fps_base}
(args.output/'example.json').write_text(json.dumps(report, indent=2)+'\n')
assert report['complete']
print(json.dumps(report), flush=True)
