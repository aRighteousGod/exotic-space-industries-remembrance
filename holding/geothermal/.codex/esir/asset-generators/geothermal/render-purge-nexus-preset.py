"""Purge-specific complete-pose framing around the shared Factorio preset.

The camera stays centred on the effect's authored origin. A width-only test can
miss an off-centre spray point; inspect signed edges in each visible source pose.
"""
import importlib.util
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy

ROOT=Path(__file__).resolve().parents[4]
renderer=ROOT/'.codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py'
sys.path.insert(0,str(renderer.parent))
spec=importlib.util.spec_from_file_location('purge_nexus_preset',renderer)
preset=importlib.util.module_from_spec(spec);spec.loader.exec_module(preset)
original_bounds=preset.camera_plane_bounds
original_preflight=preset.preflight_report


def isolate_object_render(args,rows,scene_record):
    """Keep the full canvas and ultra profile while omitting unused work."""
    scene=bpy.context.scene
    tree=preset.compositor_tree(scene)
    outputs=[node for node in tree.nodes if node.bl_idname=='CompositorNodeOutputFile' and not node.mute]
    if len(outputs)!=1 or outputs[0].label!='Object':
        raise ValueError('Object-only purge rendering requires its qualified compositor output')
    pending=list(outputs);visited=set();layers=set()
    while pending:
        node=pending.pop()
        if node.name in visited:continue
        visited.add(node.name)
        if node.bl_idname=='CompositorNodeGroup':
            raise ValueError('Nested compositor dependencies require separate qualification')
        if node.bl_idname=='CompositorNodeRLayers':
            if node.scene not in (None,scene):
                raise ValueError('Object output references another scene')
            layers.add(node.layer)
        for socket in node.inputs:
            pending.extend(link.from_node for link in socket.links)
    if layers!={'Object'}:
        raise ValueError('Object output has an unexpected view-layer dependency')
    for layer in scene.view_layers:
        layer.use=layer.name in layers

    # The region covers every production pose, including point radii. One world
    # unit adds64 delivered pixels around the geometry for filtering/denoising.
    margin=1.0
    width,height=scene.render.resolution_x,scene.render.resolution_y
    plane=[row['camera_plane'] for row in rows]
    bounds=[math.floor((.5+(min(row['min_x'] for row in plane)-margin)/args.ortho_scale)*width),
            math.floor((.5+(min(row['min_y'] for row in plane)-margin)/args.ortho_scale)*height),
            math.ceil((.5+(max(row['max_x'] for row in plane)+margin)/args.ortho_scale)*width),
            math.ceil((.5+(max(row['max_y'] for row in plane)+margin)/args.ortho_scale)*height)]
    bounds=[max(0,bounds[0]),max(0,bounds[1]),min(width,bounds[2]),min(height,bounds[3])]
    scene.render.use_border=True
    scene.render.use_crop_to_border=False
    scene.render.border_min_x=bounds[0]/width
    scene.render.border_min_y=bounds[1]/height
    scene.render.border_max_x=bounds[2]/width
    scene.render.border_max_y=bounds[3]/height
    actual_margin=min(min(row['min_x'] for row in plane)-(bounds[0]/width-.5)*args.ortho_scale,
        min(row['min_y'] for row in plane)-(bounds[1]/height-.5)*args.ortho_scale,
        (bounds[2]/width-.5)*args.ortho_scale-max(row['max_x'] for row in plane),
        (bounds[3]/height-.5)*args.ortho_scale-max(row['max_y'] for row in plane))
    record={'pixel_bounds_bottom_left':bounds,'internal_size':[width,height],
        'requested_margin_world_units':margin,'minimum_margin_world_units':actual_margin,
        'common_all_pose_bounds':True,'crop_to_border':False,
        'object_output_ancestry':sorted(visited),
        'view_layers':[{'name':layer.name,'use':layer.use} for layer in scene.view_layers]}
    scene_record['purge_object_render']=record
    (Path(args.output_dir)/'purge-object-render.json').write_text(json.dumps(record,indent=2)+'\n')


def centred_bounds(objects,camera):
    bounds=original_bounds(objects,camera)
    if bounds:
        bounds['extent']=2*max(abs(bounds[key]) for key in ('min_x','max_x','min_y','max_y'))
    return bounds


def preflight(args,selected_passes,imported,scene_record):
    source=Path(args.input).with_suffix('.json')
    preparation=json.loads(source.read_text())
    verification=json.loads(source.with_name(source.stem+'-verification.json').read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if not verification['passed'] or verification.get('neXus_loaded') is not False or verification['manifest_sha256']!=sha(source) or verification['input_sha256']!=sha(Path(args.input)):
        raise ValueError('Pose visibility requires exact clean verification')
    poses=preparation['poses']
    if [row['pose'] for row in poses]!=list(range(1,args.frames+1)) or any(type(row['pose']) is not int for row in poses):
        raise ValueError('Malformed pose mapping')
    empty=set(preparation.get('presentation_preparation',{}).get('declared_transparent_poses',[]))
    if any(type(pose) is not int or not 1<=pose<=args.frames for pose in empty):
        raise ValueError('Malformed transparent pose declaration')
    empty.update(row['pose'] for row in poses if row.get('declared_empty') is True)
    scene=bpy.context.scene;frame,subframe=scene.frame_current,scene.frame_subframe
    rows=[]
    try:
        for pose in range(1,args.frames+1):
            if pose in empty:continue
            scene.frame_set(pose);bpy.context.view_layer.update()
            declaration=poses[pose-1]
            names={obj['name'] for obj in declaration['objects']}
            zero=set()
            for name,entry in declaration.get('component_visibility',{}).items():
                maximum=entry['maximum']
                if name not in names or type(maximum) not in (int,float) or not math.isfinite(maximum) or maximum<0:
                    raise ValueError('Malformed component visibility')
                if maximum==0:zero.add(name)
            visible=[obj for obj in imported if obj.name in names-zero and not obj.hide_render]
            row=original_preflight(args,selected_passes=selected_passes,imported=visible,scene_record=scene_record)
            row['pose']=pose;row['excluded_zero_visibility']=sorted(zero);rows.append(row)
    finally:
        scene.frame_set(frame,subframe=subframe);bpy.context.view_layer.update()
    if not rows:raise ValueError('No visible purge pose to check')
    result=max(rows,key=lambda row:row['framing']['minimum_ortho_scale']).copy()
    result['passed']=all(row['passed'] for row in rows)
    result['framing_checked_poses']=args.frames
    result['declared_transparent_poses']=sorted(empty)
    result['pose_framing']=[{'pose':row['pose'],'excluded_zero_visibility':row['excluded_zero_visibility'],**row['framing']} for row in rows]
    output=Path(args.output_dir)/'purge-framing.json'
    output.write_text(json.dumps(result,indent=2)+'\n')
    if not result['passed'] and not args.auto_ortho_scale:
        raise ValueError('Purge pose framing failed before rendering; inspect '+str(output))
    if result['passed'] and selected_passes==['object']:
        isolate_object_render(args,result['pose_framing'],scene_record)
    return result


preset.camera_plane_bounds=centred_bounds
preset.preflight_report=preflight
preset.main()
