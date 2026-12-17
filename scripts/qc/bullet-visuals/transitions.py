"""Load retained firing checkpoints under different forced startup settings."""
from pathlib import Path
import hashlib
import importlib.util
import json
import sys

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'output/bullet-visuals/production-r1'
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner

def run(source_run,fidelity,ballistic):
    origin=ROOT/'.factorio-qc/managed'/source_run
    index=runner.read_json(origin/'evidence-index.json')
    saved=next(e for e in index['external_evidence'] if e['path'].endswith('native-checkpoint.zip'))
    save=Path(saved['path'])
    assert hashlib.sha256(save.read_bytes()).hexdigest()==saved['sha256']
    record=runner.managed('stage',{'engine':None,'base_only':False,'quality':'enabled','scenario':'bullet-visuals-transition/'+fidelity+'-'+str(ballistic),
        'reproduction':f'python scripts/qc/bullet-visuals/transitions.py {source_run} {fidelity} {str(ballistic).lower()}'})
    result={'run_id':record['run_id'],'source_run':source_run,'source_save_sha256':saved['sha256'],
        'target_fidelity':fidelity,'target_ballistic':ballistic,'overall_status':'failed'}
    evidence=Path(record['evidence']);helper=Path(record['mutable']['esir-qc-native-tests']);main=Path(record['mutable']['exotic-space-industries-remembrance'])
    try:
        selected={r['name']:r['enabled'] for r in runner.read_json(Path(record['mods'])/'mod-list.json')['mods']}
        info=runner.read_json(helper/'info.json');info['version']='0.0.2'
        info['dependencies']=['base = 2.1.24']+['? '+name for name,enabled in selected.items() if enabled and name not in ('base',info['name'])]
        runner.write_json(helper/'info.json',info)
        spec=importlib.util.spec_from_file_location('bullet_stage',ROOT/'scripts/qc/bullet-visuals/adapter.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        module.stage(ROOT,main,helper,{'fidelity':fidelity,'ballistic':ballistic,'quality':'enabled'})
        config={'run_id':record['run_id'],'suite':'bullet-visuals-transition','profile':fidelity+'-'+str(ballistic),'phase':'configuration',
            'cases':['configuration'],'checkpoint':False,'deadline_ticks':600,'engine_version':'2.1.24','input_hash':'pending',
            'expected_mods':selected,'parameters':{'fidelity':fidelity,'ballistic':ballistic,'families':11}}
        (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
        config['input_hash']=runner.source_hash({'main':main,'helper':helper})[0]
        (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
        frozen,files=runner.source_hash({'main':main,'helper':helper});runner.write_json(evidence/'inputs.json',{'sha256':frozen,'files':files})
        process=runner.run_process([record['engine'],'--config',runner.native_path(record['config']),'--mod-directory',runner.native_path(record['mods']),
            '--disable-audio','--disable-migration-window','--test-save',save,'--test-arg',json.dumps(config,separators=(',',':')),'--test-ticks','602'],evidence/'configuration.log',600)
        report_path=Path(record['write_data'])/'script-output/native-test-configuration.json'
        report=runner.read_json(report_path) if report_path.exists() else None
        errors=runner.validate_report(report,config,process['exit_code'],fresh=report_path.exists() and report_path.stat().st_mtime>=process['started'],fatal=process['fatal'])
        result.update(process=process,checks=report['checks'] if report else [],errors=errors)
        if errors:raise RuntimeError('Transition failed: '+','.join(errors))
        if runner.source_hash({'main':main,'helper':helper})[0]!=frozen:raise RuntimeError('Source changed during transition')
        runner.managed('validate',{'run_id':record['run_id']});result['overall_status']='ok'
    except Exception as error:result['error']=str(error)
    finally:
        runner.write_json(evidence/'result.json',result)
        runner.write_json(OUTPUT/(f'transition-{source_run[:8]}-{fidelity}-{ballistic}.json'),result)
        result['housekeeping']=runner.managed('finish',{'run_id':record['run_id'],'overall_status':result['overall_status'],'result':result})
        print(json.dumps({k:result.get(k) for k in ('run_id','overall_status','error')}),flush=True)
    return result['overall_status']=='ok'

if __name__=='__main__':
    assert len(sys.argv)==4 and sys.argv[2] in ('off','lean','standard') and sys.argv[3] in ('true','false')
    raise SystemExit(0 if run(sys.argv[1],sys.argv[2],sys.argv[3]=='true') else 1)
