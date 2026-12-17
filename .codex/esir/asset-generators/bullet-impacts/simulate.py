"""Small native NeXus impact source. Run start/finish through live Blender MCP.

Twenty-two lanes cover eleven families and two recorded variations. Native GLSL
authors bounded motion from time/slot; this is not a claim of fluid simulation.
Point positions, radii, IDs, RGB, velocity and life retain native witnesses.
"""
from pathlib import Path
import json
import sys
import bpy

sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_runtime as nx
import nexus_transfer

HERE = Path(__file__).resolve().parent
EMITTER = 'BulletImpactFull_Particles'
FRAMES = list(range(10, 34))
WITNESSES = [10, 18, 26, 33]


def shader():
    return '''float lane=mod(float(particle.id),22.0);
float slot=mod(floor(float(particle.id)/22.0),8.0);
float family=floor(lane/2.0);
float variation=mod(lane,2.0);
float seed=variation<0.5 ? 17041.0 : 29173.0;
float hash=fract(sin((slot+1.0)*12.9898+seed*0.017)*43758.5453);
float t=clamp((doc.time*60.0-9.0)/23.0,0.0,1.0);
float angle=slot*2.39996323+variation*0.83+(hash-0.5)*0.35;
float r=0.0; float z=0.0; float radius=0.0;
vec3 color=vec3(1.0,0.59,0.15);
if(family<0.5){
 r=0.025+(0.31+0.08*hash)*t/(0.45+0.8*t);
 z=max(0.008,0.018+(0.32+hash*0.12)*t-0.65*t*t);
 radius=0.024+0.012*hash;
} else if(family<1.5){
 r=0.025+(0.32+0.08*hash)*sin(min(t*1.6,1.5707963));
 z=max(0.006,0.025+(0.32+hash*0.1)*t-0.9*t*t);
 radius=(0.028+0.010*hash)*(1.0+0.22*t);
 color=vec3(0.68,1.0,0.16);
} else if(family<2.5){
 r=(0.31+0.075*hash)*pow(1.0-t,0.8);
 if(t>0.30 && t<0.48) angle+=(mod(slot,2.0)*2.0-1.0)*0.11;
 z=0.015+0.025*sin(t*3.14159265);
 radius=(0.025+0.009*hash)*(1.0-0.30*t);
 color=vec3(0.70,0.19,0.95);
} else if(family<3.5){
 r=0.025+(0.34+0.08*hash)*(1.0-exp(-5.0*t));
 z=max(0.008,0.024+0.25*t-0.9*t*t);
 radius=0.024+0.008*hash; color=vec3(1.0,0.51,0.18);
} else if(family<4.5){
 r=0.025+(0.32+0.06*hash)*t/(0.4+0.8*t);
 z=max(0.008,0.025+0.24*t-0.7*t*t);
 radius=0.037+0.010*hash; color=vec3(0.58,1.0,0.28);
} else if(family<5.5){
 angle=floor(slot/2.0)*1.5707963+variation*0.5+(mod(slot,2.0)*2.0-1.0)*0.18;
 r=0.03+(0.29+0.04*hash)*sin(t*1.5);
 z=0.018+0.025*sin(t*3.14159265);
 radius=0.030+0.006*hash; color=vec3(0.24,0.96,1.0);
} else if(family<6.5){
 r=0.03+(0.30+0.06*hash)*(1.0-pow(1.0-t,2.0));
 z=max(0.008,0.02+0.25*t-0.9*t*t);
 radius=0.041+0.009*hash; color=vec3(0.69,0.91,1.0);
} else if(family<7.5){
 r=0.025+(0.30+0.05*hash)*(1.0-exp(-4.0*t));
 z=0.03+0.16*sin(t*3.14159265);
 radius=0.026+0.008*hash; color=vec3(1.0,0.79,0.31);
} else if(family<8.5){
 r=0.025+(0.29+0.04*hash)*sqrt(t);
 z=0.02+0.035*t;
 radius=0.035+0.008*hash; color=vec3(0.36,1.0,0.72);
} else if(family<9.5){
 r=(0.14+0.08*hash)*(0.6+0.4*sin(t*3.14159265));
 z=0.018;
 radius=0.020+0.003*hash; color=vec3(0.45,0.65,1.0);
} else {
 r=0.02+(0.29+0.07*hash)*min(1.0,t*3.0);
 z=0.018;
 radius=0.017+0.005*hash; color=vec3(0.81,0.95,1.0);
}
particle.position=vec3(lane*4.0+r*cos(angle),r*sin(angle),z);
particle.velocity=vec3(0.0);
particle.color=color;
particle.radius=radius;
'''


def start(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    original = bpy.context.scene.name
    spec = {'name': 'ESIR bullet impact full source', 'fps': 60, 'frame_end': 33,
        'objects': [{'name': EMITTER, 'type': 'NX_EMITTER', 'settings': {
            'ID_NX_EMITTER_BIRTHRATE': 1320, 'ID_NX_EMITTER_SPEED': 0.0,
            'ID_NX_EMITTER_SHAPE_RECT_W': 0.002, 'ID_NX_EMITTER_SHAPE_RECT_H': 0.002,
            'ID_NX_EMITTER_FULL_LIFETIME': False, 'ID_NX_EMITTER_LIFETIME': 8,
            'create_point_cloud': True, 'point_cloud_props': 'ALL'}},
            {'name': 'BulletImpactFull_Motion', 'type': 'NX_QUESTION'}]}
    nx.build(spec)
    result = nx.script('BulletImpactFull_Motion', shader())
    (root/'recipe.json').write_text(json.dumps(spec, indent=2)+'\n')
    (root/'motion.glsl').write_text(shader())
    (root/'session.json').write_text(json.dumps({'original_scene': original, 'script': result,
        'source_frames': FRAMES, 'witness_frames': WITNESSES}, default=str, indent=2)+'\n')
    return nx.start(str(root/'cache'), cache=True,
        cache_settings={'ID_NX_CACHE_RECORD_DATA': 'ID_NX_CACHE_RECORD_DATA_ALL'},
        witness={'objects': [EMITTER], 'frames': WITNESSES}, timeout=300)


def finish(root):
    root = Path(root).resolve()
    status = nx.status(str(root/'cache'))
    if status['state'] != 'complete':
        raise RuntimeError('Native cache incomplete: '+str(status))
    if not (root/'native-source.blend').exists():
        nx.save_scene(str(root/'native-source.blend'))
    names = []
    bpy.context.scene.frame_set(FRAMES[0])
    graph = bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type not in {'MESH', 'CURVES', 'CURVE', 'POINTCLOUD', 'VOLUME'}:
            continue
        geometry = obj.evaluated_get(graph).evaluated_geometry()
        if geometry.pointcloud is not None and len(geometry.pointcloud.points):
            names.append(obj.name)
    if len(names) != 1:
        raise RuntimeError('Expected one nonempty point publisher: '+str(names))
    result = nexus_transfer.freeze(str(root/'independent.blend'), FRAMES, names,
        required_attributes=['nx_id', 'nx_color', 'nx_velocity', 'nx_life'])
    original = json.loads((root/'session.json').read_text())['original_scene']
    bpy.context.window.scene = bpy.data.scenes[original]
    return result
