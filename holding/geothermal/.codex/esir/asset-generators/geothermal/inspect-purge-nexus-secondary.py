"""Inspect short native secondary controls after proving original-bake replay.

Run inspect(candidate_directory) in live Blender with an idle, complete cache.
Emitter ownership alone does not establish a particle's class after transition.
The AUTO control authors red Foam / green Spray, with no color-blend delay.
This diagnoses native channels; it does not accept any rendered appearance.
"""
import hashlib
import json
from pathlib import Path
import runpy
import sys

import bpy
import numpy as np

SKILL = Path.home()/'.codex/skills/blender-nexus/scripts'
if str(SKILL) not in sys.path:
    sys.path.insert(0, str(SKILL))
import nexus_runtime as nx
from nexus_snapshot import capture


def inspect(output, receipt_name='secondary-channel-review.json'):
    output = Path(output).resolve()
    receipt = output/receipt_name
    if receipt.parent != output or receipt.exists():
        raise FileExistsError(receipt)
    record = json.loads((output/'recipe.json').read_text())
    original = json.loads((output/'cache/job.json').read_text())
    if (record['recipe'].get('secondary_diagnostic') != 'foam-auto'
            and not record['recipe'].get('secondary_transition')):
        raise ValueError('Use the declared red-Foam/green-Spray transition control')
    if original['state'] != 'complete' or nx._ACTIVE:
        raise RuntimeError('The original cache must be complete and idle')
    foam = [o for o in original['specification']['inputs']['objects'] if o['nexus_type']=='NX_FOAM']
    expected_settings = {'ID_NX_FOAM_FOAM_ENABLE':True,'ID_NX_FOAM_SPRAY_ENABLE':True,
        'ID_NX_FOAM_LAYER_FOAM_COLOR':[1.,0.,0.],'ID_NX_FOAM_LAYER_SPRAY_COLOR':[0.,1.,0.],
        'ID_NX_FOAM_LAYER_FOAM_APPLY_LOOK':True,'ID_NX_FOAM_LAYER_SPRAY_APPLY_LOOK':True,
        'ID_NX_FOAM_CHANGE_TYPE':'AUTO','ID_NX_FOAM_CHANGE_TYPE_TIME':1.,'ID_NX_FOAM_BLEND_TIME':0.}
    if len(foam)!=1 or any(foam[0]['settings'].get(k)!=v for k,v in expected_settings.items()):
        raise ValueError('Original native settings do not establish the red/green class declaration')
    if any(record['time_modes'][foam[0]['name']][key]['mode']!='FRAMES'
            for key in ('ID_NX_FOAM_CHANGE_TYPE_TIME','ID_NX_FOAM_BLEND_TIME')):
        raise ValueError('Class timing requires explicitly resolved Frames units')
    expected = {frame['frame']:frame['native_witness'] for frame in original['frames']}
    names = list(next(iter(expected.values()))['objects'])
    emitters = [name for name in names if name.endswith(('_secondary','_spray'))]
    if len(emitters) != 2:
        raise ValueError('Expected both native secondary emitter identities')
    generator = runpy.run_path(str(Path(__file__).with_name('purge-nexus.py')))
    handler, native = nx.module('handlers.pipeline'), nx.module('libs.theron')
    result = {'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'original_job_path':str(output/'cache/job.json'),
        'original_job_sha256':hashlib.sha256((output/'cache/job.json').read_bytes()).hexdigest(),
        'recipe_sha256':hashlib.sha256((output/'recipe.json').read_bytes()).hexdigest(),
        'class_settings_verified':expected_settings,
        'original_job':original['id'], 'rows':[], 'errors':[],
        'exception':'Unused native COLOR alpha can normalize on playback; RGB remains exact',
        'boundary':'Original-bake-matched channels; no rendered or class-formula acceptance'}
    seen_red = set()
    with generator['cached_playback'](output) as scene:
        lease = nx.ResourceLease(scene)
        try:
            handler.reset_pipeline(scene)
            for frame in range(scene.frame_start, scene.frame_end+1):
                scene.frame_set(frame)
                if not handler.ensure_pipeline_ready_for_cpu_read(scene, bpy.context):
                    raise RuntimeError('Native cache not ready at '+str(frame))
                if frame not in expected:
                    continue
                actual = capture(scene, names)
                for name, wanted in expected[frame]['objects'].items():
                    found = actual['objects'][name]
                    for key in ('kind','matrix','count','polygon_mode','buffers'):
                        if wanted.get(key) != found.get(key):
                            result['errors'].append(f'{frame}/{name}/{key}')
                    for channel, value in wanted.get('channels',{}).items():
                        other = found['channels'].get(channel)
                        if channel=='COLOR' and 'rgb' in value:
                            equal = other and value['rgb']==other.get('rgb')
                        else:
                            equal = value==other
                        if not equal:
                            result['errors'].append(f'{frame}/{name}/{channel}')
                row = {'frame':frame, 'emitters':{}}
                for name in emitters:
                    handle = handler.get_nexus_obj_handle(scene, scene.objects[name])
                    count = native.get_emitter_particle_count(handle)
                    arrays = {}
                    for channel in ('ID','COLOR','RADIUS'):
                        prop = getattr(native.TrParticleProperty,'TR_PARTICLE_PROPERTY_'+channel)
                        dtype = np.dtype(native.PARTICLE_PROPERTY_TYPES[prop])
                        pointer = native.get_emitter_particle_data(handle,prop) if count else None
                        if count and not (pointer and pointer.value):
                            raise RuntimeError('Missing channel '+name+'/'+channel)
                        arrays[channel] = (native.address_to_ndarray(pointer.value,dtype.base,
                            (count,*dtype.shape)).copy() if count else np.empty((0,*dtype.shape),dtype=dtype.base))
                    rgb = arrays['COLOR'][:,:3]
                    red = np.all(np.isclose(rgb,[1,0,0],atol=1e-6),axis=1)
                    green = np.all(np.isclose(rgb,[0,1,0],atol=1e-6),axis=1)
                    red_ids = {(name,int(v)) for v in arrays['ID'][red]}
                    green_ids = {(name,int(v)) for v in arrays['ID'][green]}
                    values, counts = np.unique(np.round(rgb,6),axis=0,return_counts=True)
                    entry = {'count':count, 'red_foam':int(red.sum()), 'green_spray':int(green.sum()),
                        'previously_red_same_owner_now_green':len(green_ids & seen_red),
                        'colors':[[color.tolist(),int(n)] for color,n in zip(values,counts)],
                        'radius_range':[float(arrays['RADIUS'].min()),float(arrays['RADIUS'].max())] if count else []}
                    seen_red.update(red_ids)
                    row['emitters'][name] = entry
                result['rows'].append(row)
        finally:
            lease.close()
    result['passed_replay'] = not result['errors'] and len(result['rows'])==len(expected)
    result['frames'] = len(result['rows'])
    result['peak_green_spray'] = max((sum(e['green_spray'] for e in r['emitters'].values())
        for r in result['rows']),default=0)
    receipt.write_text(json.dumps(result,indent=2)+'\n')
    if not result['passed_replay']:
        raise RuntimeError('Original-bake channel comparison failed; see '+str(receipt))
    return {key:result[key] for key in ('passed_replay','frames','peak_green_spray')}
