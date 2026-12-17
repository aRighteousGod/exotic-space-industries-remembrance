"""Managed rendered salvage fixture with native handcraft and scene witness."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner as R


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine',type=Path,required=True)
    args=parser.parse_args()
    record=R.managed('stage',{'engine':str(args.engine.absolute()),'quality':'enabled','base_only':False,
        'test_dependencies':[],'scenario':'scrap-visual','reproduction':subprocess.list2cmdline(['python',*sys.argv])})
    evidence=Path(record['evidence']);helper=Path(record['mutable']['esir-qc-native-tests'])
    main_mod=Path(record['mutable']['exotic-space-industries-remembrance'])
    result={'passed':False,'run_id':record['run_id']}
    try:
        record['harness_hash']=R.HARNESS_HASH
        record.update(mod_view_root=R.native_path(record['mods']),write_data_root=record['write_data'],scratch_root=record['scratch'])
        R.write_json(evidence/'context.json',record)
        selected={r['name']:r['enabled'] for r in R.read_json(Path(record['mods'])/'mod-list.json')['mods']}
        info=R.read_json(helper/'info.json')
        engine_version=R.read_json(ROOT/'.codex/esir/factorio-development.json')['engine_version']
        info['dependencies']=['base = '+engine_version]+['? '+n for n,e in sorted(selected.items()) if e and n not in ('base',info['name'])]
        R.write_json(helper/'info.json',info)
        shutil.copyfile(ROOT/'scripts/qc/scrap-recycling/visual.lua',helper/'control.lua')
        shutil.copyfile(ROOT/'scripts/qc/scrap-recycling/expected.lua',helper/'expected.lua')
        (helper/'settings-updates.lua').write_text('local p=data.raw["string-setting"]["ei-scrap-recycling-mode"]\n'
            'p.default_value="complex";p.allowed_values={"complex"};p.hidden=true\n',encoding='utf-8')
        (helper/'data-final-fixes.lua').write_text('''local scene=data.raw.furnace["ei-reclamation-furnace"].factoriopedia_simulation
scene.mods=table.deepcopy(scene.mods or {})
scene.mods[#scene.mods+1]="esir-qc-native-tests"
scene.update=(scene.update or "")..'\\nremote.call("esir-salvage-visual","probe")'
''',encoding='utf-8')
        config={'run_id':record['run_id'],'input_hash':'pending','suite':'scrap-visual','profile':'complex-quality',
            'phase':'candidate','engine_version':engine_version,'expected_mods':selected}
        (helper/'fixture-config.lua').write_text('return '+R.lua(config),encoding='utf-8')
        config['input_hash']=R.source_hash({'main':main_mod,'helper':helper})[0]
        (helper/'fixture-config.lua').write_text('return '+R.lua(config),encoding='utf-8')
        frozen,files=R.source_hash({'main':main_mod,'helper':helper});R.write_json(evidence/'visual-inputs.json',{'frozen':frozen,'files':files})
        seed=Path(record['scratch'])/'visual-seed.zip';before=R.phase_inputs(record,frozen)[1]
        created=R.run_process([record['engine'],'--config',R.native_path(record['config']),'--mod-directory',R.native_path(record['mods']),
            '--disable-audio','--create',seed,'--map-gen-seed','741926'],evidence/'create.log',600)
        assert created['exit_code']==0 and not created['fatal'] and not created['timed_out']
        R.verify_engine_log(record,created['log']);R.validate_selection(record,before,config,created,evidence,'seed')
        # Exercise fixture mechanics headlessly before paying for the full atlas.
        precheck=R.run_process([record['engine'],'--config',R.native_path(record['config']),
            '--mod-directory',R.native_path(record['mods']),'--disable-audio','--test-save',seed,
            '--test-arg','functional','--test-ticks','3002'],evidence/'functional.log',600)
        R.verify_engine_log(record,precheck['log'])
        marker=Path(record['write_data'])/'script-output/scrap-salvage-visual.json'
        assert marker.is_file() and marker.stat().st_mtime>=precheck['started'],'missing fresh functional report'
        functional=R.read_json(marker);R.write_json(evidence/'functional.json',functional)
        assert precheck['exit_code']==0 and not precheck['fatal'] and not precheck['timed_out'] and functional['passed'],functional
        assert functional['run_id']==record['run_id'] and functional['input_hash']==config['input_hash']
        env=os.environ.copy();env.update(SteamAppId='427520',SteamGameId='427520')
        with (evidence/'client-driver.log').open('w',encoding='utf-8') as output:
            subprocess.run([sys.executable,'-B',str(ROOT/'scripts/qc/factorio-2.1/native_client.py'),
                '--run',str(evidence),'--engine',record['engine'],'--save',str(seed),
                '--marker','scrap-salvage-visual.json','--witness-marker','scrap-salvage-simulation.json',
                '--phase','scrap-salvage-visual','--timeout','600','--width','1600','--height','1000','--ui-scale','1','--visible'],
                stdout=output,stderr=subprocess.STDOUT,check=True,env=env)
        receipt=R.read_json(evidence/'scrap-salvage-visual.receipt.json')
        assert receipt['input_hash']==config['input_hash'] and len(receipt['images'])==5
        assert R.source_hash({'main':main_mod,'helper':helper})[0]==frozen
        retained=ROOT/'output/scrap-salvage-review'/record['run_id'];retained.mkdir(parents=True,exist_ok=True)
        for row in receipt['images']:
            source=Path(row['path']);destination=retained/source.name
            shutil.move(source,destination)
            row.update(captured_path=str(source),path=str(destination))
        R.write_json(evidence/'scrap-salvage-visual.receipt.json',receipt)
        result.update(passed=True,captures=str(retained),checks=receipt['checks'],manual_input=False)
        R.managed('validate',{'run_id':record['run_id']})
    except Exception as error:
        result['passed']=False
        result['error']=str(error) or type(error).__name__
    finally:
        R.write_json(evidence/'visual-result.json',result)
        R.managed('finish',{'run_id':record['run_id'],'overall_status':'ok' if result['passed'] else 'failed','result':result})
        print(json.dumps(result))
    raise SystemExit(0 if result['passed'] else 1)


if __name__=='__main__':main()
