"""Run from Blender MCP, on the main thread with Blender's normal event loop.

The version-pinned NeXus adapter owns cache recording and the resource lease.
Capture its completed frame before advancing; preserve every evaluated component,
public attribute, transform and native VDB in independent, replayable files.
"""
from __future__ import annotations
import hashlib
import json
from pathlib import Path
import shutil
import sys
import traceback
import bpy
import numpy as np

sys.path.insert(0, str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_runtime as nx

SPEC=json.loads(Path(__file__).with_name('timeline.json').read_text())
ACTIVE=None


def recipe(variant):
    prefix=variant.replace('-','_')
    emitter=prefix+'_particles'
    objects=[{'type':'NX_EMITTER','name':emitter,'location':[0,0,.35], 'settings':{
        'ID_NX_EMITTER_BIRTHRATE':360,'ID_NX_EMITTER_SPEED':.9,
        'ID_NX_EMITTER_SHAPE_RECT_W':.35,'ID_NX_EMITTER_SHAPE_RECT_H':.35,
        'ID_NX_EMITTER_FULL_LIFETIME':False,'ID_NX_EMITTER_LIFETIME':90,
        'create_point_cloud':True,'point_cloud_props':'ALL'}}]
    if variant=='black-suture':
        objects += [
            {'type':'NX_GRAVITY','name':prefix+'_gravity'},
            {'type':'PLANE','name':prefix+'_floor','scale':[2,2,2]},
            {'type':'NX_COLLIDER','name':prefix+'_collider','settings':{'collider_objects':[{'obj':{'object':prefix+'_floor'},'ID_NX_COLLIDER_BOUNCE':0.0}]}},
            {'type':'NX_FLUIDS','name':prefix+'_liquid','settings':{'ID_XPFLUIDGPU_SOLVER_CHOICE':'PBD'}},
            {'type':'NX_MESHER','name':prefix+'_surface','settings':{
                'ID_NX_MESHER_GRID_SIZE':.065,'ID_NX_MESHER_SURFACE_SIZE':.11,
                'ID_NX_MESHER_EXPORT_COLOUR':True,'ID_NX_MESHER_EXPORT_VELOCITY':True,
                'mesher_layers':[{'item_type':'ID_NX_MESHER_LAYER_TYPE_EMITTER','obj':{'object':emitter}}]}}]
    else:
        objects += [{'type':'NX_QUESTION','name':prefix+'_script'}]
        if variant=='palimpsest':
            objects += [
                {'type':'UV_SPHERE','name':prefix+'_smoke_source','scale':[.16,.16,.16],'location':[0,0,.25]},
                {'type':'NX_EXPLOSIAFX','name':prefix+'_smoke','settings':{
                    'ID_NX_EXPLOSIAFX_VOXELSIZE':.18,'explosiafx_domain_size':[2,2,2],
                    'explosiafx_render_volume_mode':'LIVE','ID_NX_EXPLOSIAFX_ADAPTIVEBOUNDS_ENABLE':False,
                    'explosiafx_source_objects':[{'obj':{'object':prefix+'_smoke_source'}}]}}]
    return {'name':'Arrival source '+variant,'fps':60,'fps_base':1,'frame_start':1,'frame_end':288,'objects':objects}


def script_source(variant):
    # A fixed 60 Hz scene and particle IDs drive authored opposing streams.
    if variant=='witness-engine':
        return '''float t = doc.time;
float k = float(particle.id);
float side = mod(k, 2.0) < 1.0 ? -1.0 : 1.0;
float a = k * 2.399963 + side * t * 2.1;
float r = mix(3.9, 1.1, smoothstep(0.0, 1.5, t));
r *= 1.0 - smoothstep(3.7, 4.8, t);
particle.position = vec3(cos(a)*r, sin(a)*r*.65, .15 + mod(k*.173+t*.6, 2.5));
particle.velocity = vec3(0.0);
particle.color = mix(vec3(.25,.035,.55), vec3(.75,.68,.46), mod(k,7.0)<1.0 ? 1.0:0.0);
particle.radius = .018;
'''
    return '''float t = doc.time;
float k = float(particle.id);
float phase = t < 1.5 ? -t : t;
float a = k * 2.399963 + phase * 1.4;
float r = (1.2 + mod(k*.071, 2.2)) * (1.0-smoothstep(3.6,4.8,t));
particle.position = vec3(cos(a)*r, sin(a)*r*.75, .1+mod(k*.137-phase*.45,2.4));
particle.velocity = vec3(0.0);
particle.color = vec3(.12,.42,.51);
particle.radius = .016;
'''


def capture_frame(root, frame):
    graph=bpy.context.evaluated_depsgraph_get()
    records=[]
    for obj in bpy.context.scene.objects:
        if obj.type not in {'MESH','CURVES','CURVE','POINTCLOUD','VOLUME'} or obj.name.endswith(('_floor','_smoke_source')):
            continue
        ev=obj.evaluated_get(graph)
        geom=ev.evaluated_geometry()
        if len(geom.instance_references()): raise RuntimeError('Unrealized simulation instance: '+obj.name)
        for kind in ('pointcloud','mesh','curves','volume'):
            data=getattr(geom,kind)
            if data is None: continue
            points=getattr(data,'vertices',getattr(data,'points',()))
            if kind!='volume' and not len(points): continue
            arrays={'matrix':np.array(ev.matrix_world)}
            attrs={}
            for attr in getattr(data,'attributes',[]):
                if attr.name.startswith('.'): continue
                field=next((f for f in ('value','vector','color') if len(attr.data) and hasattr(attr.data[0],f)),None)
                if field:
                    arrays['attr_'+attr.name]=np.asarray([getattr(v,field) for v in attr.data])
                    attrs[attr.name]={'type':attr.data_type,'domain':attr.domain}
            if kind=='volume':
                if not data.grids.load(): raise RuntimeError('VDB grids not ready')
                src=Path(bpy.path.abspath(data.filepath))
                dest=root/f'{frame:04d}-{obj.name}.vdb'; shutil.copy2(src,dest)
                records.append({'object':obj.name,'kind':kind,'file':dest.name,'matrix':list(map(list,ev.matrix_world)),
                    'grids':[g.name for g in data.grids],'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
                continue
            arrays['positions']=np.asarray([getattr(p,'co',getattr(p,'position',None)) for p in points])
            if kind=='mesh':
                arrays['loops']=np.asarray([l.vertex_index for l in data.loops],dtype=np.int32)
                arrays['polygon_sizes']=np.asarray([len(p.vertices) for p in data.polygons],dtype=np.int32)
            if kind=='curves':
                arrays['curve_offsets']=np.asarray([c.first_point_index for c in data.curves]+[len(points)],dtype=np.int32)
            dest=root/f'{frame:04d}-{obj.name}-{kind}.npz'; np.savez_compressed(dest,**arrays)
            records.append({'object':obj.name,'kind':kind,'file':dest.name,'points':len(points),'attributes':attrs,
                            'sha256':hashlib.sha256(dest.read_bytes()).hexdigest()})
    (root/f'{frame:04d}.json').write_text(json.dumps({'frame':frame,'seconds':(frame-1)/60,'components':records},indent=2))


def start(variant, root):
    global ACTIVE
    if ACTIVE: raise RuntimeError('Arrival capture already active')
    root=Path(root).resolve(); root.mkdir(parents=True,exist_ok=False)
    spec=recipe(variant)
    (root/'recipe.json').write_text(json.dumps(spec,indent=2))
    nx.build(spec)
    if variant!='black-suture':
        source=script_source(variant)
        (root/'particles.glsl').write_text(source)
        result=nx.script(variant.replace('-','_')+'_script',source)
        (root/'glsl-diagnostics.json').write_text(json.dumps(result,indent=2))
        if not result.get('applied'): raise RuntimeError(result)
    capture=root/'evaluated'; capture.mkdir()
    (capture/'0001.json').write_text(json.dumps({'frame':1,'seconds':0,'components':[], 'declared_empty':True}))
    original=nx._tick
    ACTIVE={'root':root,'capture':capture,'original':original,'last':0}
    def tick():
        global ACTIVE
        state=nx._ACTIVE
        try:
            delay=original()
            job=state['job'] if state else None
            if nx._ACTIVE is None:
                nx._tick=original
                nx.save_scene(root/'native-source.blend')
                ACTIVE=None
                if job['state']=='complete': replay_capture(root)
                else: (root/'capture-status.json').write_text(json.dumps({'state':'failed','error':job.get('error')}))
            return delay
        except Exception:
            (root/'capture-error.txt').write_text(traceback.format_exc())
            if nx._ACTIVE: nx._finish(nx._ACTIVE,'failed','Independent capture failed')
            nx._tick=original; ACTIVE=None
            return None
    nx._tick=tick
    try:
        return nx.start(root/'cache-job',frames=[1,288],cache=True,cache_settings={
            'ID_NX_CACHE_RECORD_DATA':'ID_NX_CACHE_RECORD_DATA_ALL',
            'ID_NX_CACHE_RECORD_PROP_COLOR':True,'ID_NX_CACHE_RECORD_PROP_RADIUS':True,
            'ID_NX_CACHE_RECORD_PROP_LIFE':True,'ID_NX_CACHE_RECORD_PROP_TIME':True,
            'ID_NX_CACHE_RECORD_PROP_SCALE':True,
            'ID_NX_CACHE_VOXEL_FORMAT':'ID_NX_CACHE_VOXEL_FORMAT_VDB'},timeout=1800)
    except Exception:
        nx._tick=original; ACTIVE=None; raise


def replay_capture(root):
    """The native recorder suppresses render geometry. Export only in playback."""
    global ACTIVE
    if ACTIVE or nx._ACTIVE: raise RuntimeError('Another job is active')
    root=Path(root).resolve(); capture=root/'evaluated'
    capture.mkdir(exist_ok=True)
    lease=nx.ResourceLease(bpy.context.scene)
    ACTIVE={'root':root,'last':0,'phase':'set','lease':lease}
    nx.module('handlers.pipeline').reset_pipeline(bpy.context.scene)
    def tick():
        global ACTIVE
        try:
            frame=ACTIVE['last']+1
            if ACTIVE['phase']=='set':
                bpy.context.scene.frame_set(frame)
                ACTIVE['phase']='capture'
                return .08
            if not nx.module('handlers.pipeline').ensure_pipeline_ready_for_cpu_read(bpy.context.scene,bpy.context): return .08
            bpy.context.view_layer.update()
            capture_frame(capture,frame)
            ACTIVE['last']=frame
            if frame==288:
                (root/'capture-status.json').write_text(json.dumps({'state':'complete','frames':288,'fps':60,
                    'resource_policy':lease.record,'cache':str(root/'cache-job')},indent=2))
                lease.close(); ACTIVE=None; return None
            ACTIVE['phase']='set'
            return .08
        except Exception:
            (root/'capture-error.txt').write_text(traceback.format_exc())
            lease.close(); ACTIVE=None; return None
    bpy.app.timers.register(tick,first_interval=.1)
