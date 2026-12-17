"""Prepare a finite NeXus packet as supporting native travelling breakup.

Native transport owns bulk travel. A fixed polynomial fitted to the simulated
body removes that travel from all components, including its velocity Jacobian.
Source8..10 supplies the native three-frame loop;11..39 supplies its exit.
This is a reviewable pilot, not an approved replacement for native transport.
"""
import argparse,ast,copy,hashlib,json,math,sys
from pathlib import Path
import bpy
import numpy as np
from mathutils import Matrix

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--body-opacity',type=float,default=.2)
parser.add_argument('--secondary-radius-scale',type=float,default=1.,
    help='Presentation-only whitewater radius multiplier; preserve particle positions, IDs and timing')
parser.add_argument('--secondary-class',choices=('all','spray'),default='all')
parser.add_argument('--secondary-witness',type=Path,help='Original-bake-matched red/green class inspection; required for Spray selection')
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
repo=Path(__file__).resolve().parents[4]
args.input,args.output=args.input.resolve(),args.output.resolve()
if not args.output.is_relative_to(repo/'output') or args.output.exists() or args.output.with_suffix('.json').exists():
    raise ValueError('Use a fresh particle preparation')
if not 0<=args.body_opacity<=1: raise ValueError('Body opacity must be in [0,1]; zero isolates secondary breakup')
if not math.isfinite(args.secondary_radius_scale) or args.secondary_radius_scale<=0:
    raise ValueError('Secondary radius scale must be finite and positive')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
if (args.secondary_class=='spray') != (args.secondary_witness is not None):
    raise ValueError('Spray-only preparation requires its class-inspection receipt')
class_witness=None
native_frames={}
if args.secondary_witness:
    class_witness=json.loads(args.secondary_witness.read_text())
    native_path=Path(class_witness['original_job_path'])
    if (not class_witness['passed_replay'] or class_witness['peak_green_spray']<=0
            or not class_witness.get('class_settings_verified')
            or sha(native_path)!=class_witness['original_job_sha256']):
        raise ValueError('Unverified or changed native class evidence')
    native_job=json.loads(native_path.read_text())
    native_frames={f['frame']:f['native_witness']['objects'] for f in native_job['frames']}
record=json.loads(args.input.with_suffix('.json').read_text())
if not record.get('independent') or record.get('presentation_preparation') or record['blend_sha256']!=sha(args.input):
    raise ValueError('Expected an immutable independent packet source')
if [p['source_frame'] for p in record['poses']]!=list(range(8,40)):
    raise ValueError('Expected32 consecutive source poses8..39')
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_transfer import verify,witness
# Reuse the task's exact shader witness without executing another CLI pipeline.
spine_generator=Path(__file__).with_name('prepare-purge-nexus-spine.py')
function=next(n for n in ast.parse(spine_generator.read_text()).body if isinstance(n,ast.FunctionDef) and n.name=='material_digest')
exec(compile(ast.Module(body=[function],type_ignores=[]),str(spine_generator),'exec'))
bpy.ops.wm.open_mainfile(filepath=str(args.input),use_scripts=False)
checked=verify(args.input.with_suffix('.json'))
if not checked['passed']: raise ValueError('Packet transfer failed: '+json.dumps(checked))
source=next(s for s in bpy.data.scenes if record['poses'][0]['objects'][0]['name'] in s.objects)
arrays,centers={},[]
for pose in record['poses']:
    for item in pose['objects']:
        original=source.objects[item['name']]
        if original.type not in {'MESH','POINTCLOUD'}: raise ValueError('Unsupported packet component')
        attr=original.data.attributes.get('position')
        points=np.empty(len(attr.data)*3,dtype=np.float32) if attr else np.empty(0,dtype=np.float32)
        if attr: attr.data.foreach_get('vector',points)
        points=points.reshape((-1,3))
        matrix=np.asarray(original.matrix_world)
        points=points@matrix[:3,:3].T+matrix[:3,3]
        arrays[original.name]=points
        if original.type=='MESH' and len(points):
            centers.append((pose['source_frame'],np.median(points,axis=0)))
if len(centers)<8: raise ValueError('Insufficient body samples to separate bulk travel')
times=np.asarray([v[0] for v in centers],dtype=float)
values=np.asarray([v[1] for v in centers])
curve=np.column_stack([np.polyfit(times,values[:,axis],2) for axis in range(3)])
target=bpy.data.scenes.new('NeXus independent poses travelling packet')
target.frame_start,target.frame_end=1,32
target.render.fps,target.render.fps_base=record['fps'],record['fps_base']
target.render.threads_mode,target.render.threads='FIXED',6
target.unit_settings.scale_length=record['unit_scale']
result=copy.deepcopy(record);result['poses']=[]
materials={}
transparent_poses=[]
class_statistics=[]
for pose in record['poses']:
    row={k:v for k,v in pose.items() if k!='objects'};row['objects']=[]
    frame=pose['source_frame']
    center=np.asarray([np.polyval(curve[:,axis],frame) for axis in range(3)])
    speed=np.asarray([np.polyval(np.polyder(curve[:,axis]),frame) for axis in range(3)])*record['fps']/record['fps_base']
    # The mesher disappears at source30 while secondary spray lasts to39.
    # Fade the body during its actual shrinking interval rather than after it
    # has become empty; independent review identified that discontinuity in R1.
    progress=np.clip((frame-24)/6,0,1)
    body_tail=1-progress*progress*(3-2*progress)
    progress=np.clip((frame-30)/9,0,1)
    secondary_tail=1-progress*progress*(3-2*progress)
    visible_components=0
    for item in pose['objects']:
        original=source.objects[item['name']]
        obj=bpy.data.objects.new('packet_'+original.name,original.data.copy())
        target.collection.objects.link(obj);obj.matrix_world=Matrix.Identity(4)
        points=arrays[original.name]-center
        position=obj.data.attributes.get('position')
        if position: position.data.foreach_set('vector',points.astype(np.float32).reshape(-1))
        for name in ('velocity','nx_velocity'):
            attr=obj.data.attributes.get(name)
            if attr is None: continue
            if attr.data_type!='FLOAT_VECTOR' or attr.domain!='POINT': raise ValueError('Unexpected velocity representation')
            vectors=np.empty(len(attr.data)*3,dtype=np.float32);attr.data.foreach_get('vector',vectors)
            vectors=vectors.reshape((-1,3))@np.asarray(original.matrix_world)[:3,:3].T-speed
            attr.data.foreach_set('vector',vectors.astype(np.float32).reshape(-1))
        if obj.type=='MESH': obj.data.update()
        visibility=obj.data.attributes.new('ei_foam_visibility','FLOAT','POINT')
        opacity=body_tail*args.body_opacity if obj.type=='MESH' else secondary_tail
        opacities=np.full(len(points),opacity,dtype=np.float32)
        if args.secondary_class=='spray' and obj.type=='POINTCLOUD':
            ids=obj.data.attributes.get('nx_id');color=obj.data.attributes.get('nx_color')
            if len(points) and (ids is None or color is None):
                raise ValueError('Class selection needs retained native IDs and RGB')
            native_name=item['source'].removesuffix('_PointCloud')
            expected=native_frames[frame][native_name]
            if len(points)!=expected['count']:
                raise ValueError('Frozen population differs from native class witness')
            values=np.empty(len(points),dtype=np.int32)
            colors=np.empty((len(points),4),dtype=np.float32)
            radii=np.empty(len(points),dtype=np.float32)
            velocities=np.empty((len(points),3),dtype=np.float32)
            if len(points):
                ids.data.foreach_get('value',values)
                color.data.foreach_get('color',colors.reshape(-1))
                original.data.attributes['radius'].data.foreach_get('value',radii)
                original.data.attributes['nx_velocity'].data.foreach_get('vector',velocities.reshape(-1))
            velocities=(velocities@np.asarray(original.matrix_world)[:3,:3].T).astype(np.float32)
            order=np.argsort(values,kind='stable')
            for channel,array in (('ID',values[order]),('RGB',colors[order,:3]),
                    ('RADIUS',radii[order]),('POSITION',arrays[original.name].astype(np.float32)[order]),
                    ('VELOCITY',velocities[order])):
                wanted=(expected['channels']['COLOR']['rgb'] if channel=='RGB' else
                    expected['channels'][channel]['xyz'] if channel in ('POSITION','VELOCITY') else
                    expected['channels'][channel])
                if hashlib.sha256(np.ascontiguousarray(array).tobytes()).hexdigest()!=wanted['sha256']:
                    raise ValueError('Frozen native class/identity changed: '+channel)
            selected=np.all(np.isclose(colors[:,:3],[0,1,0],atol=1e-6),axis=1)
            opacities*=selected
            class_statistics.append({'source_frame':frame,'component':item['source'],
                'total':len(points),'spray':int(selected.sum())})
        if obj.type=='POINTCLOUD' and args.secondary_radius_scale!=1:
            radius=obj.data.attributes.get('radius')
            if radius is None: raise ValueError('Secondary radius treatment requires retained point radii')
            values=np.empty(len(radius.data),dtype=np.float32)
            radius.data.foreach_get('value',values)
            radius.data.foreach_set('value',values*args.secondary_radius_scale)
        if np.any(opacities>0): visible_components+=1
        visibility.data.foreach_set('value',opacities)
        for index,material in enumerate(obj.data.materials):
            if material is None: continue
            if material.name not in materials:
                changed=material.copy();changed.name='Travelling packet '+material.name
                nodes,links=changed.node_tree.nodes,changed.node_tree.links
                outputs=[n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
                if len(outputs)!=1 or len(outputs[0].inputs['Surface'].links)!=1: raise ValueError('Expected one material output')
                shader=outputs[0].inputs['Surface'].links[0].from_node
                if shader.type!='BSDF_PRINCIPLED': raise ValueError('Expected authored Principled material')
                attr=nodes.new('ShaderNodeAttribute');attr.attribute_name='ei_foam_visibility'
                multiply=nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY'
                multiply.inputs[1].default_value=shader.inputs['Alpha'].default_value
                if shader.inputs['Alpha'].is_linked: links.new(shader.inputs['Alpha'].links[0].from_socket,multiply.inputs[1])
                links.new(attr.outputs['Fac'],multiply.inputs[0]);links.new(multiply.outputs[0],shader.inputs['Alpha'])
                materials[material.name]=changed
            obj.data.materials[index]=materials[material.name]
        for output_frame in range(1,33):
            obj.hide_render=obj.hide_viewport=output_frame!=pose['pose']
            obj.keyframe_insert('hide_render',frame=output_frame);obj.keyframe_insert('hide_viewport',frame=output_frame)
        obj['nexus_transfer_pose']=pose['pose'];obj['nexus_source_frame']=frame
        row['objects'].append({'name':obj.name,'source':item['source'],**witness(obj)})
    result['poses'].append(row)
    if not visible_components: transparent_poses.append(pose['pose'])
if args.secondary_class=='spray' and any(
        sum(s['spray'] for s in class_statistics if s['source_frame']==frame)<=0 for frame in (8,9,10)):
    raise ValueError('Every declared native loop pose needs populated Spray detail')
target.frame_set(1)
bpy.data.libraries.write(str(args.output),{target},path_remap='RELATIVE_ALL',fake_user=True,compress=True)
result['blend_sha256']=sha(args.output)
result['presentation_preparation']={'generator_sha256':sha(Path(__file__)),
    'shader_witness_generator_sha256':sha(spine_generator),'input':str(args.input),'input_sha256':sha(args.input),
    'source_verification':checked,'center_track_coefficients':curve.tolist(),
    'geometry_policy':'One fitted bulk translation removed from positions and velocities; native transport owns travel',
    'body_opacity':args.body_opacity,'secondary_radius_scale':args.secondary_radius_scale,
    'body_tail_source_frames':[24,30],'secondary_tail_source_frames':[30,39],
    'secondary_class':args.secondary_class,'class_statistics':class_statistics,
    'secondary_witness':{'path':str(args.secondary_witness.resolve()),'sha256':sha(args.secondary_witness)} if args.secondary_witness else None,
    'native_job_binding':{'path':str(native_path),'sha256':class_witness['original_job_sha256'],
        'channels':['ID','RGB','POSITION','VELOCITY','RADIUS']} if class_witness else None,
    'native_loop_poses':[1,2,3],'native_exit_poses':list(range(4,33)),
    'declared_transparent_poses':transparent_poses,
    'material_graph_sha256':{m.name:material_digest(m) for m in materials.values()},
    'appearance':'unverified','native_composition':'unverified'}
args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(args.output),use_scripts=False)
verified=verify(args.output.with_suffix('.json'))
for name,expected in result['presentation_preparation']['material_graph_sha256'].items():
    if name not in bpy.data.materials or material_digest(bpy.data.materials[name])!=expected:
        verified['errors'].append('Material graph changed: '+name)
verified['passed']=not verified['errors'];verified['material_graphs_checked']=len(materials)
verified.update(input_sha256=sha(args.output),manifest_sha256=sha(args.output.with_suffix('.json')))
args.output.with_name(args.output.stem+'-verification.json').write_text(json.dumps(verified,indent=2)+'\n')
if not verified['passed']: raise ValueError('Prepared packet failed reload: '+json.dumps(verified))
print(json.dumps({'output':str(args.output),'poses':32,'empty':result['presentation_preparation']['declared_transparent_poses']}))
