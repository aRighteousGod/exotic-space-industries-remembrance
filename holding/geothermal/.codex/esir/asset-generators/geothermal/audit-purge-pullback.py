"""Audit retained native per-turret handoff observations, without a new engine run."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
archive=ROOT/'.factorio-qc/managed'/args.run/'evidence.zip'
result={'run':args.run,'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),
    'scope':'Host audit of original native observations; not a new engine run or appearance acceptance','phases':{}}
with zipfile.ZipFile(archive) as bundle:
    assert bundle.testzip() is None
    for phase,trace_name in (('candidate','purge-pullback-trace.json'),('reload','purge-pullback-reload-trace.json')):
        report=json.loads(bundle.read('reports/'+phase+'.json'))
        assert report['passed'] and report['complete'] and report['run_id']==args.run and report['engine_version']=='2.1.24'
        trace=json.loads(bundle.read('reports/'+trace_name))
        rows=next(row['state']['rows'] for row in trace['trace'] if row['age']==620)
        counts={row['key']:0 for row in rows}
        for event in trace['events']:
            if event['role']!='visual' or not trace['start_tick']+580<=event['tick']<trace['start_tick']+620:continue
            point=event['entity_position']
            matches=[row['key'] for row in rows if math.hypot(row['body']['x']-point['x'],row['body']['y']-point['y'])<4]
            assert len(matches)==1,'Creation observation must identify exactly one separated turret'
            counts[matches[0]]+=1
        assert len(counts)==9 and min(counts.values())>=8
        finite=[row for row in report['checks'] if row['name'].startswith('finite-')]
        assert len(finite)==18 and all(row['passed'] for row in finite)
        result['phases'][phase]={'engine_checks':len(report['checks']),
            'visual_batches_per_turret_during_40_ticks_after_replacement':counts,
            'finite_supply_pairs':9,'finite_checks':finite}
result['passed']=True
args.output.parent.mkdir(parents=True,exist_ok=True)
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'passed':True,'run':args.run,'phases':{
    phase:{'engine_checks':row['engine_checks'],'per_turret_handoff_batches':list(row['visual_batches_per_turret_during_40_ticks_after_replacement'].values())}
    for phase,row in result['phases'].items()}}))
