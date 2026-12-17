"""Prepare an explicit landing-art derivative from verified independent poses.

Keep the native solve and transfer immutable. Small detached body components fade
by projected area; secondary spray fades through its retained age/lifetime data.
The fixed center shift is presentation geometry, not a gameplay-radius change.
"""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
import numpy as np
from mathutils import Matrix,Vector,noise

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input',type=Path,required=True)
parser.add_argument('--verification',type=Path,help='Optional bound clean-source receipt; immutable hashes and copied geometry are checked again')
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--center-y',type=float,default=1.7)
parser.add_argument('--ground-scale',type=float,nargs=2,default=(1.,1.),metavar=('X','Y'),
    help='Explicit presentation-plane scale, applied to every component around the fixed source center')
parser.add_argument('--height-scale',type=float,default=1.,help='Presentation height multiplier; does not alter the retained solve')
parser.add_argument('--minimum-area',type=float,default=.02)
parser.add_argument('--full-area',type=float,default=.10)
parser.add_argument('--fade-start',type=float,default=26)
parser.add_argument('--fade-end',type=float,default=62)
parser.add_argument('--collapse-after',type=int,help='Hold this exact body pose after spreading; flatten and open pores through fade-end')
parser.add_argument('--spray-tail',type=float,default=10,help='Source-frame fade duration for secondary spray after the selected spreading pose')
parser.add_argument('--poses',help='Optional increasing original pose indices for a small comparison; full source stays immutable')
parser.add_argument('--pore-timing',choices=('legacy','coverage'),default='legacy')
parser.add_argument('--opening-start',type=float,help='Begin connected readability openings during spreading, before the held pose')
parser.add_argument('--opening-coverage',type=float,default=0.,help='Projected coverage removed by the held pose, at most 30 percent')
parser.add_argument('--pore-softness',type=float,default=.12,help='Soft edge width for the spreading-opening coverage treatment')
parser.add_argument('--pore-seed',type=int,default=11011,help='Nonzero Blender vector-noise seed; zero uses wall-clock time')
parser.add_argument('--ground-contact',type=float,help='Fade held body islands whose original minimum world Z exceeds this height')
parser.add_argument('--hold-largest-grounded',action='store_true',help='Hold only the source spreading component; all other islands use the short tail')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
repo = Path(__file__).resolve().parents[4]
args.output = args.output.resolve()
if any(value is not None and not math.isfinite(value) for value in
       (args.center_y,*args.ground_scale,args.height_scale,args.minimum_area,args.full_area,args.fade_start,args.fade_end,
        args.spray_tail,args.opening_start,args.opening_coverage,args.pore_softness,args.ground_contact)):
    raise ValueError('Landing dimensions, coverage and timing must be finite')
if not all(.25<=value<=3 for value in (*args.ground_scale,args.height_scale)):
    raise ValueError('Explicit presentation scales must stay within .25 to 3')
if not args.output.is_relative_to(repo/'output') or args.output.exists() or args.output.with_suffix('.json').exists():
    raise ValueError('Use a fresh preparation path in repository output')
if not 0 <= args.minimum_area < args.full_area or args.fade_start >= args.fade_end:
    raise ValueError('Invalid area or fade interval')
if args.collapse_after is not None and args.collapse_after>=args.fade_end:
    raise ValueError('Collapse must end after its selected spreading pose')
if args.spray_tail<=0:
    raise ValueError('Secondary tail needs a positive duration')
if not 0<=args.opening_coverage<=.3 or not 0<args.pore_softness<=.3:
    raise ValueError('Readability coverage or pore softness is outside its declared range')
if args.opening_coverage and (args.pore_timing!='coverage' or args.collapse_after is None
        or args.opening_start is None or args.opening_start>=args.collapse_after):
    raise ValueError('Spreading openings require coverage timing and an earlier opening start')
if not 1<=args.pore_seed<=2147483647:
    raise ValueError('Pore seed must be a positive signed 32-bit integer')
if args.ground_contact is not None and not 0<=args.ground_contact<=.5:
    raise ValueError('Ground-contact height must be within the declared low impact envelope')
if args.hold_largest_grounded and (args.ground_contact is None or args.collapse_after is None):
    raise ValueError('Largest-grounded holding needs a contact height and spreading pose')
digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
record = json.loads(args.input.with_suffix('.json').read_text())
verification = json.loads(args.verification.read_text()) if args.verification else None
if (not record.get('independent') or (verification is not None and not verification.get('passed'))
        or record['blend_sha256'] != digest(args.input)
        or record.get('presentation_preparation')):
    raise ValueError('Expected an unchanged, verified independent source')
if verification is not None and (verification.get('input_sha256')!=digest(args.input)
        or verification.get('manifest_sha256')!=digest(args.input.with_suffix('.json'))
        or verification.get('neXus_loaded') is not False or verification.get('poses')!=len(record['poses'])):
    raise ValueError('Earlier clean verification is not bound to this complete source')
chosen = [int(value) for value in args.poses.split(',')] if args.poses else list(range(1,len(record['poses'])+1))
if not chosen or chosen!=sorted(set(chosen)) or chosen[0]<1 or chosen[-1]>len(record['poses']):
    raise ValueError('Expected increasing valid source pose indices')
selected_poses = [record['poses'][index-1] for index in chosen]
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_transfer import witness, standard_nodes, verify
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()),use_scripts=False)
checked_source = copy.deepcopy(verification) if verification is not None else verify(args.input.with_suffix('.json'))
if not checked_source['passed']:
    raise ValueError('Fresh source verification failed: '+json.dumps(checked_source))
source_verification = args.output.with_name(args.output.stem+'-source-verification.json')
if source_verification.exists():
    raise FileExistsError('Keep the previous source-verification receipt; choose a fresh output revision')
checked_source.update(input_sha256=digest(args.input),manifest_sha256=digest(args.input.with_suffix('.json')))
checked_source['reuse'] = {'path':str(args.verification.resolve()),'sha256':digest(args.verification)} if verification is not None else None
source_verification.write_text(json.dumps(checked_source,indent=2)+'\n')
source = next(s for s in bpy.data.scenes if record['poses'][0]['objects'][0]['name'] in s.objects)
collapse_pose = next((p for p in record['poses'] if p['source_frame']==args.collapse_after),None)
if args.collapse_after is not None and collapse_pose is None:
    raise ValueError('Selected spreading pose must exist exactly in the source transfer')
target = bpy.data.scenes.new('NeXus independent poses landing preparation')
target.frame_start,target.frame_end = 1,len(selected_poses)
target.render.fps,target.render.fps_base = record['fps'],record['fps_base']
target.render.threads_mode,target.render.threads = 'FIXED',6
target.unit_settings.scale_length = record['unit_scale']
materials = {}
stats = []
pore_values = {}
held_components = {}
# noise_vector uses seeded coordinate offsets even with PERLIN_ORIGINAL.
# Blender initializes those offsets from wall-clock time. Pin them before any
# pore samples so sparse and complete preparations share the same erosion.
noise.seed_set(args.pore_seed)

def smooth(value):
    value = max(0.,min(1.,value))
    return value*value*(3-2*value)

def pore_field(position):
    """World-fixed, domain-warped Perlin erosion with unequal feature sizes."""
    key = (position.x,position.y)
    if key not in pore_values:
        point = Vector((position.x*.72+11.03,position.y*.72-7.21,4.79))
        warped = point+.65*noise.noise_vector(point*.45+Vector((8.13,3.71,2.19)),noise_basis='PERLIN_ORIGINAL')
        value = (.65*noise.noise(warped,noise_basis='PERLIN_ORIGINAL')
                 +.25*noise.noise(warped*2.13+Vector((3.17,7.43,5.29)),noise_basis='PERLIN_ORIGINAL')
                 +.10*noise.noise(warped*4.61+Vector((9.37,1.73,6.41)),noise_basis='PERLIN_ORIGINAL'))
        pore_values[key] = max(0.,min(1.,.5+.7*value))
    return pore_values[key]

def material_digest(material):
    """Bind the actual prepared shader, beyond the transfer's material names."""
    def value(socket):
        raw = socket.default_value
        return raw if isinstance(raw,(str,int,float,bool)) else list(raw)
    graph = material.node_tree
    nodes = []
    for node in graph.nodes:
        entry = {'name':node.name,'type':node.bl_idname,
                 'inputs':[(s.identifier,value(s)) for s in node.inputs if hasattr(s,'default_value')]}
        for key in ('operation','attribute_name','is_active_output','distribution','subsurface_method'):
            if hasattr(node,key):
                entry[key] = getattr(node,key)
        nodes.append(entry)
    links = sorted((l.from_node.name,l.from_socket.identifier,l.to_node.name,l.to_socket.identifier)
                   for l in graph.links)
    return hashlib.sha256(json.dumps({'nodes':nodes,'links':links},sort_keys=True).encode()).hexdigest()

def body_visibility(obj, frame, original):
    mesh = obj.data
    parent = list(range(len(mesh.vertices)))
    def find(index):
        while parent[index] != index:
            parent[index] = parent[parent[index]]
            index = parent[index]
        return index
    for edge in mesh.edges:
        a,b = (find(i) for i in edge.vertices)
        parent[b] = a
    groups = [find(i) for i in range(len(mesh.vertices))]
    areas = {}
    vertex_areas = np.zeros(len(mesh.vertices),dtype=np.float64)
    edge_uses = {}
    positions = [obj.matrix_world@v.co for v in mesh.vertices]
    heights = {}
    if args.ground_contact is not None:
        for group,vertex in zip(groups,original.data.vertices):
            z = (original.matrix_world@vertex.co).z
            heights[group] = min(heights.get(group,z),z)
    for polygon in mesh.polygons:
        indices = list(polygon.vertices)
        for a,b in zip(indices,indices[1:]+indices[:1]):
            key = (min(a,b),max(a,b))
            edge_uses[key] = edge_uses.get(key,0)+1
        # Half the summed absolute face projections approximates the footprint
        # of a closed shell. It is deliberately not an open-film area measure.
        area = abs(sum(positions[a].x*positions[b].y-positions[b].x*positions[a].y
                       for a,b in zip(indices,indices[1:]+indices[:1])))*.25
        if indices:
            group = groups[indices[0]]
            areas[group] = areas.get(group,0.)+area
            vertex_areas[indices] += area/len(indices)
    if any(count!=2 for count in edge_uses.values()) or len(edge_uses)!=len(mesh.edges):
        raise ValueError('Fragment area proxy requires closed manifold surfaces: '+obj.name)
    fade = 1-smooth((frame-args.fade_start)/(args.fade_end-args.fade_start))
    weights = {group:smooth((area-args.minimum_area)/(args.full_area-args.minimum_area))*fade
               for group,area in areas.items()}
    held = {group for group in areas if args.ground_contact is None or heights[group]<=args.ground_contact}
    if args.hold_largest_grounded:
        if original.name not in held_components:
            first = {}
            for index,group in enumerate(groups):
                first.setdefault(group,index)
            chosen = min(held,key=lambda group:(-areas[group],first[group])) if held else None
            held_components[original.name] = {'group':chosen,'first_vertex':first.get(chosen),
                'projected_area':areas.get(chosen,0.),'selection':'largest original grounded projected area; first vertex breaks ties'}
        chosen = held_components[original.name]['group']
        held = {chosen} if chosen is not None else set()
    values = [weights.get(group,0.) for group in groups]
    if args.ground_contact is not None and args.collapse_after is not None and frame>args.collapse_after:
        tail = 1-smooth((frame-args.collapse_after)/args.spray_tail)
        values = [value*(1. if group in held else tail) for value,group in zip(values,groups)]
    pore_stats = None
    if args.collapse_after is not None and (frame>args.collapse_after or
            (args.opening_coverage and frame>args.opening_start)):
        phase = smooth((frame-args.collapse_after)/(args.fade_end-args.collapse_after))
        field = [pore_field(p) for p in positions]
        threshold = phase*1.15-.15
        softness = .15
        if args.pore_timing=='coverage' and args.opening_coverage:
            # Resolve the opacity loss against projected area, not vertex
            # density. The same world-fixed pores continue through the held
            # pose; soft rims thin with the film instead of appearing abruptly.
            fraction = args.opening_coverage*smooth((frame-args.opening_start)/
                       (args.collapse_after-args.opening_start))
            fraction += (1-args.opening_coverage)*max(0.,min(1.,
                        (frame-args.collapse_after)/(args.fade_end-args.collapse_after)))
            softness = args.pore_softness
            field_array = np.asarray(field)
            area_weights = vertex_areas*np.asarray([group in held and weights.get(group,0.)>0 for group in groups])
            total_area = float(area_weights.sum())
            measured = None
            threshold = float(field_array.min(initial=0.))-softness
            if total_area>0:
                low,high = threshold,float(field_array.max(initial=1.))
                for _ in range(24):
                    threshold = (low+high)/2
                    edge = np.clip((field_array-threshold)/softness,0.,1.)
                    visible = edge*edge*(3-2*edge)
                    coverage = float(np.dot(visible,area_weights)/total_area)
                    if coverage>1-fraction:
                        low = threshold
                    else:
                        high = threshold
                measured = 1-coverage
                if abs(measured-fraction)>1e-5:
                    raise ValueError('Projected pore coverage solve failed: '+obj.name)
            pore_stats = {'requested_projected_loss':fraction,'measured_projected_loss':measured,
                          'eligible_projected_area':total_area,
                          'measurement_status':'measured' if total_area>0 else 'no eligible projected area',
                          'threshold':threshold,'softness':softness,
                          'measure':'area-weighted shell projection; not native visible union'}
        elif args.pore_timing=='coverage':
            # Use the actual field distribution, rather than sweeping a narrow
            # noise range late in the tail. This spreads the loss across poses.
            ranked = sorted(value for value,group in zip(field,groups)
                            if group in held and weights.get(group,0.)>0)
            fraction = max(0.,min(1.,(frame-args.collapse_after)/(args.fade_end-args.collapse_after)))
            softness = .08
            if ranked:
                at = fraction*(len(ranked)-1)
                low = int(at); high = min(low+1,len(ranked)-1)
                threshold = ranked[low]+(ranked[high]-ranked[low])*(at-low)-softness*(1-fraction)
            else:
                threshold = 1.
        # Fixed world-space openings grow through the tail; the footprint does
        # not shrink toward a ball, and no late capillary rim is revealed.
        for index,pore in enumerate(field):
            if groups[index] not in held:
                # Airborne islands use the explicit short tail, including a
                # mesh made entirely of elevated components. Ground erosion
                # must not turn that fade into an immediate disappearance.
                continue
            values[index] *= smooth((pore-threshold)/softness)
    stats.append({'frame':frame,'components':len(set(groups)),
                  'pre_pore_visible_components':sum(w>0 for w in weights.values()),
                  'pre_pore_full_components':sum(w>=fade and fade>0 for w in weights.values()),
                  'coverage_fade':fade,'spreading_openings':pore_stats})
    return values

def spray_visibility(data,frame):
    age,life = data.attributes.get('nx_time'),data.attributes.get('nx_life')
    if len(data.points) and (age is None or life is None):
        raise ValueError('Secondary opacity needs retained age and lifetime')
    tail = 1-smooth((frame-args.collapse_after)/args.spray_tail) if args.collapse_after is not None else 1.
    return [tail*smooth((1-a.value/l.value)/.35) if l.value>0 else 0.
            for a,l in zip(age.data,life.data)] if len(data.points) else []

result = copy.deepcopy(record)
result['poses'] = []
for pose_index,pose in enumerate(selected_poses,1):
    row = {k:v for k,v in pose.items() if k!='objects'}
    row['pose'] = pose_index
    row['objects'] = []
    row['component_source_frames'] = {}
    row['component_visibility'] = {}
    for item in pose['objects']:
        original = source.objects[item['name']]
        if original.type not in {'MESH','POINTCLOUD'}:
            raise ValueError('Unsupported landing component: '+original.type)
        selected = item
        selected_frame = pose['source_frame']
        if (collapse_pose is not None and original.type=='MESH' and not item['empty']
                and args.collapse_after<pose['source_frame']<args.fade_end):
            selected = next(p for p in collapse_pose['objects'] if p['source']==item['source'])
            original = source.objects[selected['name']]
            selected_frame = args.collapse_after
        obj = bpy.data.objects.new('landing_'+original.name,original.data.copy())
        collapse = 1.
        if collapse_pose is not None:
            collapse = 1-.92*smooth((pose['source_frame']-args.collapse_after)/(args.fade_end-args.collapse_after))
        obj.matrix_world = Matrix.Diagonal((*args.ground_scale,args.height_scale,1))@Matrix.Translation((0,-args.center_y,0))@(
            Matrix.Diagonal((1,1,collapse,1)) if obj.type=='MESH' else Matrix.Identity(4))@original.matrix_world
        target.collection.objects.link(obj)
        values = body_visibility(obj,pose['source_frame'],original) if obj.type=='MESH' else spray_visibility(obj.data,pose['source_frame'])
        row['component_visibility'][obj.name]={'values':len(values),
            'maximum':float(max(values)) if len(values) else 0.}
        attr = obj.data.attributes.new('ei_foam_visibility','FLOAT','POINT')
        attr.data.foreach_set('value',values)
        for index,material in enumerate(obj.data.materials):
            if material is None:
                continue
            if material.name not in materials:
                replacement = material.copy()
                replacement.name = 'Prepared landing '+material.name
                nodes,links = replacement.node_tree.nodes,replacement.node_tree.links
                outputs = [n for n in nodes if n.type=='OUTPUT_MATERIAL' and n.is_active_output]
                if len(outputs)!=1 or len(outputs[0].inputs['Surface'].links)!=1:
                    raise ValueError('Expected one connected material surface: '+material.name)
                shader = outputs[0].inputs['Surface'].links[0].from_node
                if shader.type!='BSDF_PRINCIPLED':
                    raise ValueError('Landing fade requires a directly connected Principled shader: '+material.name)
                attribute = nodes.new('ShaderNodeAttribute')
                attribute.attribute_name = 'ei_foam_visibility'
                multiply = nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY'
                multiply.inputs[1].default_value = shader.inputs['Alpha'].default_value
                if shader.inputs['Alpha'].is_linked:
                    links.new(shader.inputs['Alpha'].links[0].from_socket,multiply.inputs[1])
                links.new(attribute.outputs['Fac'],multiply.inputs[0])
                links.new(multiply.outputs[0],shader.inputs['Alpha'])
                standard_nodes(replacement.node_tree)
                materials[material.name] = replacement
            obj.data.materials[index] = materials[material.name]
        for frame in range(1,len(selected_poses)+1):
            obj.hide_render = obj.hide_viewport = frame!=pose_index
            obj.keyframe_insert('hide_render',frame=frame)
            obj.keyframe_insert('hide_viewport',frame=frame)
        obj['nexus_transfer_pose'] = pose_index
        obj['nexus_source_frame'] = selected_frame
        row['component_source_frames'][obj.name] = selected_frame
        actual = witness(obj)
        if actual['geometry_hash']!=selected['geometry_hash'] or any(
                actual['attributes'].get(key)!=value for key,value in selected['attributes'].items()):
            raise ValueError('Preparation altered retained geometry or attributes: '+obj.name)
        row['objects'].append({'name':obj.name,'source':item['source'],**actual})
    row['declared_empty'] = all(p['empty'] for p in row['objects'])
    result['poses'].append(row)
target.frame_set(1)
result['source_frames'] = [pose['source_frame'] for pose in selected_poses]
args.output.parent.mkdir(parents=True,exist_ok=True)
bpy.data.libraries.write(str(args.output),{target},path_remap='RELATIVE_ALL',fake_user=True,compress=True)
result['blend_sha256'] = digest(args.output)
result['presentation_preparation'] = {'generator_sha256':digest(Path(__file__)),
    'input':str(args.input.resolve()),'input_sha256':digest(args.input),
    'verification':str(source_verification),'verification_sha256':digest(source_verification),
    'earlier_receipt':{'path':str(args.verification.resolve()),'sha256':digest(args.verification)} if args.verification else None,
    'source_verification':checked_source,
    'owning_scene':target.name,'fixed_center_y':args.center_y,
    'ground_scale':list(args.ground_scale),'height_scale':args.height_scale,
    'area_interval':[args.minimum_area,args.full_area],
    'area_measure':'half summed absolute XY face projections; closed manifold shell proxy, not union area',
    'fade_source_frames':[args.fade_start,args.fade_end],'spray_fade_last_lifetime_fraction':.35,
    'secondary_tail_frames':args.spray_tail if collapse_pose else None,
    'ground_contact_height':args.ground_contact,'pore_timing':args.pore_timing,
    'opening_start':args.opening_start,'opening_coverage':args.opening_coverage,
    'pore_softness':args.pore_softness if args.opening_coverage else None,
    'pore_seed':args.pore_seed,
    'hold_largest_grounded':args.hold_largest_grounded,'held_components':held_components,
    'selected_original_poses':chosen,
    'geometry_policy':'vertices/topology retained; recorded presentation transform, optional vertical collapse and explicit per-point visibility',
    'collapse_source_frame':args.collapse_after,'tail_policy':'stationary footprint with vertical flattening and expanding opacity pores' if collapse_pose else 'original simulated poses',
    'pore_field':'domain-warped three-frequency PERLIN_ORIGINAL; fixed authored coordinate offsets' if collapse_pose else None,
    'material_graph_sha256':{m.name:material_digest(m) for m in materials.values()},
    'statistics':stats,'appearance':'unreviewed derivative','gameplay_radius_changed':False}
result['presentation_preparation']['declared_transparent_poses'] = [p['pose'] for p in result['poses']
    if all(v['maximum']==0 for v in p['component_visibility'].values())]
visible_poses=[p['pose'] for p in result['poses']
    if p['pose'] not in result['presentation_preparation']['declared_transparent_poses']]
if not visible_poses or any(visible_poses[0]<p<visible_poses[-1]
        for p in result['presentation_preparation']['declared_transparent_poses']):
    raise ValueError('Landing needs one continuous visible interval; unexpected empty interiors are fatal')
result['presentation_preparation']['native_landing'] = {
    'frame_count':32,'animation_speed':.75,'duration_ticks':32/.75,
    'mapping':'explicit source-frame retiming; secondary poses retain their own source ages',
    'complete_frame_inventory':len(result['poses'])==32}
args.output.with_suffix('.json').write_text(json.dumps(result,indent=2)+'\n')
bpy.ops.wm.open_mainfile(filepath=str(args.output),use_scripts=False)
checked_output = verify(args.output.with_suffix('.json'))
for name,expected in result['presentation_preparation']['material_graph_sha256'].items():
    if name not in bpy.data.materials or material_digest(bpy.data.materials[name])!=expected:
        checked_output['errors'].append('Prepared material graph differs after reload: '+name)
checked_output['passed'] = not checked_output['errors']
checked_output.update(input_sha256=digest(args.output),manifest_sha256=digest(args.output.with_suffix('.json')),
                      source_sha256=digest(args.input),material_graphs_checked=len(materials))
args.output.with_name(args.output.stem+'-verification.json').write_text(json.dumps(checked_output,indent=2)+'\n')
if not checked_output['passed']:
    raise ValueError('Prepared reload failed: '+json.dumps(checked_output))
print(json.dumps({'output':str(args.output),'poses':len(result['poses']),'statistics':stats}))
