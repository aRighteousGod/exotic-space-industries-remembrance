"""Prepare one interior NeXus flow segment for a native stream-loop pilot.

One centerline and axial interval serve every pose. Source geometry stays immutable;
this derivative straightens only ballistic curvature and hides finite-source caps.
The last pose is a natural next-frame reference, never part of the 32-frame loop.
Rendered wrap/neighbor comparison and native accumulation remain acceptance gates.
"""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np
from mathutils import Matrix

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--axial-start',type=float,default=.65)
parser.add_argument('--axial-end',type=float,default=2.85)
parser.add_argument('--end-feather',type=float,default=.28)
parser.add_argument('--transverse-scale',type=float,default=1.,
                    help='Scale both transverse axes after straightening; keep axial extent and timing')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
repo = Path(__file__).resolve().parents[4]
args.input,args.output = args.input.resolve(),args.output.resolve()
if not args.output.is_relative_to(repo/'output') or args.output.exists() or args.output.with_suffix('.json').exists():
    raise ValueError('Use a fresh task-owned spine preparation')
if not 0<args.end_feather<(args.axial_end-args.axial_start)/2:
    raise ValueError('A fixed positive interior interval must leave a visible center')
if not np.isfinite(args.transverse_scale) or not .5<=args.transverse_scale<=3:
    raise ValueError('Transverse scale must be finite and between0.5 and3')
sha = lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
record = json.loads(args.input.with_suffix('.json').read_text())
if not record.get('independent') or record.get('presentation_preparation') or record['blend_sha256']!=sha(args.input):
    raise ValueError('Expected an immutable independent source')
frames = [p['source_frame'] for p in record['poses']]
if len(frames)!=33 or frames!=list(range(frames[0],frames[0]+33)):
    raise ValueError('Use32 consecutive steady poses plus the natural next frame')
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_transfer import verify,witness

def material_digest(material):
    def value(socket):
        raw=socket.default_value
        return raw if isinstance(raw,(str,int,float,bool)) else list(raw)
    nodes=[]
    for node in material.node_tree.nodes:
        item={'name':node.name,'type':node.bl_idname,
              'inputs':[(s.identifier,value(s)) for s in node.inputs if hasattr(s,'default_value')]}
        for key in ('operation','attribute_name','is_active_output','distribution','subsurface_method'):
            if hasattr(node,key): item[key]=getattr(node,key)
        nodes.append(item)
    links=sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                 for l in material.node_tree.links)
    return hashlib.sha256(json.dumps({'nodes':nodes,'links':links},sort_keys=True).encode()).hexdigest()

bpy.ops.wm.open_mainfile(filepath=str(args.input),use_scripts=False)
checked = verify(args.input.with_suffix('.json'))
if not checked['passed']:
    raise ValueError('Source transfer failed: '+json.dumps(checked))
source = next(s for s in bpy.data.scenes if record['poses'][0]['objects'][0]['name'] in s.objects)
arrays = {}
for pose in record['poses']:
    if len(pose['objects'])!=1 or pose['objects'][0]['type']!='MESH' or pose['objects'][0]['empty']:
        raise ValueError('Spine uses only the connected primary mesher, with all steady poses populated')
    obj = source.objects[pose['objects'][0]['name']]
    points = np.empty(len(obj.data.vertices)*3,dtype=np.float32)
    obj.data.vertices.foreach_get('co',points)
    points = points.reshape((-1,3))
    matrix = np.asarray(obj.matrix_world)
    arrays[obj.name] = points@matrix[:3,:3].T+matrix[:3,3]

# Use all production poses, without the next-frame reference, to fit one fixed
# ballistic centerline. Source sampling density does not weight one pose more.
edges = np.linspace(args.axial_start,args.axial_end,25)
samples = []
for points in list(arrays.values())[:32]:
    for low,high in zip(edges[:-1],edges[1:]):
        selection = (points[:,1]>=low)&(points[:,1]<high)
        if selection.sum()<8:
            raise ValueError('Interior source interval is not continuously populated')
        samples.append([(low+high)/2,float(np.median(points[selection,2]))])
samples = np.asarray(samples)
curve = np.polyfit(samples[:,0],samples[:,1],2)
target = bpy.data.scenes.new('NeXus independent poses spine pilot')
target.frame_start,target.frame_end = 1,33
target.render.fps,target.render.fps_base = record['fps'],record['fps_base']
target.render.threads_mode,target.render.threads = 'FIXED',6
target.unit_settings.scale_length = record['unit_scale']
result = copy.deepcopy(record)
result['poses'] = []
materials = {}
statistics = []
middle = (args.axial_start+args.axial_end)/2
for pose in record['poses']:
    item = pose['objects'][0]
    original = source.objects[item['name']]
    points = arrays[original.name].copy()
    axial = points[:,1].copy()
    fraction = np.clip(np.minimum((axial-args.axial_start)/args.end_feather,
                                 (args.axial_end-axial)/args.end_feather),0,1)
    opacity = fraction*fraction*(3-2*fraction)
    points[:,2] -= np.polyval(curve,axial)
    # Local +Y flow becomes screen-horizontal world +X. The native stream owns
    # trajectory and link placement. A declared transverse-only comparison changes
    # width/depth together while preserving axial extent, timing and end feather.
    points = np.column_stack((axial-middle,-points[:,0],points[:,2]))
    points[:,1:] *= args.transverse_scale
    obj = bpy.data.objects.new('spine_'+original.name,original.data.copy())
    target.collection.objects.link(obj)
    obj.matrix_world = Matrix.Identity(4)
    obj.data.vertices.foreach_set('co',points.astype(np.float32).reshape(-1))
    # Retained flow vectors must follow the same local-to-world rotation and
    # straightening Jacobian as positions, even though this shader ignores them.
    for name in ('velocity','nx_velocity'):
        attr=obj.data.attributes.get(name)
        if attr is None: continue
        if attr.data_type!='FLOAT_VECTOR' or attr.domain!='POINT':
            raise ValueError('Unexpected velocity representation: '+name)
        vectors=np.empty(len(attr.data)*3,dtype=np.float32)
        attr.data.foreach_get('vector',vectors)
        vectors=vectors.reshape((-1,3))@np.asarray(original.matrix_world)[:3,:3].T
        vectors=np.column_stack((vectors[:,1],-vectors[:,0],
            vectors[:,2]-np.polyval(np.polyder(curve),axial)*vectors[:,1]))
        vectors[:,1:] *= args.transverse_scale
        attr.data.foreach_set('vector',vectors.astype(np.float32).reshape(-1))
    if obj.data.has_custom_normals:
        obj.data.normals_split_custom_set([(0.,0.,0.)]*len(obj.data.loops))
    obj.data.update()
    visibility = obj.data.attributes.new('ei_foam_visibility','FLOAT','POINT')
    visibility.data.foreach_set('value',opacity.astype(np.float32))
    for index,material in enumerate(obj.data.materials):
        if material is None:
            continue
        if material.name not in materials:
            changed = material.copy()
            changed.name = 'Interior spine '+material.name
            nodes,links = changed.node_tree.nodes,changed.node_tree.links
            outputs = [n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
            if len(outputs)!=1 or len(outputs[0].inputs['Surface'].links)!=1:
                raise ValueError('Expected one connected material output')
            shader = outputs[0].inputs['Surface'].links[0].from_node
            if shader.type!='BSDF_PRINCIPLED':
                raise ValueError('Spine preparation requires the authored Principled material')
            attr = nodes.new('ShaderNodeAttribute');attr.attribute_name='ei_foam_visibility'
            multiply = nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY'
            multiply.inputs[1].default_value=shader.inputs['Alpha'].default_value
            if shader.inputs['Alpha'].is_linked:
                links.new(shader.inputs['Alpha'].links[0].from_socket,multiply.inputs[1])
            links.new(attr.outputs['Fac'],multiply.inputs[0])
            links.new(multiply.outputs[0],shader.inputs['Alpha'])
            materials[material.name]=changed
        obj.data.materials[index]=materials[material.name]
    for frame in range(1,34):
        obj.hide_render=obj.hide_viewport=frame!=pose['pose']
        obj.keyframe_insert('hide_render',frame=frame)
        obj.keyframe_insert('hide_viewport',frame=frame)
    obj['nexus_transfer_pose']=pose['pose']
    obj['nexus_source_frame']=pose['source_frame']
    actual=witness(obj)
    result['poses'].append({**{k:v for k,v in pose.items() if k!='objects'},
                           'objects':[{'name':obj.name,'source':item['source'],**actual}]})
    visible=points[opacity>.1]
    statistics.append({'pose':pose['pose'],'visible_vertices':len(visible),
        'visible_bounds':[visible.min(axis=0).tolist(),visible.max(axis=0).tolist()],
        'source_geometry_sha256':item['geometry_hash'],'prepared_geometry_sha256':actual['geometry_hash']})

target.frame_set(1)
bpy.data.libraries.write(str(args.output),{target},path_remap='RELATIVE_ALL',fake_user=True,compress=True)
result['blend_sha256']=sha(args.output)
result['presentation_preparation']={'generator_sha256':sha(Path(__file__)),
    'input':str(args.input),'input_sha256':sha(args.input),'source_verification':checked,
    'geometry_policy':'One fixed quadratic centerline; fixed +Y to +X rotation; declared transverse scale; deformed normals recomputed',
    'transverse_scale':args.transverse_scale,
    'velocity_policy':'World-space straightening Jacobian applied to velocity/nx_velocity; original source remains immutable',
    'axial_interval':[args.axial_start,args.axial_end],'end_feather':args.end_feather,
    'centerline_coefficients':curve.tolist(),'production_poses':list(range(1,33)),
    'natural_next_reference_pose':33,'declared_transparent_poses':[],
    'material_graph_sha256':{m.name:material_digest(m) for m in materials.values()},
    'statistics':statistics,'loop_verdict':'unverified','native_composition':'unverified'}
args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(args.output),use_scripts=False)
verified=verify(args.output.with_suffix('.json'))
for name,expected in result['presentation_preparation']['material_graph_sha256'].items():
    if name not in bpy.data.materials or material_digest(bpy.data.materials[name])!=expected:
        verified['errors'].append('Prepared material graph differs after reload: '+name)
verified['passed']=not verified['errors']
verified['material_graphs_checked']=len(materials)
verified.update(input_sha256=sha(args.output),manifest_sha256=sha(args.output.with_suffix('.json')))
args.output.with_name(args.output.stem+'-verification.json').write_text(json.dumps(verified,indent=2)+'\n')
if not verified['passed']:
    raise ValueError('Prepared spine did not survive clean reload: '+json.dumps(verified))
print(json.dumps({'output':str(args.output),'poses':33,'centerline':curve.tolist(),'loop':'unverified'}))
