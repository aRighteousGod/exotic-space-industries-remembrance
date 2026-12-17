"""Build, commission and open the private Fulgora scrap campus."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT / 'scripts/qc/native-tests'))
import runner as R

CONTEXT = ROOT / 'output/fulgora-scrap-campus/context.json'


def stage():
    profile = R.read_json(ROOT / '.codex/esir/factorio-development.json')
    record = R.managed('stage', {'engine': str(ROOT / profile['engine_path']),
        'quality': 'enabled', 'base_only': False, 'test_dependencies': [],
        'scenario': 'fulgora-scrap-campus', 'reproduction': 'python -B scripts/qc/scrap-recycling/campus/run.py build'})
    record['harness_hash'] = R.HARNESS_HASH
    helper = Path(record['mutable']['esir-qc-native-tests'])
    selected = R.read_json(Path(record['mods']) / 'mod-list.json')['mods']
    info = R.read_json(helper / 'info.json')
    info['dependencies'] = ['base = ' + profile['engine_version']] + [
        '? ' + row['name'] for row in selected if row['enabled'] and row['name'] not in ('base', info['name'])]
    R.write_json(helper / 'info.json', info)
    (helper / 'settings-updates.lua').write_text(
        'local p=data.raw["string-setting"]["ei-scrap-recycling-mode"]\n'
        'p.default_value="complex";p.allowed_values={"complex"};p.hidden=true\n', encoding='utf-8')
    # A private fixture owns its entrypoint; no shipping source is patched.
    (helper / 'data-final-fixes.lua').write_text('-- Campus uses unchanged production prototypes.\n', encoding='utf-8')
    CONTEXT.parent.mkdir(parents=True, exist_ok=True)
    R.write_json(CONTEXT, record)
    return record


def invoke(record, args, label, timeout=1200):
    result = R.run_process([record['engine'], '--config', R.native_path(record['config']),
        '--mod-directory', R.native_path(record['mods']), '--disable-audio', *args],
        Path(record['evidence']) / (label + '.log'), timeout)
    print(json.dumps(result), flush=True)
    if result['exit_code'] != 0 or result['fatal'] or result['timed_out']:
        raise RuntimeError(Path(result['log']).read_text(encoding='utf-8', errors='replace')[-6500:])
    R.verify_engine_log(record, result['log'])
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['inspect', 'connections', 'build', 'probe', 'warm', 'verify', 'status', 'open'])
    args = parser.parse_args()
    record = R.read_json(CONTEXT) if CONTEXT.exists() else stage()
    helper = Path(record['mutable']['esir-qc-native-tests'])
    if args.action == 'status':
        status=R.read_json(Path(record['write_data'])/'script-output/campus/status.json')
        print(json.dumps({key:status.get(key) for key in ['phase','elapsed_minutes','covered','required','stocked','transport_problems','power_demo','lightning_energy']},indent=2))
        print('Unstocked:',[(b['net'],round(b['amount']),b['target']) for b in status['buffers'] if b['amount']<b['target']])
        print('Under ten crafts:',sorted({c['group'] for c in status['cells'] if c.get('recipe') and c.get('finished',0)<10}))
    elif args.action == 'inspect':
        shutil.copyfile(HERE / 'inspect.lua', helper / 'control.lua')
        invoke(record, ['--create', str(Path(record['scratch']) / 'inspection.zip'), '--map-gen-seed', '741926'], 'inspect')
        source = Path(record['write_data']) / 'script-output/campus-prototypes.json'
        shutil.copyfile(source, CONTEXT.parent / 'prototypes.json')
        print(str(CONTEXT.parent / 'prototypes.json'))
    elif args.action == 'connections':
        from manifest import build
        coverage = build(R.read_json(CONTEXT.parent / 'prototypes.json'))
        R.write_json(CONTEXT.parent / 'coverage.json', coverage)
        (helper / 'campus-coverage.lua').write_text('return ' + R.lua(coverage), encoding='utf-8')
        shutil.copyfile(HERE / 'connections.lua', helper / 'control.lua')
        invoke(record, ['--create', str(Path(record['scratch']) / 'connections.zip'), '--map-gen-seed', '741926'], 'connections')
        shutil.copyfile(Path(record['write_data']) / 'script-output/campus-fluid-groups.json', CONTEXT.parent / 'fluid-groups.json')
    elif args.action == 'build':
        layout = CONTEXT.parent / 'layout.json'
        assert layout.is_file(), 'Generate the physical layout first with layout.py'
        shutil.copyfile(HERE / 'control.lua', helper / 'control.lua')
        (helper / 'campus-layout.lua').write_text('return helpers.json_to_table([==[' + layout.read_text(encoding='utf-8') + ']==])',encoding='utf-8')
        (helper / 'campus-config.lua').write_text('return ' + R.lua({'run_id':record['run_id']}),encoding='utf-8')
        record['campus_source_hash']=R.source_hash({'helper':helper,'main':Path(record['mutable']['exotic-space-industries-remembrance'])})[0]
        R.write_json(CONTEXT,record)
        invoke(record,['--create',str(Path(record['scratch'])/'campus-cold.zip'),'--map-gen-seed','741926'],'build',3600)
        record['layout_sha256']=hashlib.sha256(layout.read_bytes()).hexdigest()
        R.write_json(CONTEXT,record)
    elif args.action in ('probe','warm','verify'):
        shutil.copyfile(HERE / 'control.lua', helper / 'control.lua')
        (helper/'campus-config.lua').write_text('return '+R.lua({'run_id':record['run_id'],'mode':args.action}),encoding='utf-8')
        checkpoint=Path(record['write_data'])/'saves/fulgora-campus-ready.zip'
        common=[record['engine'],'--config',R.native_path(record['config']),
            '--mod-directory',R.native_path(record['mods']),'--disable-audio']
        if args.action=='verify':
            launch=['--test-save',record['ready_save'],'--test-arg','verify','--test-ticks','36660']
        elif args.action=='probe':
            launch=['--test-save',str(Path(record['scratch'])/'campus-cold.zip'),'--test-arg','probe','--test-ticks','18030']
        else:
            settings=Path(record['write_data'])/'campus-server.json'
            R.write_json(settings,{'name':'Private Fulgora review commissioning','description':'Task-owned local commissioning fixture','visibility':{'public':False,'lan':False},
                'require_user_verification':False,'auto_pause':False,'autosave_interval':0})
            cold=Path(record['scratch'])/'campus-cold.zip'
            progress=Path(record['write_data'])/'saves/fulgora-campus-progress.zip'
            seed=progress if progress.exists() and progress.stat().st_mtime>cold.stat().st_mtime else cold
            launch=['--start-server',str(seed),'--server-settings',str(settings),'--bind','127.0.0.1','--port','34449']
        result=R.run_process(common+launch,Path(record['evidence'])/(args.action+'.log'),18000,
            checkpoint=checkpoint if args.action=='warm' else None)
        R.write_json(Path(record['evidence'])/(args.action+'-process.json'),result)
        status=R.read_json(Path(record['write_data'])/'script-output/campus/status.json')
        if args.action=='verify':
            assert result['exit_code']==0 and not result['fatal'] and not result['timed_out'],result
            receipt=Path(record['write_data'])/'script-output/campus/reload.json'
            assert receipt.is_file() and receipt.stat().st_mtime>=result['started'],'No fresh reload completion receipt'
            proof=R.read_json(receipt)
            assert proof['pause_passed'] and proof['advanced']==proof['required'],proof
            record['verification_source_hash']=R.source_hash({'helper':helper,'main':Path(record['mutable']['exotic-space-industries-remembrance'])})[0]
            R.write_json(CONTEXT,record)
            R.write_json(CONTEXT.parent/'reload.json',proof)
            print(json.dumps(proof),flush=True)
            return
        if args.action=='probe':
            assert result['exit_code']==0 and not result['fatal'] and status['tick']>=18000,result
            print(json.dumps({'status':str(Path(record['write_data'])/'script-output/campus/status.json')}),flush=True)
            return
        assert result['checkpoint_verified'],result
        assert status['phase']=='ready',status['phase']
        record['ready_save']=str(checkpoint)
        record['commissioned_source_hash']=R.source_hash({'helper':helper,'main':Path(record['mutable']['exotic-space-industries-remembrance'])})[0]
        R.write_json(CONTEXT,record)
        R.write_json(CONTEXT.parent/'acceptance.json',status)
        print(json.dumps({'ready_save':str(checkpoint),'elapsed_minutes':status['elapsed_minutes']}),flush=True)
    elif args.action == 'open':
        save=Path(record['ready_save']);assert save.is_file()
        shutil.copyfile(HERE / 'control.lua', helper / 'control.lua')
        (helper/'campus-config.lua').write_text('return '+R.lua({'run_id':record['run_id'],'mode':'review'}),encoding='utf-8')
        record['review_source_hash']=R.source_hash({'helper':helper,'main':Path(record['mutable']['exotic-space-industries-remembrance'])})[0]
        log=Path(record['evidence'])/'review-client.log'
        env=os.environ.copy();env.update(SteamAppId='427520',SteamGameId='427520')
        with log.open('w',encoding='utf-8') as stream:
            process=subprocess.Popen([record['engine'],'--config',R.native_path(record['config']),
                '--mod-directory',R.native_path(record['mods']),'--load-game',str(save),
                '--window-size','1600x1000','--force-graphics-preset','medium-with-low-vram',
                '--graphics-quality','medium','--video-memory-usage','low'],
                cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT)
        record['review_pid']=process.pid;R.write_json(CONTEXT,record)
        print(json.dumps({'pid':process.pid,'save':str(save),'log':str(log)}),flush=True)


if __name__ == '__main__':
    main()
