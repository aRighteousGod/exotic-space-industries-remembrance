"""Convert licensed legacy materials into a private local Blender asset library.

Run only for assets the user is licensed to use. Source files are read-only;
the output library and contact sheet must remain outside distributable addons.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--review-output', type=Path, help='Private contact-sheet folder outside the asset library')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert not args.output.exists(), 'Use a new private library revision'
args.output.mkdir(parents=True)
review = args.review_output or args.output.with_name(args.output.name + '-review')
assert not review.exists(), 'Use a new private review revision'
review.mkdir(parents=True)
sources = sorted(args.source.glob('**/*.blend'))
assert len(sources) == 19, 'Unexpected legacy material inventory; review before migration'
bpy.context.preferences.filepaths.save_version = 0
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)
scene = bpy.context.scene
scene.render.engine = 'CYCLES'
scene.cycles.samples = 24
scene.cycles.device = 'CPU'
sys.path.insert(0, str(Path(__file__).resolve().parents[3]/'meshy-blender-spritesheet/scripts'))
from render_resources import configure_cpu_budget, configure_render_resources
resource_args = argparse.Namespace(cpu_reserve_percent=10, cpu_threads=6, cycles_compute_device='auto')
resources = (configure_render_resources(resource_args, scene) if bpy.app.version >= (5, 3, 0)
             else {'cpu': configure_cpu_budget(resource_args, scene), 'legacy_reference_device': 'CPU'})
scene.render.resolution_x, scene.render.resolution_y = 1400, 1040
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = 'PNG'
scene.view_settings.view_transform = 'Standard'
scene.view_settings.look = 'None'
scene.world.use_nodes = True
background = next(n for n in scene.world.node_tree.nodes if n.type == 'BACKGROUND')
background.inputs[0].default_value = (.18, .18, .18, 1)
background.inputs[1].default_value = .6
label_material = bpy.data.materials.new('Preview labels')
label_material.use_nodes = True
label_shader = label_material.node_tree.nodes.get('Principled BSDF')
label_shader.inputs['Base Color'].default_value = (.005, .005, .005, 1)
records = []
for index, source in enumerate(sources):
    before = set(bpy.data.materials)
    with bpy.data.libraries.load(str(source.resolve()), link=False) as (available, requested):
        requested.materials = available.materials
    materials = [m for m in bpy.data.materials if m not in before]
    assert materials, source
    for material in materials:
        material.use_fake_user = True
        if hasattr(material, 'asset_mark'):
            material.asset_mark()
    for image in bpy.data.images:
        if image.source == 'FILE' and not image.packed_file:
            assert Path(bpy.path.abspath(image.filepath)).is_file(), ('Missing image', image.filepath)
            image.pack()
    destination = args.output/source.name
    bpy.data.libraries.write(str(destination.resolve()), set(materials), fake_user=True, path_remap='RELATIVE')
    x, y = (index % 5 - 2)*2.65, (1.5-index//5)*2.65
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=.86, location=(x, y, .95))
    sphere = bpy.context.object
    sphere.name = source.stem
    sphere.data.materials.append(materials[0])
    for polygon in sphere.data.polygons:
        polygon.use_smooth = True
    bpy.ops.object.text_add(location=(x, y-1.16, .035))
    label = bpy.context.object
    label.data.body = source.stem
    label.data.size = .145
    label.data.align_x = 'CENTER'
    label.data.materials.append(label_material)
    records.append({'source': str(source.resolve()), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
                    'output': destination.name, 'output_sha256': hashlib.sha256(destination.read_bytes()).hexdigest(),
                    'materials': [m.name for m in materials], 'status': 'converted; appearance requires contact-sheet review'})
bpy.ops.mesh.primitive_plane_add(size=200)
ground = bpy.context.object
mat = bpy.data.materials.new('Preview checker background')
mat.use_nodes = True
shader = next(n for n in mat.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
checker = mat.node_tree.nodes.new('ShaderNodeTexChecker')
checker.inputs['Color1'].default_value = (.24, .24, .24, 1)
checker.inputs['Color2'].default_value = (.45, .45, .45, 1)
checker.inputs['Scale'].default_value = 220
mat.node_tree.links.new(checker.outputs['Color'], shader.inputs['Base Color'])
ground.data.materials.append(mat)
for position, energy, size in [((-6, 4, 9), 1800, 6), ((5, -2, 7), 1000, 5)]:
    bpy.ops.object.light_add(type='AREA', location=position)
    light = bpy.context.object
    light.data.energy, light.data.shape, light.data.size = energy, 'DISK', size
    light.rotation_euler = (-light.location).to_track_quat('-Z', 'Y').to_euler()
bpy.ops.object.camera_add(location=(0, 0, 20))
camera = bpy.context.object
camera.data.type, camera.data.ortho_scale = 'ORTHO', 14
camera.rotation_euler = (0, 0, 0)
scene.camera = camera
scene.render.filepath = str((review/'contact-sheet.png').resolve())
bpy.ops.wm.save_as_mainfile(filepath=str((review/'contact-sheet.blend').resolve()))
bpy.ops.render.render(write_still=True)
report = {'blender': bpy.app.version_string, 'private_licensed_library': True, 'materials': records,
          'contact_sheet': str((review/'contact-sheet.png').resolve()), 'appearance_approved': False,
          'render_resources': resources}
(args.output/'migration.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')
print(json.dumps({'converted_files': len(records), 'contact_sheet': scene.render.filepath}), flush=True)
