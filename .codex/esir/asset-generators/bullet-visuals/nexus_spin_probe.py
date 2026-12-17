"""Bounded original-bake rotation diagnostics; no render or shipping selection."""
from pathlib import Path
import hashlib
import json
import traceback

import bpy
import numpy as np
import nexus_runtime as nx
import nexus_snapshot as snapshot
import nexus_witness

ACTIVE=None


def start(root,source,single=False,birth_reset=False,age_range=False):
    global ACTIVE
    assert ACTIVE is None and not nx._ACTIVE and nexus_witness.ACTIVE is None
    root=Path(root).resolve();assert not root.exists();root.mkdir(parents=True)
    original_scene=bpy.context.scene.name
    source=Path(source).resolve()
    objects=json.loads((source/'recipe.json').read_text())['objects']
    code=(source/'forces.glsl').read_text()
    if birth_reset:
        code='if (particle.born) { particle.rotation = vec3(0.0); }\n'+code
    emitters=[o for o in objects if o['type']=='NX_EMITTER']
    emitters=emitters[:1] if single else emitters
    spin=next(o for o in objects if o['type']=='NX_SPIN')
    range_settings=None
    if age_range:
        assert not birth_reset
        range_settings={'item_type':'RANGE','range_time_mode':'PARTICLE',
            'range_relative_mode':'WORLD','range_start':(0,0,0),'range_end':(2.1,.85,1.4),
            'range_start_var':(0,0,0),'range_end_var':(0,0,0),
            'range_time_start':0,'range_time_end':16,'range_time_var':0,
            'range_spline_clamp':'CLAMP','blend_mode':'NORMAL','blend_strength':100.}
        spin.pop('replace_collections',None)
        spin['settings'].pop('spin_layers')
    tag=hashlib.sha256(str(root).encode()).hexdigest()[:6]
    for i,entry in enumerate(emitters+[spin]):entry['name']=f'spin_{tag}_{i}'
    question={'name':f'spin_{tag}_forces','type':'NX_QUESTION','settings':{
        'ID_NX_QUESTION_ITERATIONS':1,'ID_NX_QUESTION_ITERATION_WEIGHT':100.}}
    spec={'name':f'ESIR NeXus spin probe {root.name}','fps':60,
        'frame_start':1,'frame_end':65,'objects':emitters+[spin,question]}
    nx.build(spec)
    scene=bpy.context.scene
    timing=nx.module('libs.nexus_time');rate=nx.module('libs.nexus_rate')
    timing.update_fps_cache(scene)
    for entry in emitters:
        props=scene.objects[entry['name']].nexus_modifier
        for field in ['ID_NX_EMITTER_LIFETIME','ID_NX_EMITTER_LIFETIME_VAR',
                      'ID_NX_EMITTER_PULSE_START','ID_NX_EMITTER_PULSE_LENGTH',
                      'ID_NX_EMITTER_PULSE_INTERVAL']:
            timing.set_prop_time_mode(props,field,'FRAMES')
        rate.set_rate_mode(props,'ID_NX_EMITTER_BIRTHRATE','PER_SECOND')
    if age_range:
        layers=scene.objects[spin['name']].nexus_modifier.spin_layers
        assert len(layers)==1 and layers[0].layer_uid,'Preserve native default Range and Ease resource'
        layer=layers[0];nx.assign(layer,range_settings)
        for field in ['range_time_start','range_time_end']:
            timing.set_prop_time_mode(layer,field,'FRAMES')
        spec['post_build_range']={'settings':range_settings,'layer_uid':layer.layer_uid,
            'default_native_row_preserved':True,'time_mode':'FRAMES'}
    applied=nx.script(question['name'],code);assert applied.get('applied'),applied
    (root/'recipe.json').write_text(json.dumps(spec,indent=2)+'\n')
    (root/'forces.glsl').write_text(code)
    (root/'probe-source.py').write_bytes(Path(__file__).read_bytes())
    (root/'input-provenance.json').write_text(json.dumps({'source':str(source),
        'recipe_sha256':hashlib.sha256((source/'recipe.json').read_bytes()).hexdigest(),
        'glsl_sha256':hashlib.sha256((source/'forces.glsl').read_bytes()).hexdigest(),
        'single_source':single,'generators_removed':True,
        'explicit_native_birth_rotation':birth_reset,'native_age_range':age_range},indent=2)+'\n')
    names=[o['name'] for o in emitters]
    original=snapshot.capture
    rows=[]
    def capture(current,objects):
        result=original(current,objects)
        if current!=scene:return result
        native=nx.module('libs.theron');handler=nx.module('handlers.pipeline')
        record={'frame':current.frame_current,'native_frame':result['native_frame'],'objects':{}}
        for name in names:
            count=result['objects'][name]['count']
            handle=handler.get_nexus_obj_handle(current,current.objects[name]);arrays={}
            for label in ['ID','TIME','ROTATION','EMITTER_INDEX']:
                prop=getattr(native.TrParticleProperty,'TR_PARTICLE_PROPERTY_'+label)
                dtype=np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
                pointer=native.get_emitter_particle_data(handle,prop) if count else None
                assert not count or pointer and pointer.value, f'Missing native {label}'
                arrays[label]=(native.address_to_ndarray(pointer.value,dtype.base,(count,*dtype.shape)).copy()
                    if count else np.empty((0,*dtype.shape),dtype=dtype.base))
            order=np.argsort(arrays['ID'],kind='stable')
            values={key:value[order].tolist() for key,value in arrays.items()}
            values['original_order']={key:value.tolist() for key,value in arrays.items()}
            values['resolved_emitter_index']=handler.get_emitter_index(current,current.objects[name])
            assert not count or np.all(arrays['EMITTER_INDEX']==values['resolved_emitter_index'])
            values['blender_euler']=np.asarray(nx.module('utils.rotation').hpb_to_blender_euler(
                arrays['ROTATION'][order,:3]),dtype=np.float32).tolist()
            record['objects'][name]=values
        rows.append(record)
        return result
    ACTIVE={'root':root,'scene':scene,'original_scene':original_scene,
        'original_capture':original,'capture':capture,'rows':rows}
    snapshot.capture=capture
    try:
        job=nx.start(str(root/'cache'),frames=(2,65),cache=True,timeout=300,
            cache_settings={'ID_NX_CACHE_RECORD_DATA':'ID_NX_CACHE_RECORD_DATA_ALL'},
            witness={'objects':names,'frames':list(range(2,66))})
        bpy.app.timers.register(finish,first_interval=.5)
        return {'root':str(root),'job_id':job['id'],'emitters':len(names)}
    except Exception:
        restore();raise


def restore():
    global ACTIVE
    state=ACTIVE
    assert snapshot.capture is state['capture']
    snapshot.capture=state['original_capture']
    ACTIVE=None
    return state


def finish():
    if ACTIVE is None:return None
    path=ACTIVE['root']/'cache/job.json'
    if not path.exists():return .5
    job=json.loads(path.read_text())
    if job['state']=='running':return .5
    state=restore();root=state['root'];error=None
    try:
        assert job['state']=='complete' and job['resources_restored']
        assert len(state['rows'])==64
        nx.save_scene(str(root/'native-source.blend'))
    except Exception:error=traceback.format_exc()
    finally:
        (root/'numeric-witness.json').write_text(json.dumps(state['rows'],indent=2)+'\n')
        nx.module('handlers.pipeline').destroy_pipeline(state['scene'])
        bpy.context.window.scene=bpy.data.scenes[state['original_scene']]
        (root/'probe-receipt.json').write_text(json.dumps({'complete':error is None,
            'error':error,'numeric_frames':len(state['rows']),'capture_restored':True,
            'original_scene':state['original_scene'],'source_job_sha256':hashlib.sha256(path.read_bytes()).hexdigest()},indent=2)+'\n')
    return None
