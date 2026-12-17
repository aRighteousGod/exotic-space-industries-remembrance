"""Trace a measured landing point through the actual preset import/setup path."""
import argparse,hashlib,json,runpy,sys,time
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--anchor',type=Path,required=True)
parser.add_argument('--render',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--component-renders',action='store_true',help='Three diagnostic stills: primary, secondary and combined; no production frames')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path(__file__).resolve().parents[4]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
out=args.output.resolve()
if not out.is_relative_to(root/'output') or out.exists(): raise ValueError('Use a fresh task-owned probe directory')
record=json.loads(args.anchor.read_text());row=record['variants'][0]
for key in ('preparation','blend','render_manifest','render_completion','crop_manifest','atlas','preset'):
    item=row[key]
    if sha(root/item['path'])!=item['sha256']: raise ValueError('Measurement inputs changed: '+key)
prepared=json.loads((root/row['preparation']['path']).read_text())
name=row['geometry']['component'];pose=row['pose']
original=next(o for o in prepared['poses'][pose-1]['objects'] if o['name']==name)
from mathutils import Matrix
world=Vector(row['geometry']['ground_anchor_world'])
local=Matrix(original['matrix_world']).inverted()@world
command_path=args.render/'command.json';command=json.loads(command_path.read_text())
renderer=Path(command[command.index('--python')+1]);options=command[command.index('--')+1:]
options[options.index('--output-dir')+1]=str(out/'Render')
options+=['--preflight-only']
sys.path.insert(0,str(renderer.parent))
sys.argv=[str(renderer),'--',*options]
preset_api=runpy.run_path(str(renderer),run_name='__main__')
scene=bpy.context.scene;scene.frame_set(pose);bpy.context.view_layer.update()
obj=scene.objects[name];evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
transformed=evaluated.matrix_world@local
width,height=row['canvas_dimensions']
projection=world_to_camera_view(scene,scene.camera,transformed)
pixel=[projection.x*width,(1-projection.y)*height]
parent=obj.parent
result={'anchor_sha256':sha(args.anchor),'command_sha256':sha(command_path),'renderer_sha256':sha(renderer),
    'preparation_matrix':original['matrix_world'],'imported_matrix':[list(r) for r in obj.matrix_world],
    'evaluated_matrix':[list(r) for r in evaluated.matrix_world],
    'basis':[list(r) for r in obj.matrix_basis],
    'parent':parent.name if parent else None,'parent_matrix':[list(r) for r in parent.matrix_world] if parent else None,
    'camera_matrix':[list(r) for r in scene.camera.matrix_world],
    'original_anchor_world':list(world),'render_anchor_world':list(transformed),
    'original_anchor_pixels':row['anchor_pixels'],'render_anchor_pixels':pixel,
    'pixel_difference':[a-b for a,b in zip(pixel,row['anchor_pixels'])],
    'pose':pose,'source_frame':row['source_frame'],'boundary':'Exact preset transform investigation; no appearance approval'}
(out/'anchor-trace.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
if args.component_renders:
    # These are task-owned in-memory copies appended into a diagnostic scene.
    # Remove only their visibility actions so each still retains its declared set.
    imported=[o for o in scene.objects if o.name.startswith('landing_')]
    for part in imported:
        part.animation_data_clear();part.hide_render=True
    components={p['name'] for p in prepared['poses'][pose-1]['objects']}
    graph=preset_api['compositor_tree'](scene)
    sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
    from nexus_common import GpuLock,gpu_memory,gpu_memory_policy
    lock=GpuLock();result['resources']={'policy':gpu_memory_policy('all-available'),'before':gpu_memory(),'stills':[]}
    try:
        for family,names in [('primary',{name}),('secondary',components-{name}),('combined',components)]:
            for part in imported: part.hide_render=part.name not in names
            for node in graph.nodes:
                if node.bl_idname=='CompositorNodeOutputFile' and not node.mute:
                    preset_api['set_file_output_path'](node,out/family/node.label)
            scene.render.filepath=str(out/family/'composite.png')
            started=time.monotonic();bpy.ops.render.render(write_still=True)
            result['resources']['stills'].append({'family':family,'seconds':time.monotonic()-started,'gpu':gpu_memory()})
    finally:
        lock.close()
    result['component_renders']=[{'path':str(p.relative_to(out)),'sha256':sha(p)}
        for family in ('primary','secondary','combined') for p in sorted((out/family).rglob('*.png'))]
    (out/'anchor-trace.json').write_text(json.dumps(result,indent=2)+'\n')
