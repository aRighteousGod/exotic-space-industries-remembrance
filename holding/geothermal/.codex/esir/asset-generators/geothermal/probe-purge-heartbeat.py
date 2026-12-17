"""Bounded exact-engine headless companion-stream lifecycle witness."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--stream-handles',action='store_true',help='Inspect the real native stream handle and its owner/lifetime, without a companion')
args=parser.parse_args()
out=args.output.resolve()
assert out.is_relative_to(ROOT/'output') and not out.exists()
out.mkdir(parents=True)
before=runner.source_inputs.snapshot(ROOT)
profile=runner.read_json(ROOT/'.codex/esir/factorio-development.json')
record=runner.managed('stage',{'quality':'enabled','base_only':False,'test_dependencies':[],
    'scratch_estimate_bytes':1024*1024*1024,'engine':str(ROOT/profile['engine_path']),
    'scenario':'purge-heartbeat-witness','reproduction':subprocess.list2cmdline(['python',*sys.argv])})
evidence=Path(record['evidence'])
runner.write_json(out/'status.json',{'run':record['run_id'],'state':'running'})
result={'passed':False,'run_id':record['run_id'],'scope':'Private native companion-stream feasibility; no production acceptance'}
try:
    helper=Path(record['mutable']['esir-qc-native-tests'])
    main=Path(record['mutable']['exotic-space-industries-remembrance'])
    selected={r['name']:r['enabled'] for r in runner.read_json(Path(record['mods'])/'mod-list.json')['mods']}
    info=runner.read_json(helper/'info.json')
    info['dependencies']=['base = 2.1.24']+['? '+name for name,enabled in selected.items() if enabled and name not in ('base',info['name'])]
    runner.write_json(helper/'info.json',info)
    shutil.copy2(HERE/'purge-heartbeat-data.lua',helper/'data-final-fixes.lua')
    shutil.copy2(HERE/'purge-heartbeat-suite.lua',helper/'native-suite.lua')
    config={'run_id':record['run_id'],'expected_mods':selected,'suite':'purge-heartbeat','profile':'native',
        'phase':'candidate','cases':['candidate'],'deadline_ticks':800,'checkpoint':False,
        'engine_version':'2.1.24','parameters':{'stream_handles':args.stream_handles},'input_hash':'pending'}
    (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
    config['input_hash']=runner.source_hash({'main':main,'helper':helper})[0]
    (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
    frozen,inputs=runner.source_hash({'main':main,'helper':helper})
    runner.write_json(evidence/'inputs.json',{'hash':frozen,'files':inputs})
    runner.write_json(evidence/'context.json',record)
    selection=runner.phase_inputs(record,frozen)[1]
    command=[record['engine'],'--config',runner.native_path(record['config']),
        '--mod-directory',runner.native_path(record['mods']),'--disable-audio','--disable-migration-window',
        '--test-scenario','esir-qc-native-tests/native','--test-arg',json.dumps(config,separators=(',',':')),
        '--test-ticks','802']
    process=runner.run_process(command,evidence/'candidate.log',600)
    runner.verify_engine_log(record,process['log'])
    report_path=Path(record['write_data'])/'script-output/native-test-candidate.json'
    report=runner.read_json(report_path) if report_path.exists() else None
    errors=runner.validate_report(report,config,process['exit_code'],fresh=report_path.exists() and report_path.stat().st_mtime>=process['started'],fatal=process['fatal'])
    assert not process['timed_out'] and not errors,(errors,process)
    runner.validate_selection(record,selection,config,process,evidence,'candidate')
    assert runner.source_hash({'main':main,'helper':helper})[0]==frozen
    assert not runner.source_inputs.changes(before,runner.source_inputs.snapshot(ROOT))
    runner.managed('validate',{'run_id':record['run_id']})
    shutil.copy2(report_path,evidence/'candidate.json')
    trace=Path(record['write_data'])/'script-output/purge-heartbeat-trace.json'
    shutil.copy2(trace,evidence/trace.name)
    shutil.copy2(trace,out/trace.name)
    result.update(passed=True,checks=len(report['checks']),counts=report['metrics']['counts'])
except Exception as error:
    result['error']=str(error)
finally:
    runner.write_json(evidence/'result.json',result)
    runner.managed('finish',{'run_id':record['run_id'],'overall_status':'ok' if result['passed'] else 'failed','result':result})
    runner.write_json(out/'status.json',dict(result,state='closed'))
    print(json.dumps(result))
if not result['passed']:raise SystemExit(1)
