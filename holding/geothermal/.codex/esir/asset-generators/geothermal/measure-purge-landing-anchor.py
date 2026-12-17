"""Measure one fixed ground-plane anchor without changing rendered foam pixels.

The reference is the largest connected primary surface retained by the landing
preparation, not spray, invisible components, or the full rendered canvas. The
area-weighted centroid locates the spread; it does not approve its gameplay radius.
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

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preparation',type=Path,required=True)
parser.add_argument('--render',type=Path,required=True)
parser.add_argument('--packed',type=Path,required=True)
parser.add_argument('--pose',type=int,required=True)
parser.add_argument('--variant',choices=('splash','splash-2','splash-3','splash-4'),default='splash')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path(__file__).resolve().parents[4]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
bound=lambda p:{'path':str(p.resolve().relative_to(root)),'sha256':sha(p)}
args.output=args.output.resolve()
if not args.output.is_relative_to(root/'output') or args.output.exists():
    raise ValueError('Use a fresh task-owned output receipt')
preparation=args.preparation.resolve();prepared=json.loads(preparation.read_text())
blend=preparation.with_suffix('.blend')
render_path=args.render.resolve()/'Render/factorio-preset-render-manifest.json'
render=json.loads(render_path.read_text())
completion_path=args.render.resolve()/'render-completion.json'
completion=json.loads(completion_path.read_text())
crop_path=args.packed.resolve()/'crop-manifest.json';crop=json.loads(crop_path.read_text())
provenance=json.loads((args.packed/'nexus-source.json').read_text())
if (sha(blend)!=prepared['blend_sha256'] or provenance['preparation_sha256']!=sha(preparation)
        or provenance['crop_manifest_sha256']!=sha(crop_path)
        or provenance['render_completion_sha256']!=sha(completion_path)
        or completion['render_manifest_sha256']!=sha(render_path)
        or render['normalization']['enabled'] or render['directions']!=1
        or render['initial_angle']!=0):
    raise ValueError('Need exact unchanged, unrotated landing preparation/render/packing')
pose=prepared['poses'][args.pose-1]
if pose['source_frame']!=prepared['presentation_preparation']['collapse_source_frame']:
    raise ValueError('Measure the declared held spreading pose')
items=[p for p in pose['objects'] if p['type']=='MESH' and p['source'].startswith('nxMesher_mesh')]
if len(items)!=1: raise ValueError('Expected one declared primary surface')
bpy.ops.wm.open_mainfile(filepath=str(blend),use_scripts=False)
original_obj=bpy.data.objects[items[0]['name']]
before_matrix=[list(r) for r in original_obj.matrix_world]
# A library blend can open into an empty context; hidden-pose matrices are not
# authoritative until the owning scene and reference pose have been evaluated.
source_scene=next(s for s in bpy.data.scenes if original_obj.name in s.objects)
bpy.context.window.scene=source_scene
source_scene.frame_set(args.pose);bpy.context.view_layer.update()
obj=original_obj.evaluated_get(bpy.context.evaluated_depsgraph_get());mesh=obj.data
evaluated_matrix=[list(r) for r in obj.matrix_world]
original_name=obj.name.removeprefix('landing_')
held=prepared['presentation_preparation']['held_components'][original_name]
first=held['first_vertex']
if first is None: raise ValueError('Reference pose has no grounded primary component')
parent=list(range(len(mesh.vertices)))
def find(i):
    while parent[i]!=i:
        parent[i]=parent[parent[i]];i=parent[i]
    return i
for edge in mesh.edges:
    a,b=(find(i) for i in edge.vertices);parent[b]=a
group=find(first)
selected=np.asarray([find(i)==group for i in range(len(parent))])
points=np.empty(len(mesh.vertices)*3,dtype=np.float64)
mesh.vertices.foreach_get('co',points);points=points.reshape(-1,3)
matrix=np.asarray(obj.matrix_world)
points=points@matrix[:3,:3].T+matrix[:3,3]
ground_limit=prepared['presentation_preparation']['ground_contact_height']
if not selected.any() or points[selected,2].min()>ground_limit:
    raise ValueError('Declared primary component does not touch its ground envelope')
mesh.calc_loop_triangles()
tri=np.asarray([t.vertices[:] for t in mesh.loop_triangles],dtype=np.int64)
tri=tri[selected[tri].all(axis=1)];vertices=points[tri]
edge_a=vertices[:,1,:2]-vertices[:,0,:2];edge_b=vertices[:,2,:2]-vertices[:,0,:2]
area=np.abs(edge_a[:,0]*edge_b[:,1]-edge_a[:,1]*edge_b[:,0])*.25
if area.sum()<=0: raise ValueError('Primary surface has no projected area')
centroid=np.average(vertices.mean(axis=1),axis=0,weights=area)
centroid[2]=0. # Ground-plane anchor, never the raised surface centroid.
geometry={'component':obj.name,'first_vertex':first,'vertices':int(selected.sum()),
    'triangles':len(tri),'projected_shell_area':float(area.sum()),
    'bounds':[points[selected].min(axis=0).tolist(),points[selected].max(axis=0).tolist()],
    'ground_anchor_world':centroid.tolist(),'ground_contact_limit':ground_limit,
    'matrix_before_scene_evaluation':before_matrix,'evaluated_matrix':evaluated_matrix,
    'evaluated_scene':source_scene.name,'evaluated_pose':source_scene.frame_current}
preset=Path(render['preset_blend'])
bpy.ops.wm.open_mainfile(filepath=str(preset),use_scripts=False)
scene=bpy.context.scene
# The saved preset's driver depends on properties installed by its render entry
# point. No model is imported here; omit that unused rotator before evaluation.
rotator=bpy.data.objects.get('Rotation by Frames & Directions')
if rotator and rotator.animation_data:
    rotator.animation_data_clear()
scene.frame_set(1)
scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=render['ortho_scale']
width,height=crop['source_dimensions']
scene.render.resolution_x=width;scene.render.resolution_y=height
scene.render.resolution_percentage=100
pixel=lambda p:[p.x*width,(1-p.y)*height]
anchor=pixel(world_to_camera_view(scene,scene.camera,Vector(centroid)))
origin=pixel(world_to_camera_view(scene,scene.camera,Vector((0,0,0))))
if max(abs(a-b) for a,b in zip(origin,[width/2,height/2]))>.01:
    raise ValueError('Preset origin is not the shared rendered canvas center')
pixels_per_tile=32/crop['scale']
correction=[(c-a)/pixels_per_tile for c,a in zip(origin,anchor)]
row={'variant':args.variant,'preparation':bound(preparation),'blend':bound(blend),
    'render_manifest':bound(render_path),'render_completion':bound(completion_path),
    'crop_manifest':bound(crop_path),'atlas':bound(root/crop['passes']['Object']['path']),
    'preset':bound(preset),'source_frame':pose['source_frame'],'pose':args.pose,
    'geometry':geometry,'canvas_dimensions':[width,height],'anchor_pixels':anchor,
    'crop_shift':crop['shift'],'correction_tiles':correction,
    'final_shift':[a+b for a,b in zip(crop['shift'],correction)]}
loaded=any(k.startswith('bl_ext.') and 'nexus' in k.lower() for k in sys.modules)
if loaded: raise ValueError('Measurement requires clean Blender without NeXus')
record={'schema':1,'kind':'purge-landing-anchor','neXus_loaded':False,
    'coordinates':'raw canvas pixels, origin top left, Y downward',
    'method':'Largest retained grounded primary component; absolute XY triangle-area centroid projected at Z=0',
    'generator':bound(Path(__file__)),'variants':[row],
    'appearance':'unverified; one fixed translation for the complete animation; no size or pixel changes'}
args.output.write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'output':str(args.output),'geometry':geometry,'anchor_pixels':anchor,'correction_tiles':correction}))
