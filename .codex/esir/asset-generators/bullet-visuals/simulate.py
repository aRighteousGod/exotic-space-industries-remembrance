"""Deterministic NeXus source; run start(root) and finish(root) through live Blender MCP.

Eleven interleaved emitter lanes carry independently authored native GLSL motion.
The sixteen-particle steady population per lane repeats every eight frames. The
renderer retains the particle source and adds the stationary projectile core and
family-specific connecting curves as explicitly recorded presentation geometry.
"""
from pathlib import Path
import json
import math
import sys
import bpy

sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_runtime as nx
import nexus_transfer

CATALOGUE = json.loads(Path(__file__).with_name('catalogue.json').read_text())
EMITTER = 'BulletVisuals_Particles'


def shader():
    rows = []
    for i, family in enumerate(CATALOGUE['families']):
        color = ','.join(str(x) for x in family['color'])
        rows.append(f"if (lane == {i}.0) {{ color=vec3({color}); width={family['width']}; length={family['length']}; mode={family['motion']}.0; }}")
    return '''float lane = mod(float(particle.id), 11.0);
float slot = mod(floor(float(particle.id)/11.0), 16.0);
float phase = doc.time * 60.0 / 8.0;
float u = fract(slot/16.0 + phase);
float a = 6.28318530718*(u+phase);
vec3 color = vec3(1.0);
float width=0.02; float length=1.0; float mode=0.0;
''' + '\n'.join(rows) + '''
float x = 0.0;
float z = 0.0;
if (mode == 1.0) x=sin(a*3.0)*0.025*u;
if (mode == 2.0) x=sin(a*2.0)*0.075*u;
if (mode == 3.0) { x=sin(a*2.0+slot)*0.11*u; z=cos(a)*0.02; }
if (mode == 4.0) x=sin(slot*2.399963+phase*6.28318530718)*0.07*u;
if (mode == 5.0) x=sin(a*3.0)*0.075*u*(1.0-u);
if (mode == 6.0) { x=sin(a)*0.09*u; z=cos(a)*0.035*u; }
if (mode == 7.0) x=sin(slot*1.618+phase*6.28318530718)*0.045*u;
if (mode == 8.0) x=(fract(slot*0.618+phase)*2.0-1.0)*0.13*u;
if (mode == 9.0) x=sin(a*2.0)*0.018*u;
particle.position=vec3(lane*4.0+x, -u*length, z);
particle.velocity=vec3(0.0);
particle.color=color;
particle.radius=width*(0.25+0.75*(1.0-u));
'''


def start(root):
    root = Path(root).resolve()
    root.mkdir(parents=True, exist_ok=True)
    original = bpy.context.scene.name
    spec = {'name':'ESIR bullet visuals source','fps':60,'frame_end':30,'objects':[
        {'name':EMITTER,'type':'NX_EMITTER','settings':{
            'ID_NX_EMITTER_BIRTHRATE':660,'ID_NX_EMITTER_SPEED':0.0,
            'ID_NX_EMITTER_SHAPE_RECT_W':0.002,'ID_NX_EMITTER_SHAPE_RECT_H':0.002,
            'ID_NX_EMITTER_FULL_LIFETIME':False,'ID_NX_EMITTER_LIFETIME':16,
            'create_point_cloud':True,'point_cloud_props':'ALL'}},
        {'name':'BulletVisuals_Motion','type':'NX_QUESTION'}]}
    nx.build(spec)
    result = nx.script('BulletVisuals_Motion',shader())
    (root/'recipe.json').write_text(json.dumps(spec,indent=2)+'\n')
    (root/'motion.glsl').write_text(shader())
    (root/'session.json').write_text(json.dumps({'original_scene':original,'script':result},default=str,indent=2)+'\n')
    return nx.start(str(root/'cache'),cache=True,
        cache_settings={'ID_NX_CACHE_RECORD_DATA':'ID_NX_CACHE_RECORD_DATA_ALL'},
        witness={'objects':[EMITTER],'frames':[18,22,26]},timeout=300)


def finish(root):
    root = Path(root).resolve()
    status = nx.status(str(root/'cache'))
    if status['state'] != 'complete':
        raise RuntimeError('Native cache is not complete: '+str(status))
    if not (root/'native-source.blend').exists():
        nx.save_scene(str(root/'native-source.blend'))
    # The point publisher is a generated object; locate it by nonempty evaluated
    # point geometry instead of assuming the source object's Blender type.
    names=[]
    bpy.context.scene.frame_set(18)
    graph=bpy.context.evaluated_depsgraph_get()
    for obj in bpy.context.scene.objects:
        if obj.type not in {'MESH','CURVES','CURVE','POINTCLOUD','VOLUME'}:
            continue
        geometry=obj.evaluated_get(graph).evaluated_geometry()
        if geometry.pointcloud is not None and len(geometry.pointcloud.points):
            names.append(obj.name)
    if len(names)!=1:
        raise RuntimeError('Expected one nonempty point publisher, got '+str(names))
    result=nexus_transfer.freeze(str(root/'independent.blend'),list(range(18,30)),names,
        required_attributes=['nx_id','nx_color','nx_velocity','nx_life'])
    original=json.loads((root/'session.json').read_text())['original_scene']
    bpy.context.window.scene=bpy.data.scenes[original]
    return result
