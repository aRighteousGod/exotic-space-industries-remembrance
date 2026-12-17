"""Prepare verified FLIP meshes for native stream coordinates and phase timing.

Simulation/cache fidelity is checked before this explicitly declared art pass.
Native travel remains authoritative. Only the steady spine receives a periodic
surface deformation; the packet and impact use ordered solver poses.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import bpy
from mathutils import Matrix, Vector

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--spine', type=Path, required=True)
parser.add_argument('--particle', type=Path, required=True)
parser.add_argument('--splash', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--families', default='spine,particle,splash')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
for key in ('spine','particle','splash','output'):
    setattr(args, key, getattr(args, key).resolve())
assert not args.output.exists(), 'Use a new preparation revision'
args.output.mkdir(parents=True)
families=args.families.split(',')
assert families and len(set(families))==len(families) and set(families)<={'spine','particle','splash'}
digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()


def appearance(source, frame, family):
    """Pale rough foam with fine relief; no discrete authored bubble geometry."""
    mat = source.copy()
    mat.name = f'{family}_{frame}_{source.name}'
    nodes, links = mat.node_tree.nodes, mat.node_tree.links
    shader = nodes.get('Principled BSDF')
    body = 'body' in source.name
    shader.inputs['Base Color'].default_value = ((.85,.92,.90,1) if body else (.94,.98,.97,1)) if family!='splash' else ((.72,.79,.77,1) if body else (.91,.95,.92,1))
    shader.inputs['Roughness'].default_value = .8
    shader.inputs['Specular IOR Level'].default_value = .25
    noise = nodes.new('ShaderNodeTexNoise')
    noise.inputs['Scale'].default_value = 34
    noise.inputs['Detail'].default_value = 2
    bump = nodes.new('ShaderNodeBump')
    bump.inputs['Strength'].default_value = .18
    bump.inputs['Distance'].default_value = .018
    links.new(noise.outputs['Fac'], bump.inputs['Height'])
    links.new(bump.outputs['Normal'], shader.inputs['Normal'])
    mix = next((node for node in nodes if node.type == 'MIX_SHADER'), None)
    if mix is None:
        clear = nodes.new('ShaderNodeBsdfTransparent')
        mix = nodes.new('ShaderNodeMixShader')
        links.new(clear.outputs[0], mix.inputs[1])
        links.new(shader.outputs[0], mix.inputs[2])
        links.new(mix.outputs[0], nodes.get('Material Output').inputs['Surface'])
    coverage = (.88 if body else .72) if family!='splash' else (.62 if body else .56)
    fade = 1
    if family == 'particle':
        fade = 1 if frame <= 8 else max(0, (32-frame)/24)**.75
    elif family == 'splash':
        fade = min(1,max(0,(frame-1)/5))*(1 if frame <= 19 else max(0, (32-frame)/13)**1.25)
    # Broad connected density variation gives pale body detail without another
    # uniformly opaque strip. Fine pore relief remains a separate shader input.
    coordinates = nodes.new('ShaderNodeTexCoord')
    density = nodes.new('ShaderNodeTexNoise')
    density.noise_dimensions = '4D'
    density.inputs['Scale'].default_value = 5
    density.inputs['Detail'].default_value = 2
    mapping = nodes.new('ShaderNodeVectorMath');mapping.operation='ADD'
    phase = math.tau*(frame-1)/32 if family=='spine' else frame*.12
    mapping.inputs[1].default_value = (.25*math.sin(phase),0,0)
    density.inputs['W'].default_value = .25*math.cos(phase)
    links.new(coordinates.outputs['Generated'],mapping.inputs[0])
    links.new(mapping.outputs[0],density.inputs['Vector'])
    ramp = nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.interpolation='EASE'
    ramp.color_ramp.elements[0].position=.30
    ramp.color_ramp.elements[0].color=(.38,.38,.38,1) if family!='splash' else (.035,.035,.035,1)
    ramp.color_ramp.elements[1].position=.68
    ramp.color_ramp.elements[1].color=(1,1,1,1)
    links.new(density.outputs['Fac'],ramp.inputs[0])
    opacity = nodes.new('ShaderNodeMath');opacity.operation='MULTIPLY'
    opacity.inputs[1].default_value=coverage*fade
    links.new(ramp.outputs['Color'],opacity.inputs[0])
    links.new(opacity.outputs[0],mix.inputs[0])
    if family != 'splash':
        # Taper the sprite ends rather than exposing a hard repeated packet seam.
        separate = nodes.new('ShaderNodeSeparateXYZ')
        links.new(coordinates.outputs['Generated'],separate.inputs[0])
        multiply = nodes.new('ShaderNodeMath');multiply.operation='MULTIPLY';multiply.inputs[1].default_value=math.pi
        links.new(separate.outputs['X'],multiply.inputs[0])
        sine = nodes.new('ShaderNodeMath');sine.operation='SINE';links.new(multiply.outputs[0],sine.inputs[0])
        alpha = nodes.new('ShaderNodeMath');alpha.operation='MULTIPLY'
        links.new(sine.outputs[0],alpha.inputs[0]);links.new(opacity.outputs[0],alpha.inputs[1])
        links.new(alpha.outputs[0],mix.inputs[0])
    return mat


for family in families:
    source_path = getattr(args, family).resolve()
    source_record = json.loads(source_path.with_suffix('.json').read_text())
    assert source_record['package_type'] != 'demo', 'Demo sources cannot enter production preparation'
    assert source_record['output_sha256'] == digest(source_path)
    verification = json.loads(source_path.with_name('verified.json').read_text())
    assert verification['passed'], 'Transfer needs a completed independent reload'
    assert verification['input_sha256'] == digest(source_path)
    assert verification['manifest_sha256'] == digest(source_path.with_suffix('.json'))
    bpy.ops.wm.open_mainfile(filepath=str(source_path), use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    original = bpy.context.scene
    scene = bpy.data.scenes.new(f'Purge {family} presentation')
    scene.frame_start, scene.frame_end, scene.render.fps = 1, 32, 60
    source_poses = source_record['poses']
    if family == 'splash':
        # Native impact starts on the ground. Retain the connected solver film
        # and explicitly collapse it after full spread, before the drain cuts it.
        source_poses = [min(source_record['poses'],key=lambda pose:abs(pose['simulation_frame']-
            (16+min(1,max(0,(frame-2)/16))*10))) for frame in range(1,33)]
    bounds = [item['world_bounds'] for pose in source_poses
              for item in pose['objects'] if item['world_bounds']]
    low = Vector([min(box[0][axis] for box in bounds) for axis in range(3)])
    high = Vector([max(box[1][axis] for box in bounds) for axis in range(3)])
    centre = (low+high)/2
    empty = [1, 32] if family == 'splash' else [32] if family == 'particle' else []
    records = []
    # Fixed scaling across poses preserves spreading, collapse and packet loss.
    if family == 'splash':
        shape_y = (high.x-low.x)/(high.y-low.y)
        selected_names={item['name'] for pose in source_poses for item in pose['objects']}
        radius = max(math.hypot(p.x-centre.x, (p.y-centre.y)*shape_y)
                     for obj in original.objects if obj.name in selected_names
                     for p in (obj.matrix_world @ vertex.co for vertex in obj.data.vertices))
        scale = 2.30/radius
    elif family == 'particle':
        # Native travel replaces solver translation. Size against packet extent,
        # not the distance it travelled across the offline domain.
        spans=[]
        for pose in source_poses:
            boxes=[item['world_bounds'] for item in pose['objects'] if item['world_bounds']]
            if boxes:
                spans.append(max(box[1][0] for box in boxes)-min(box[0][0] for box in boxes))
        scale = 1.25/max(spans)
    else:
        scale = 2.1/(high.x-low.x)
    spine_profile = None
    if family == 'spine':
        # Keep the solver's local surface/whitewater detail, but remove most of
        # the oscillating emitter's centreline. Repeating that entire lateral
        # excursion in each native segment looked like a corrugated ribbon.
        bins=[[] for _ in range(64)]
        surface_objects=[bpy.data.objects[item['name']] for item in source_poses[0]['objects']
                         if bpy.data.objects[item['name']]['presentation_role']=='surface']
        for source in surface_objects:
            for vertex in source.data.vertices:
                p=source.matrix_world@vertex.co
                index=min(63,max(0,int((p.x-low.x)/(high.x-low.x)*64)))
                bins[index].append(p)
        spine_profile=[]
        for index in range(64):
            points=[p for values in bins[max(0,index-2):min(64,index+3)] for p in values]
            spine_profile.append(Vector((0,sum(p.y for p in points)/len(points),
                                         sum(p.z for p in points)/len(points))) if points else centre.copy())
    for frame in range(1, 33):
        pose = source_poses[0 if family == 'spine' else frame-1]
        pose_objects = [bpy.data.objects[item['name']] for item in pose['objects']]
        points = [obj.matrix_world @ vertex.co for obj in pose_objects for vertex in obj.data.vertices]
        packet_centre = Vector(((min(p.x for p in points)+max(p.x for p in points))/2,
                                centre.y, centre.z)) if points else centre
        row = {'frame': frame, 'simulation_frame': pose['simulation_frame'], 'components': []}
        for source in pose_objects:
            obj = source.copy()
            obj.data = source.data.copy()
            obj.name = f'geo_{family}_{frame:02d}_{source["presentation_role"]}'
            obj.animation_data_clear()
            scene.collection.objects.link(obj)
            for vertex in obj.data.vertices:
                p = source.matrix_world @ vertex.co
                if family == 'splash':
                    onset = .25+.75*min(1,max(0,(frame-2)/6))
                    collapse = 1 if frame<=19 else max(.04,(32-frame)/13)
                    p = Vector(((p.x-centre.x)*scale*onset,
                                (p.y-centre.y)*scale*shape_y*math.sqrt(2)*onset,
                                max(0, p.z)*scale*.35*collapse+.015))
                else:
                    if spine_profile:
                        coordinate=min(63,max(0,(p.x-low.x)/(high.x-low.x)*63))
                        index=int(coordinate);fraction=coordinate-index
                        midpoint=spine_profile[index].lerp(spine_profile[min(63,index+1)],fraction)
                        p.y -= .85*(midpoint.y-centre.y)
                        p.z -= .70*(midpoint.z-centre.z)
                    p = (p-(centre if family == 'spine' else packet_centre))*scale
                    p.y *= 1.45 if family=='spine' else 2.2
                    if family == 'spine':
                        phase = math.tau*((frame-1)/32-p.x/1.05)
                        p.y += .012*math.sin(phase)
                        p.z += .008*math.cos(phase)
                    elif frame <= 3:
                        p.y += .008*math.sin(math.tau*((frame-1)/3-p.x))
                    p.z += .12
                vertex.co = p
            obj.matrix_world = Matrix.Identity(4)
            mats = [appearance(mat, frame, family) for mat in obj.data.materials]
            obj.data.materials.clear()
            for mat in mats:
                obj.data.materials.append(mat)
            for pose_number in range(1, 33):
                obj.hide_render = frame in empty or pose_number != frame
                obj.keyframe_insert('hide_render', frame=pose_number)
            obj.data.update()
            row['components'].append({'name': obj.name, 'role': source['presentation_role'],
                'vertices': len(obj.data.vertices), 'polygons': len(obj.data.polygons),
                'expected_visibility': 'not-present' if frame in empty or not obj.data.vertices else 'visible'})
        records.append(row)
    bpy.context.window.scene = scene
    scene.frame_set(1)
    bpy.context.view_layer.update()
    output = args.output/(family+'.blend')
    bpy.data.libraries.write(str(output), {scene}, path_remap='RELATIVE')
    record = {'family': family, 'frames': 32, 'empty_frames': empty,
        'generator_sha256': digest(Path(__file__)), 'source': str(source_path),
        'source_sha256': digest(source_path), 'source_manifest_sha256': digest(source_path.with_suffix('.json')),
        'transfer_receipt_sha256': digest(source_path.with_name('verified.json')),
        'output_sha256': digest(output), 'native_loop_frames': 3 if family == 'particle' else None,
        'shadow': 'review evidence only', 'scale': scale, 'source_centre': list(centre),
        'appearance': 'dense ceramic-white connected core with cyan recesses and translucent edges' if family!='splash' else 'retained shallow connected impact and collapse',
        'centreline_correction': {'y':.85,'z':.70,'bins':64} if family=='spine' else None,
        'motion': 'periodic coherent deformation of steady solver segment' if family=='spine' else
            'grounded solver spread followed by explicit connected film collapse and fade' if family=='splash' else
            'ordered solver packet poses; native travel remains authoritative',
        'loop_period': 32 if family=='spine' else 3 if family=='particle' else None,
        'splash_max_ground_radius_tiles': 2.30 if family=='splash' else None,
        'poses': records, 'appearance_verdict': 'unverified'}
    output.with_suffix('.json').write_text(json.dumps(record, indent=2)+'\n')
    print(json.dumps({'family': family, 'output': str(output), 'scale': scale}), flush=True)
