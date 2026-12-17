"""Render verified NeXus lanes through the unchanged Factorio preset renderer.

Presentation geometry: a metallic core, curves connecting native particle samples,
and native-radius points. Source attributes remain in the independent library;
the derivative uses explicit opacity, never the beta cache's normalized alpha.
"""
from pathlib import Path
import hashlib
import importlib.util
import json
import math
import os
import sys
import bpy
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).parent
CATALOGUE_PATH=Path(os.environ.get('ESIR_BULLET_CATALOGUE',HERE/'catalogue.json'))
CATALOGUE=json.loads(CATALOGUE_PATH.read_text())
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
import render_factorio_preset as preset

original_import=preset.import_model
original_setup=preset.setup_scene
original_bounds=preset.camera_plane_bounds
original_preflight=preset.preflight_report
PREPARATION={}


def material(name,color,emission=0,alpha=1,metallic=0):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    mat['bullet_role']='glow' if emission>1 else 'base'
    node=next(n for n in mat.node_tree.nodes if n.type=='BSDF_PRINCIPLED')
    node.inputs['Base Color'].default_value=(*color,1)
    node.inputs['Metallic'].default_value=metallic
    node.inputs['Roughness'].default_value=.35
    node.inputs['Emission Color'].default_value=(*color,1)
    node.inputs['Emission Strength'].default_value=emission
    node.inputs['Alpha'].default_value=alpha
    return mat


def curve(name,coords,radii,mat):
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D'
    data.resolution_u=2;data.bevel_depth=1;data.bevel_resolution=2
    line=data.splines.new('POLY');line.points.add(len(coords)-1)
    for p,co,radius in zip(line.points,coords,radii):p.co=(*co,1);p.radius=radius
    obj=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


def points(name,coords,radii,mat):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(coords,[],[])
    attribute=mesh.attributes.new('bullet_radius','FLOAT','POINT')
    attribute.data.foreach_set('value',radii)
    obj=bpy.data.objects.new(name,mesh);bpy.context.scene.collection.objects.link(obj)
    group=bpy.data.node_groups.new(name+'_points','GeometryNodeTree')
    group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
    group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
    nodes=group.nodes;links=group.links
    inp=nodes.new('NodeGroupInput');out=nodes.new('NodeGroupOutput')
    radius=nodes.new('GeometryNodeInputNamedAttribute');radius.data_type='FLOAT';radius.inputs['Name'].default_value='bullet_radius'
    convert=nodes.new('GeometryNodeMeshToPoints');convert.mode='VERTICES'
    assign=nodes.new('GeometryNodeSetMaterial');assign.inputs['Material'].default_value=mat
    links.new(inp.outputs['Geometry'],convert.inputs['Mesh'])
    links.new(radius.outputs['Attribute'],convert.inputs['Radius'])
    links.new(convert.outputs['Points'],assign.inputs['Geometry'])
    links.new(assign.outputs['Geometry'],out.inputs['Geometry'])
    obj.modifiers.new('Native radius particle presentation','NODES').node_group=group
    return obj


def pose_visibility(obj,frame):
    for t,hidden in ((0,True),(frame,False),(frame+1,True)):
        obj.hide_render=hidden;obj.hide_viewport=hidden
        obj.keyframe_insert('hide_render',frame=t);obj.keyframe_insert('hide_viewport',frame=t)


def import_effect(path):
    args=preset.parse_args()
    family=next(f for f in CATALOGUE['families'] if f['key']==args.asset_name)
    lane=CATALOGUE['families'].index(family)
    manifest=json.loads(path.with_suffix('.json').read_text())
    verified=json.loads(path.with_name('independent-verification.json').read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if not verified['passed'] or verified.get('neXus_loaded') is not False:
        raise ValueError('Independent source verification is required')
    if verified['input_sha256']!=sha(path) or verified['manifest_sha256']!=sha(path.with_suffix('.json')):
        raise ValueError('Independent verification does not identify this source')
    source=original_import(path)
    by_name={o.name:o for o in source}
    samples=[]
    for record in manifest['poses']:
        obj=by_name[record['objects'][0]['name']]
        ids=obj.data.attributes['nx_id'].data
        rows=[(list(p.co),p.radius) for p,i in zip(obj.data.points,ids) if i.value%11==lane]
        if len(rows)!=16:raise ValueError('Expected sixteen native particles per lane')
        rows=[([co[0]-lane*4,co[1],co[2]],r) for co,r in rows]
        rows.sort(key=lambda row:-row[0][1]);samples.append(rows)
    for obj in source:bpy.data.objects.remove(obj,do_unlink=True)
    created=[];mapping=[]
    phases=[('flight',i) for i in range(8)]+[('tracer',i) for i in range(6)]
    if family['residue']:phases += [('residue',i) for i in range(12)]
    for frame,(kind,index) in enumerate(phases,1):
        rows=samples[index%len(samples)]
        color=family['color'];opacity=1.0
        if kind=='tracer':opacity=(1-index/6)**.8
        if kind=='residue':opacity=.85*(1-index/12)**1.2
        # A dark, opaque silhouette holds the saturated glow against pale terrain.
        edge_color=[.008+c*.018 for c in color]
        pbr=material(f'{frame}_body',edge_color,alpha=opacity,metallic=0)
        hot=material(f'{frame}_hot',color,emission=2.2,alpha=opacity)
        haze=material(f'{frame}_haze',color,alpha=opacity*.5)
        batch=[]
        if kind!='residue':
            width=max(family['width']*2.8,.055)
            batch.append(curve(f'{frame}_core',[(0,.18,0),(0,.025,0),(0,-.23,0)],
                [0,width,width*.20],pbr))
            batch.append(curve(f'{frame}_hot_tip',[(0,.17,.012),(0,.025,.012),(0,-.20,.012)],
                [0,width*.64,0],hot))
            coords=[co for co,r in rows]
            radii=[max(r*.65,.012) for co,r in rows]
            mode=family['motion']
            if mode in (0,1,2,5,6,8):
                batch.append(curve(f'{frame}_wake_edge',[(0,0,0)]+coords,
                    [width*.7]+[max(r*1.85,.024) for r in radii],pbr))
                batch.append(curve(f'{frame}_wake',[(0,0,0)]+coords,[width*.4]+radii,hot))
            if mode in (2,8):
                branch=[[x*-0.72,y,z+.01] for x,y,z in coords]
                batch.append(curve(f'{frame}_branch_edge',[(0,0,.01)]+branch,
                    [width*.4]+[max(r*1.3,.018) for r in radii],pbr))
                batch.append(curve(f'{frame}_branch',[(0,0,.01)]+branch,[width*.2]+[r*.65 for r in radii],hot))
            if mode in (3,6,7):
                batch.append(curve(f'{frame}_sheath',[(0,0,-.01)]+coords,[width*.8]+[r*2.6 for r in radii],haze))
            if mode==9:
                coords=coords[::3];radii=radii[::3]
            batch.append(points(f'{frame}_grain_edges',coords,[max(r*2.8,.03) for r in radii],pbr))
            batch.append(points(f'{frame}_grains',coords,[max(r*1.7,.02) for r in radii],hot))
        else:
            # A compact local puff: the flight path is never baked into residue.
            spread=.12+.12*index/12
            coords=[(co[0]*2.3, (co[1]+family['length']*.5)*spread, co[2]) for co,r in rows[::2]]
            radii=[r*1.3*(1.0+index/18) for co,r in rows[::2]]
            batch.append(points(f'{frame}_residue',coords,radii,haze if family['motion'] in (3,4,6,7) else hot))
        for obj in batch:
            if obj.type=='MESH':
                assign=next(n for n in obj.modifiers[0].node_group.nodes if n.bl_idname=='GeometryNodeSetMaterial')
                role=assign.inputs['Material'].default_value['bullet_role']
            else:role=obj.data.materials[0]['bullet_role']
            pose_visibility(obj,frame*2-(1 if role=='base' else 0))
        created.extend(batch)
        for role,offset in [('base',1),('glow',0)]:
            mapping.append({'frame':frame*2-offset,'kind':kind,'role':role,'index':index,'source_frame':manifest['source_frames'][index%12]})
    PREPARATION.update(family=family['key'],source_sha256=sha(path),catalogue_sha256=sha(CATALOGUE_PATH),
        mapping=mapping,source_population=16,required_channels=['position','radius','nx_id'],
        native_color_alpha_consumed=False,source_fps=60,quality=args.quality,
        presentation_revision=CATALOGUE.get('presentation_revision','original'),
        sprite_scale=CATALOGUE.get('sprite_scale',.8))
    Path(args.output_dir).mkdir(parents=True,exist_ok=True)
    (Path(args.output_dir)/'presentation.json').write_text(json.dumps(PREPARATION,indent=2)+'\n')
    return created


def centred_bounds(objects,camera):
    bounds=original_bounds(objects,camera)
    if bounds:bounds['extent']=2*max(abs(bounds[k]) for k in ('min_x','max_x','min_y','max_y'))
    return bounds


def preflight(args,selected_passes,imported,scene_record):
    rows=[];scene=bpy.context.scene
    for frame in range(1,args.frames+1):
        scene.frame_set(frame);bpy.context.view_layer.update()
        visible=[o for o in imported if not o.hide_render]
        if not visible:continue  # Explicitly absent residue layer; packed as transparent.
        row=original_preflight(args,selected_passes=selected_passes,imported=visible,scene_record=scene_record)
        rows.append(row)
    scene.frame_set(1)
    # Only the view layers used by selected compositor outputs need rendering.
    tree=preset.compositor_tree(scene)
    pending=[n for n in tree.nodes if n.bl_idname=='CompositorNodeOutputFile' and not n.mute]
    seen=set();layers=set()
    while pending:
        node=pending.pop()
        if node.name in seen:continue
        seen.add(node.name)
        if node.bl_idname=='CompositorNodeRLayers':layers.add(node.layer)
        for socket in node.inputs:pending.extend(link.from_node for link in socket.links)
    for layer in scene.view_layers:layer.use=layer.name in layers
    scene_record['bullet_presentation']=PREPARATION
    scene_record['active_view_layers']=sorted(layers)
    result=max(rows,key=lambda row:row['framing']['minimum_ortho_scale'])
    result['passed']=all(r['passed'] for r in rows);result['checked_poses']=len(rows)
    return result


preset.import_model=import_effect
preset.camera_plane_bounds=centred_bounds
preset.preflight_report=preflight
if __name__=='__main__':preset.main()
