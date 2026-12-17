"""Private exact-engine custody/continuity test, using current bound candidate media."""
import argparse
import hashlib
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
parser.add_argument('--catalogue',type=Path,required=True)
args=parser.parse_args()
out=args.output.resolve();catalogue=runner.read_json(args.catalogue)
assert out.is_relative_to(ROOT/'output') and not out.exists()
for group,key in (('implementation','path'),('sources','path'),('files','source')):
    for row in catalogue[group]:assert hashlib.sha256((ROOT/row[key]).read_bytes()).hexdigest()==row['sha256'],row[key]
out.mkdir(parents=True)
before=runner.source_inputs.snapshot(ROOT)
profile=runner.read_json(ROOT/'.codex/esir/factorio-development.json')
record=runner.managed('stage',{'quality':'enabled','base_only':False,'test_dependencies':[],
    'scratch_estimate_bytes':1024*1024*1024,'engine':str(ROOT/profile['engine_path']),
    'scenario':'purge-pullback-custody','reproduction':subprocess.list2cmdline(['python',*sys.argv])})
evidence=Path(record['evidence']);runner.write_json(out/'status.json',{'run':record['run_id'],'state':'running'})
result={'passed':False,'run_id':record['run_id'],'scope':'Private native pullback controller candidate; motion acceptance separate'}
try:
    helper=Path(record['mutable']['esir-qc-native-tests']);main=Path(record['mutable']['exotic-space-industries-remembrance'])
    selected={r['name']:r['enabled'] for r in runner.read_json(Path(record['mods'])/'mod-list.json')['mods']}
    info=runner.read_json(helper/'info.json');info['dependencies']=['base = 2.1.24']+['? '+n for n,v in selected.items() if v and n not in ('base',info['name'])]
    runner.write_json(helper/'info.json',info)
    for row in catalogue['files']:
        target=helper/'graphics'/row['target'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(ROOT/row['source'],target)
    (helper/'data-final-fixes.lua').write_text('''
local body=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local baseline=table.deepcopy(body);baseline.name="esir-qc-pullback-baseline";data:extend{baseline}
local baseline_stream=table.deepcopy(data.raw.stream["ei-geothermal-sterilant-stream"])
baseline_stream.name="esir-qc-pullback-baseline-stream";data:extend{baseline_stream}
baseline.attack_parameters.ammo_type.action.action_delivery.stream=baseline_stream.name
local model=require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge")
local asset='''+runner.lua(catalogue['purge'])+'''
model.apply(body,asset,"__esir-qc-native-tests__/graphics/")
local baseline_asset=table.deepcopy(asset);baseline_asset.foam.target_pullback=nil
model.apply(baseline,baseline_asset,"__esir-qc-native-tests__/graphics/")
model.apply_stream(data.raw.stream["ei-geothermal-sterilant-stream"],asset.foam,"__esir-qc-native-tests__/graphics/")
-- Matched native launch geometry and unchanged gameplay actions. No observer adds damage.
local visual=data.raw.stream["ei-geothermal-sterilant-stream-visual"]
visual.created_effect={type="direct",action_delivery={type="instant",target_effects={{type="script",effect_id="purge-pullback-visual"}}}}
visual.action={type="direct",action_delivery={type="instant",target_effects={{type="script",effect_id="purge-pullback-landed"}}}}
''')
    # Private read-only bridge observes real main-mod storage, not a second module instance.
    with (main/'control.lua').open('a') as f:f.write('''
remote.add_interface("purge-pullback-qc",{snapshot=function()
    local state=storage.ei.geothermal_purge_foam
    local result={entries=0,due=0,rows={}}
    if not state then return result end
    result.due=#state.due.nodes
    for key,entry in pairs(state.entries) do
        result.entries=result.entries+1
        local b,t,s=entry.body,entry.target,entry.stream
        result.rows[#result.rows+1]={key=key,body=b.valid and b.position,target=t and t.valid and t.position,
            native=s.valid and s.position,active=b.valid and b.active,orientation=b.valid and b.orientation,
            direction=b.valid and b.direction,fluid=b.valid and b.get_fluid_count("ei-geothermal-sterilant")}
    end
    return result
end})
''')
    shutil.copy2(HERE/'purge-pullback-suite.lua',helper/'native-suite.lua')
    config={'run_id':record['run_id'],'expected_mods':selected,'suite':'purge-pullback','profile':'native',
        'phase':'candidate','cases':['candidate'],'deadline_ticks':2700,'checkpoint':True,
        'engine_version':'2.1.24','parameters':{},'input_hash':'pending'}
    (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
    config['input_hash']=runner.source_hash({'main':main,'helper':helper})[0]
    (helper/'fixture-config.lua').write_text('return '+runner.lua(config)+'\n')
    frozen,inputs=runner.source_hash({'main':main,'helper':helper})
    runner.write_json(evidence/'inputs.json',{'hash':frozen,'files':inputs});runner.write_json(evidence/'context.json',record)
    shutil.copy2(args.catalogue,evidence/'native-catalogue.json')
    selection=runner.phase_inputs(record,frozen)[1]
    candidate=dict(config,checkpoint=False)
    command=[record['engine'],'--config',runner.native_path(record['config']),'--mod-directory',runner.native_path(record['mods']),
        '--disable-audio','--disable-migration-window','--test-scenario','esir-qc-native-tests/native',
        '--test-arg',json.dumps(candidate,separators=(',',':')),'--test-ticks','2702']
    process=runner.run_process(command,evidence/'candidate.log',600)
    runner.verify_engine_log(record,process['log'])
    report_path=Path(record['write_data'])/'script-output/native-test-candidate.json'
    report=runner.read_json(report_path) if report_path.exists() else None
    trace=Path(record['write_data'])/'script-output/purge-pullback-trace.json'
    if trace.exists():shutil.copy2(trace,evidence/trace.name);shutil.copy2(trace,out/trace.name)
    errors=runner.validate_report(report,candidate,process['exit_code'],fresh=report_path.exists() and report_path.stat().st_mtime>=process['started'],fatal=process['fatal'])
    assert not process['timed_out'] and not errors,(errors,process)
    runner.validate_selection(record,selection,candidate,process,evidence,'candidate')
    assert runner.source_hash({'main':main,'helper':helper})[0]==frozen
    assert not runner.source_inputs.changes(before,runner.source_inputs.snapshot(ROOT))
    runner.managed('validate',{'run_id':record['run_id']});shutil.copy2(report_path,evidence/'candidate.json')
    # The reload reuses this exact staged source and an actual server checkpoint
    # with eight native streams alive. No recreation or configuration migration.
    write=Path(record['write_data']);(write/'saves').mkdir(exist_ok=True)
    seed=write/'saves/purge-seed.zip';checkpoint=write/'saves/native-checkpoint.zip'
    common=['--config',runner.native_path(record['config']),'--mod-directory',runner.native_path(record['mods']),
        '--disable-audio','--disable-migration-window']
    created=runner.run_process([record['engine'],*common,'--create',seed],evidence/'create.log',600)
    assert created['exit_code']==0 and not created['timed_out']
    settings=write/'server-settings.json'
    runner.write_json(settings,{'name':'Private purge reload QC','description':'Managed fixture',
        'visibility':{'public':False,'lan':False},'require_user_verification':False,'auto_pause':False,'autosave_interval':0})
    report_path.unlink()
    saved=runner.run_process([record['engine'],*common,'--start-server',seed,'--server-settings',settings,
        '--bind','127.0.0.1','--port','34439'],evidence/'checkpoint.log',600,checkpoint)
    assert saved['checkpoint_verified'] and not saved['fatal']
    checkpoint_report=runner.read_json(report_path)
    assert not runner.validate_report(checkpoint_report,config,saved['exit_code'],fresh=report_path.stat().st_mtime>=saved['started'],fatal=saved['fatal'])
    runner.write_json(evidence/'checkpoint.json',{'sha256':hashlib.sha256(checkpoint.read_bytes()).hexdigest(),'report':checkpoint_report})
    reload_config=dict(candidate,phase='reload',cases=['reload'])
    loaded=runner.run_process([record['engine'],*common,'--test-save',checkpoint,'--test-arg',json.dumps(reload_config,separators=(',',':')),
        '--test-ticks','2702'],evidence/'reload.log',600)
    reload_path=write/'script-output/native-test-reload.json';reload_report=runner.read_json(reload_path)
    assert not runner.validate_report(reload_report,reload_config,loaded['exit_code'],fresh=reload_path.stat().st_mtime>=loaded['started'],fatal=loaded['fatal'])
    shutil.copy2(reload_path,evidence/'reload.json');shutil.copy2(trace,evidence/'purge-pullback-reload-trace.json')
    assert runner.source_hash({'main':main,'helper':helper})[0]==frozen
    assert not runner.source_inputs.changes(before,runner.source_inputs.snapshot(ROOT))
    runner.managed('validate',{'run_id':record['run_id']})
    result.update(passed=True,checks=len(report['checks']),counts=report['metrics']['counts'])
    result['reload_checks']=len(reload_report['checks'])
except Exception as error:result['error']=str(error)
finally:
    runner.write_json(evidence/'result.json',result)
    runner.managed('finish',{'run_id':record['run_id'],'overall_status':'ok' if result['passed'] else 'failed','result':result})
    runner.write_json(out/'status.json',dict(result,state='closed'));print(json.dumps(result))
if not result['passed']:raise SystemExit(1)
