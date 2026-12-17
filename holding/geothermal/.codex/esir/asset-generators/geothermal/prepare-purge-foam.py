"""Deterministic foam lobes; native streams own travel and shot timing."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import random
import sys
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
args.output.mkdir(parents=True,exist_ok=True)


def material(name,color,opacity):
    mat=bpy.data.materials.new(name);mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    shader=nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*color,1)
    shader.inputs['Roughness'].default_value=.62
    shader.inputs['Specular IOR Level'].default_value=.25
    transparent=nodes.new('ShaderNodeBsdfTransparent')
    mix=nodes.new('ShaderNodeMixShader');mix.inputs[0].default_value=opacity
    links.new(transparent.outputs[0],mix.inputs[1]);links.new(shader.outputs[0],mix.inputs[2])
    links.new(mix.outputs[0],nodes.get('Material Output').inputs[0])
    return mat,mix.inputs[0]


def sphere(name,mat):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1)
    obj=bpy.context.object;obj.name='geo_'+name;obj.data.materials.append(mat)
    for polygon in obj.data.polygons:polygon.use_smooth=True
    return obj


for family in ('spine','particle','splash'):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    rng=random.Random(741926)
    core,core_alpha=material('Pale foam',(.77,.88,.87),.9)
    edge,edge_alpha=material('Translucent foam edge',(.55,.79,.82),.38)
    lobes=[]
    count=28 if family=='spine' else 38 if family=='particle' else 64
    clusters=[(rng.random()*math.tau,rng.random()**.8) for _ in range(16)]
    clusters[:3]=[(.3,.04),(2.7,.15),(4.6,.23)]
    for i in range(count):
        angle,radius=clusters[i//4] if family!='spine' else (rng.random()*math.tau,rng.random()**.65)
        if family!='spine':angle+=rng.uniform(-.09,.09);radius=max(.02,min(1,radius+rng.uniform(-.045,.045)))
        phase=rng.random()*math.tau;size=rng.uniform(.07,.15)
        obj=sphere(f'{family}_{i:02d}',core if i%3 else edge)
        if family!='spine':obj.driver_add('hide_render').driver.expression='frame == 32'+(' or frame == 1' if family=='splash' else '')
        obj.rotation_euler.z=phase
        lobes.append((obj,angle,radius,phase,size))
    for frame in range(1,33):
        t=(frame-1)/31
        if family=='spine':life=1;phase_t=(frame-1)/32
        elif family=='particle':
            # First three poses form the native loop; the remaining poses are
            # the existing stream's exit tail, not a new projectile lifetime.
            phase_t=((frame-1)%3)/3 if frame<=3 else 0
            life=max(0,1-max(0,frame-4)/28)
        else:life=math.sin(math.pi*t)**.55;phase_t=t
        fade=1 if family=='spine' or family=='particle' and frame<=4 else life**1.25
        for socket,opacity in ((core_alpha,.9),(edge_alpha,.38)):
            socket.default_value=opacity*fade;socket.keyframe_insert('default_value',frame=frame)
        for i,(obj,angle,radius,phase,size) in enumerate(lobes):
            pulse=1+.12*math.sin(math.tau*phase_t+phase)
            if family=='spine':
                x=-.65+1.3*i/(count-1)
                y=.15*math.sin(phase+math.tau*phase_t)
                z=.10+.07*math.cos(phase+math.tau*phase_t)
                scale=(size*1.8,size*pulse,size*.8)
            elif family=='particle':
                spread=.08+.65*radius+.25*(1-life)
                x=math.cos(angle)*spread;y=math.sin(angle)*spread
                z=.12+.2*radius*life
                scale=(size*1.6*pulse,size*1.3*pulse,size*life)
            else:
                # Gaps between radial clusters retain the protected machine's
                # silhouette. Y precompensation matches the native tile plane.
                spread=(.08+1.95*radius)*min(1,t*4)
                x=math.cos(angle)*spread;y=math.sin(angle)*spread*math.sqrt(2)
                z=.025+.30*math.sin(math.pi*min(1,t*2))*radius
                scale=(size*(1.3+.8*t),size*(1+.5*t)*math.sqrt(2),size*.8*life)
            obj.location=(x,y,z);obj.scale=tuple(max(.001,v) for v in scale)
            obj.keyframe_insert('location',frame=frame);obj.keyframe_insert('scale',frame=frame)
    scene=bpy.context.scene;scene.frame_start=1;scene.frame_end=32;scene.frame_set(1)
    path=args.output/(family+'.blend');bpy.ops.wm.save_as_mainfile(filepath=str(path.resolve()))
    path.with_suffix('.json').write_text(json.dumps({'family':family,'frames':32,'seed':741926,
        'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'parts':[obj.name for obj,*_ in lobes],'role':'fluid fragments; detached lobes intentional',
        'shadow':'review evidence only','emission':False,'native_loop_frames':3 if family=='particle' else None,
        'empty_frames':[1,32] if family=='splash' else [32] if family=='particle' else []},indent=2)+'\n')
