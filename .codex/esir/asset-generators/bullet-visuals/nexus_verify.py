"""Clean-Blender component verification, including original native particle witnesses."""
from pathlib import Path
import hashlib
import json
import sys
import bpy
import numpy as np

sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
import nexus_transfer

root=Path(sys.argv[sys.argv.index('--')+1]).resolve()
component=sys.argv[sys.argv.index('--')+2]
path=root/(component+'.json')
manifest=json.loads(path.read_text())
result=nexus_transfer.verify(path)
job=json.loads((root/'cache/job.json').read_text())
assert job['state']=='complete' and job['resources_restored']
checks=[];rotations={}
if component=='particles':
    poses={p['source_frame']:p for p in manifest['poses']}
    for row in job['frames']:
        if not row.get('native_witness') or row['frame'] not in poses:continue
        for entry in poses[row['frame']]['objects']:
            owner=entry['source'].removesuffix('_PointCloud')
            expected=row['native_witness']['objects'][owner]
            data=bpy.data.objects[entry['name']].data
            if expected['count']==0:
                assert entry['empty'];continue
            ids=np.asarray([v.value for v in data.attributes['nx_id'].data],dtype=np.int32)
            assert len(ids)==expected['count']>0
            order=np.argsort(ids,kind='stable')
            for channel,attribute,field,dtype,part in [
                ('ID','nx_id','value',np.int32,None),('POSITION','position','vector',np.float32,'xyz'),
                ('VELOCITY','nx_velocity','vector',np.float32,'xyz'),('RADIUS','radius','value',np.float32,None),
                ('COLOR','nx_color','color',np.float32,'rgb'),('LIFE','nx_life','value',np.float32,None),
                ('TIME','nx_time','value',np.float32,None)]:
                values=np.asarray([getattr(v,field) for v in data.attributes[attribute].data],dtype=dtype)[order]
                assert np.isfinite(values).all()
                if channel=='COLOR':values=values[:,:3]
                target=expected['channels'][channel]
                if part:target=target[part]
                passed=hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()==target['sha256']
                checks.append({'frame':row['frame'],'object':owner,'channel':channel,'count':len(values),'passed':passed})
            if 'ROTATION' in expected['channels'] and not expected['channels']['ROTATION'].get('missing'):
                values=np.asarray([v.vector for v in data.attributes['nx_rotation'].data],dtype=np.float32)[order]
                assert np.isfinite(values).all()
                checks.append({'frame':row['frame'],'object':owner,'channel':'ROTATION',
                    'count':len(values),'passed':hashlib.sha256(np.ascontiguousarray(values).tobytes()).hexdigest()==expected['channels']['ROTATION']['blender_euler']['sha256']})
                for ident,value in zip(ids[order],values):rotations.setdefault((owner,int(ident)),[]).append(value)
    assert checks,'Nonempty original-bake evidence is required'
    recipe=json.loads((root/'recipe.json').read_text())
    if any(o['type']=='NX_SPIN' for o in recipe['objects']):
        changing=sum(int(len(seq)>1 and np.max(np.ptp(np.asarray(seq),axis=0))>1e-4) for seq in rotations.values())
        assert changing>0,'Native rotation must change for a persistent particle, not merely exist'
        result['changing_native_rotations']=changing
    session=json.loads((root/'session.json').read_text())
    if session.get('kind') in {'tracer','residue','impact'} and session['family'] in {'arc','neutron'}:
        trails={o['render_role']:o for o in recipe['objects'] if o['type']=='NX_TRAIL'}
        pairs=list(zip(trails['base']['settings']['trail_emitters'],trails['glow']['settings']['trail_emitters']))
        max_distance=0.;paired=0
        for pose in manifest['poses']:
            by_source={e['source'].removesuffix('_PointCloud'):e for e in pose['objects']}
            for base,core in pairs:
                entries=[by_source[s['obj']['object']] for s in [base,core]]
                assert entries[0]['empty']==entries[1]['empty']
                if entries[0]['empty']:continue
                values=[]
                for entry in entries:
                    data=bpy.data.objects[entry['name']].data
                    order=np.argsort([v.value for v in data.attributes['nx_id'].data],kind='stable')
                    values.append(np.asarray([v.vector for v in data.attributes['position'].data])[order])
                assert values[0].shape==values[1].shape
                max_distance=max(max_distance,float(np.max(np.linalg.norm(values[0]-values[1],axis=1))));paired+=1
        assert max_distance<.005,'Base/core native trajectories diverged beyond subpixel birth scatter'
        zero_before_death=[]
        for row in job['frames']:
            witness=row.get('native_witness',{})
            nonempty=[v for v in witness.get('objects',{}).values() if v['count']]
            if nonempty and all(v['channels']['RADIUS']['sha256']==hashlib.sha256(bytes(v['count']*4)).hexdigest() for v in nonempty):
                zero_before_death.append(row['frame'])
        empty_trails=[r['frame'] for r in job['frames'] if r.get('native_witness',{}).get('trails',{}).get('sizes')==[0,0,0]]
        assert session['source_frames'][-1] in empty_trails,'Finite trail needs a native empty terminal buffer'
        result['finite_trail_pairs']={'compared':paired,'max_world_distance':max_distance,
            'zero_radius_live_frames':zero_before_death,
            'native_empty_trail_frames':empty_trails}
result.update(native_witness_checks=checks,native_color_alpha_consumed=False,
    verifier_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    input_sha256=hashlib.sha256(path.with_suffix('.blend').read_bytes()).hexdigest(),
    manifest_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
result['passed']=result['passed'] and all(c['passed'] for c in checks)
(root/(component+'-verification.json')).write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'component':component,'passed':result['passed'],'native_checks':len(checks),'errors':result['errors']}))
assert result['passed'],'Independent/native verification failed'
