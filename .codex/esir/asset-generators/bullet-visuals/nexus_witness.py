"""Task-scoped native rotation witnesses, extending the shared read-only collector."""
from pathlib import Path
import hashlib
import json
import bpy
import numpy as np
import nexus_runtime as nx
import nexus_snapshot as snapshot

ACTIVE=None


def install(root,scene):
    global ACTIVE
    assert ACTIVE is None,'An earlier witness hook has not restored'
    original=snapshot.capture
    def capture(current,names):
        result=original(current,names)
        if current!=scene:return result
        native=nx.module('libs.theron');handler=nx.module('handlers.pipeline')
        rotation=nx.module('utils.rotation')
        for name,row in result['objects'].items():
            if row['kind']!='NX_EMITTER':continue
            handle=handler.get_nexus_obj_handle(scene,scene.objects[name]);count=row['count']
            obj=scene.objects[name]
            if 'esir_script_emitter_index' in obj:
                index=handler.get_emitter_index(scene,obj)
                assert index==obj['esir_script_emitter_index'],'Native script source role changed'
                row['script_role']={'role':obj['esir_script_role'],'native_index':index}
            arrays={}
            for label in ['ID','ROTATION']:
                prop=getattr(native.TrParticleProperty,'TR_PARTICLE_PROPERTY_'+label)
                dtype=np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
                pointer=native.get_emitter_particle_data(handle,prop) if count else None
                if count and (not pointer or not pointer.value):
                    assert label=='ROTATION',f'Missing native ID buffer: {name}'
                    consumed=any(o.get('nexus_modifier_type')=='NX_GENERATOR' and
                        any(s.obj and s.obj.name==name for s in o.nexus_modifier.source_emitters)
                        and any(layer.rotation_source=='PARTICLE' for layer in o.nexus_modifier.generator_layers)
                        for o in scene.objects)
                    assert not consumed,f'Missing required generator rotation buffer: {name}'
                    row['channels']['ROTATION']={'missing':True,'consumed':False}
                    break
                arrays[label]=native.address_to_ndarray(pointer.value,dtype.base,(count,*dtype.shape)).copy() if count else np.empty((0,*dtype.shape),dtype=dtype.base)
            if 'ROTATION' not in arrays:continue
            order=np.argsort(arrays['ID'],kind='stable');values=arrays['ROTATION'][order]
            assert np.isfinite(values[:,:3]).all()
            converted=rotation.hpb_to_blender_euler(values[:,:3])
            row['channels']['ROTATION']={**snapshot.digest(values),
                'blender_euler':snapshot.digest(np.asarray(converted,dtype=np.float32))}
        if any(o.get('nexus_modifier_type')=='NX_TRAIL' for o in scene.objects):
            pipeline=handler.get_pipeline(scene)
            sizes=native.get_trail_spline_data_size(pipeline)
            assert sizes is not None,'Native trail size query failed'
            entry={'sizes':list(sizes),'source_map':nx.module('modifiers.nx_trail').get_trail_source_key_by_id(scene)}
            if sizes[0] or sizes[1]:
                data=native.read_trail_spline_data(pipeline)
                assert data is not None,'Nonempty native trail readback failed'
                entry.update(ranges=np.asarray(data.ranges).tolist(),points=snapshot.digest(np.asarray(data.points)))
                arrays={'ranges':np.asarray(data.ranges).copy(),'points':np.asarray(data.points).copy(),
                    'colors':np.asarray(data.colors).copy() if data.colors is not None else np.empty((0,4),np.float32)}
            else:arrays={'ranges':np.empty((0,3),np.int32),'points':np.empty((0,4),np.float32),'colors':np.empty((0,4),np.float32)}
            path=Path(root)/'trail-witness'/f'{current.frame_current:04d}.npz';path.parent.mkdir(exist_ok=True)
            np.savez_compressed(path,**arrays)
            entry.update(file=path.relative_to(root).as_posix(),sha256=hashlib.sha256(path.read_bytes()).hexdigest())
            result['trails']=entry
        return result
    ACTIVE={'root':Path(root),'scene':scene,'original':original,'wrapper':capture}
    snapshot.capture=capture
    def poll():
        if ACTIVE is None:return None
        path=Path(root)/'cache/job.json'
        if not path.exists() or json.loads(path.read_text())['state']=='running':return .25
        restore();return None
    bpy.app.timers.register(poll,first_interval=.5)


def restore():
    global ACTIVE
    if ACTIVE is None:return
    state=ACTIVE
    assert snapshot.capture is state['wrapper'],'Witness collector changed during the job'
    snapshot.capture=state['original'];ACTIVE=None
    (state['root']/'rotation-witness-hook.json').write_text(json.dumps({'restored':True,
        'native_channel':'ROTATION','public_channel':'nx_rotation',
        'conversion':'installed utils.rotation.hpb_to_blender_euler','raw_alpha_consumed':False},indent=2)+'\n')
