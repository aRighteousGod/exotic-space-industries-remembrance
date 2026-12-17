"""Freeze r5 media and current completion tooling, plus a matched preview-cost baseline.

Never rebuild art, overwrite old receipts, or silently accept changed production
behavior. The comparison baseline uses retained preview foam with the same current
controller, turret, nozzle registration, light and implementation as the candidate.
"""
import argparse
import copy
import hashlib
import importlib.util
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
SOURCE=ROOT/'output/geothermal-purge-pullback-r5/turret/native-catalogue.json'
BASELINE=ROOT/'output/geothermal-nexus-ultra-r1/managed/performance-baseline-r4/turret/native-catalogue.json'
ALLOWED={'.codex/esir/asset-generators/geothermal/integrate-purge.py',
    'scripts/qc/factorio-2.1/native_client.py',
    'scripts/qc/geothermal-presentation/data.lua','scripts/qc/geothermal-presentation/render.py',
    'scripts/qc/geothermal-presentation/visual-purge-performance.lua','scripts/qc/geothermal-presentation/purge_shipping.py',
    'scripts/qc/geothermal-presentation/visual-purge-directions.lua',
    'scripts/qc/geothermal-presentation/visual-purge-cold.lua',
    'scripts/qc/geothermal-presentation/visual-purge-night-cycle.lua',
    'scripts/qc/geothermal-presentation/visual-purge.lua',
    'scripts/qc/geothermal-presentation/performance.py'}

def pin(path):
    path=path.resolve();assert path.is_relative_to(ROOT) and path.is_file(),path
    return {'path':path.relative_to(ROOT).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()}

def bind(output):
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old=json.loads(SOURCE.read_text());current=copy.deepcopy(old);changes=[]
    for group,key in (('implementation','path'),('sources','path'),('files','source')):
        for row in current[group]:
            actual=pin(ROOT/row[key])
            if actual['sha256']!=row['sha256']:
                assert group=='implementation' and actual['path'] in ALLOWED,actual['path']
                changes.append({'path':actual['path'],'before':row['sha256'],'after':actual['sha256']})
                row['sha256']=actual['sha256']
    extras=['exotic-space-industries-remembrance/scripts/data-final-updates/entity-presentation.lua',
        'exotic-space-industries-remembrance/scripts/data-final-updates/entity-presentation-geothermal.lua',
        'exotic-space-industries-remembrance/scripts/control/geothermal.lua',
        'scripts/qc/geothermal-presentation/visual-purge-factoriopedia.lua',
        'scripts/qc/factorio-2.1/native_client.py',
        'scripts/qc/geothermal/multiplayer.py','scripts/qc/geothermal/purge-multiplayer.lua']
    mapped={Path(row['path']).as_posix():row for row in current['implementation']}
    for name in extras:mapped[name]=pin(ROOT/name)
    current['implementation']=[mapped[name] for name in sorted(mapped)]
    current['sources'] += [pin(SOURCE),pin(Path(__file__)),pin(HERE/'purge-stream-exception.json')]
    spec=importlib.util.spec_from_file_location('purge_integrator',HERE/'integrate-purge.py')
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    owner=module.radius_contract()
    assert all(current['impact_footprint']['owner'][key]==owner[key] for key in ('purge_radius','purge_reference_radius'))
    current['impact_footprint']['owner']=owner
    assert current['purge']==old['purge'] and current['files']==old['files']
    current['completion_binding']={'origin':pin(SOURCE),'media_and_purge_fields_unchanged':True,
        'changed_tooling':changes,'appearance':'Intentional stream-tip exception; other completion gates pending'}
    baseline=copy.deepcopy(current)
    prior=json.loads(BASELINE.read_text())
    baseline['sources'].append(pin(BASELINE))
    baseline['purge']['foam']=copy.deepcopy(prior['purge']['foam'])
    baseline['purge']['foam']['target_pullback']=.75
    baseline['purge']['foam']['oriented_splashes']=True
    for key in ('width','height','columns'):
        assert baseline['purge']['foam']['spine'][key]==current['purge']['foam']['spine'][key]
    for key in ('scale','shift'):
        baseline['purge']['foam']['spine'][key]=copy.deepcopy(current['purge']['foam']['spine'][key])
    old_media={row['target']:row for row in prior['files'] if '/foam-' in row['target']}
    for row in old_media.values():assert pin(ROOT/row['source'])['sha256']==row['sha256']
    baseline['files']=[copy.deepcopy(old_media.get(row['target'],row)) for row in current['files']]
    baseline['completion_binding']={'origin':pin(BASELINE),'role':'Retained preview foam cost baseline only; never promote',
        'matched_current_controller':True,'same_non_foam_presentation':True,'same_nozzle_registration':True}
    baseline['pilot']=True
    for name,record in (('candidate',current),('baseline',baseline)):
        folder=output/name;folder.mkdir(parents=True)
        (folder/'native-catalogue.json').write_text(json.dumps(record,indent=2)+'\n',encoding='utf8')
    return {'candidate':pin(output/'candidate/native-catalogue.json'),
            'baseline':pin(output/'baseline/native-catalogue.json'),'media_files':len(current['files']),'changes':changes}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();print(json.dumps(bind(args.output.resolve())))
