"""Verify native capture inventories, channel identity, exact timing and audio."""
from __future__ import annotations
import argparse
import hashlib
import json
from pathlib import Path
import wave
import numpy as np

SIMS={'witness-engine':'sim-witness-v2','palimpsest':'sim-palimpsest','black-suture':'sim-suture'}


def verify(root):
    result={'scope':'source simulations and synthesized masters; not rendered or multiplayer acceptance','checks':[],'simulations':{}}
    def check(name,passed,detail=None):
        result['checks'].append({'name':name,'passed':bool(passed),'detail':detail})
    for variant,folder in SIMS.items():
        base=root/folder
        job=json.loads((base/'cache-job/job.json').read_text())
        capture=json.loads((base/'capture-status.json').read_text())
        check(variant+' native-cache-complete',job['state']=='complete' and all(x['complete'] for x in job['cache_sources']))
        check(variant+' simulation-60fps',job['specification']['inputs']['fps']==60 and job['specification']['inputs']['fps_base']==1)
        check(variant+' all-native-ticks',[f['frame'] for f in job['frames']]==list(range(2,289)))
        check(variant+' playback-288frames',capture['state']=='complete' and capture['frames']==288 and capture['fps']==60)
        memory=[g['free'] for frame in job['frames'] for g in frame['driver_memory']]
        check(variant+' sampled-vram-headroom',min(memory)>=1024**3,min(memory))
        check(variant+' cpu-policy',job['resources']['cpu_threads']<=14 and not job['resources']['cpu_corender'])
        maxima={'particles':0,'mesh_vertices':0,'volumes':0}; broken=[]; ids_missing=[]; nonfinite=[]
        for frame in range(1,289):
            path=base/'evaluated'/f'{frame:04d}.json'
            if not path.exists(): broken.append(str(path));continue
            record=json.loads(path.read_text())
            if record['frame']!=frame or abs(record['seconds']-(frame-1)/60)>1e-9: broken.append('frame clock '+str(frame))
            for entry in record['components']:
                file=path.parent/entry['file']
                if not file.exists() or hashlib.sha256(file.read_bytes()).hexdigest()!=entry['sha256']:
                    broken.append(str(file));continue
                if entry['kind']=='volume':
                    maxima['volumes']+=1
                    if 'density' not in entry['grids']: broken.append('missing density '+str(frame))
                else:
                    data=np.load(file)
                    if not np.isfinite(data['positions']).all(): nonfinite.append(str(file))
                    if entry['kind']=='pointcloud':
                        maxima['particles']=max(maxima['particles'],len(data['positions']))
                        for channel in ('attr_nx_id','attr_nx_velocity','attr_nx_color'):
                            if channel not in data: ids_missing.append((frame,channel))
                        if 'attr_nx_id' in data and len(np.unique(data['attr_nx_id']))!=len(data['attr_nx_id']):
                            ids_missing.append((frame,'duplicate IDs'))
                    elif entry['kind']=='mesh': maxima['mesh_vertices']=max(maxima['mesh_vertices'],len(data['positions']))
        check(variant+' complete-hashed-components',not broken,broken[:8])
        check(variant+' required-particle-channels',not ids_missing,ids_missing[:8])
        check(variant+' finite-geometry',not nonfinite,nonfinite[:8])
        check(variant+' meaningful-particles',maxima['particles']>=100,maxima['particles'])
        if variant=='palimpsest': check('persistent-288-vdb-files',maxima['volumes']==288,maxima['volumes'])
        if variant=='black-suture': check('meaningful-native-fluid-surface',maxima['mesh_vertices']>=1000,maxima['mesh_vertices'])
        result['simulations'][variant]=maxima
        with wave.open(str(root/'audio-dark-v2'/variant/'master.wav')) as audio:
            check(variant+' audio-4800ms',audio.getframerate()==48000 and audio.getnframes()==230400 and audio.getnchannels()==1)
    result['passed']=all(c['passed'] for c in result['checks'])
    (root/'source-verification.json').write_text(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);a=p.parse_args()
    report=verify(a.root); print(json.dumps(report,indent=2));raise SystemExit(0 if report['passed'] else 1)
