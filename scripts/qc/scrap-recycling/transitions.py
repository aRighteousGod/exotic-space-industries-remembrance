"""Native old-save and startup-mode transitions; no synthetic mod version change."""
import argparse
import configparser
import copy
import hashlib
import json
from pathlib import Path
import shutil
import sys

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner as R


TRANSITIONS = {
    'legacy-to-original':(None,'original'),'legacy-to-complex':(None,'complex'),
    'pre-utility-to-original':('complex','original'),'pre-utility-to-complex':('complex','complex'),
    'original-to-complex':('original','complex'),'complex-to-original':('complex','original'),
}


def run_case(args, parent, transition):
    record=copy.deepcopy(parent)
    source_mode,target_mode=TRANSITIONS[transition]
    main=Path(record['mutable']['exotic-space-industries-remembrance'])
    helper=Path(record['mutable']['esir-qc-native-tests'])
    evidence=Path(record['evidence'])/transition
    write=Path(record['write_data'])/transition
    scratch=Path(record['scratch'])/transition
    for directory in (evidence,write,scratch): directory.mkdir(parents=True,exist_ok=False)
    configuration=configparser.ConfigParser()
    configuration.read(record['config'],encoding='utf-8-sig')
    configuration['path']['write-data']=write.as_posix()
    case_config=scratch/'config.ini'
    # Factorio's path reader requires key=value without ConfigParser's default
    # padding; padded keys fall back to the user's normal write-data directory.
    with case_config.open('w',encoding='utf-8') as stream: configuration.write(stream,space_around_delimiters=False)
    record.update(config=str(case_config),write_data=str(write))
    mods=Path(record['mods'])
    result={'transition':transition,'quality':args.quality,'run_id':record['run_id'],'overall_status':'failed','phases':[]}

    def clear_settings(label):
        setting_file=mods/'mod-settings.dat'
        if setting_file.exists():
            R.write_json(evidence/(label+'-discarded-settings.json'),{
                'sha256':hashlib.sha256(setting_file.read_bytes()).hexdigest(),
                'reason':'Regenerate private phase from attested defaults'})
            setting_file.unlink()

    def install_source(source):
        source=source.resolve();target=main.resolve()
        assert target.is_relative_to((ROOT/'.factorio-qc').resolve())
        assert target!=source and target!=(ROOT/'exotic-space-industries-remembrance').resolve()
        assert not main.is_symlink() and not main.is_junction()
        # Unlink private leaves first: binary assets can retain hard links even
        # in a mutable view. Never overwrite a linked source through its leaf.
        for destination in main.rglob('*'):
            if destination.is_file(): destination.unlink()
        for origin in source.rglob('*'):
            if origin.is_file():
                destination=main/origin.relative_to(source)
                destination.parent.mkdir(parents=True,exist_ok=True)
                shutil.copyfile(origin,destination)

    def mode(value):
        value=value or 'original'
        (helper/'settings-updates.lua').write_text('local p=data.raw["string-setting"]["ei-scrap-recycling-mode"]\n'
            f'if p then p.default_value="{value}";p.allowed_values={{"{value}"}};p.hidden=true end\n',encoding='utf-8')

    def freeze(envelope,label):
        (helper/'fixture-config.lua').write_text('return '+R.lua(envelope),encoding='utf-8')
        envelope['input_hash']=R.source_hash({'main':main,'helper':helper})[0]
        (helper/'fixture-config.lua').write_text('return '+R.lua(envelope),encoding='utf-8')
        frozen,files=R.source_hash({'main':main,'helper':helper})
        R.write_json(evidence/(label+'-source.json'),{'frozen':frozen,'files':files})
        return frozen

    def launch(label,arguments,envelope,frozen,checkpoint=None,terminal=True):
        before=R.phase_inputs(record,frozen)[1]
        R.write_json(evidence/(label+'-inputs.json'),before)
        process=R.run_process([record['engine'],*common,*arguments],evidence/(label+'.log'),600,checkpoint)
        R.verify_engine_log(record,process['log'])
        log=Path(process['log']).read_text(encoding='utf-8',errors='replace').replace('\\','/').lower()
        assert ('write data path: '+write.as_posix().lower()) in log,'engine used another write-data directory'
        canonical_data=Path(configuration['path']['read-data']).resolve().as_posix().lower()
        assert ('read data path: '+canonical_data) in log,'engine used another read-data directory'
        assert not process['fatal'] and not process['timed_out'],process
        if checkpoint: assert process['checkpoint_verified'],'checkpoint did not finish'
        elif not terminal: assert process['exit_code']==0,'seed creation failed'
        R.validate_selection(record,before,envelope,process,evidence,label)
        assert R.source_hash({'main':main,'helper':helper})[0]==frozen,'source drift'
        if terminal:
            path=write/'script-output'/('native-test-'+envelope['phase']+'.json')
            assert path.is_file() and path.stat().st_mtime>=process['started'],'missing fresh report'
            report=R.read_json(path)
            errors=R.validate_report(report,envelope,process['exit_code'],fresh=True,fatal=process['fatal'])
            R.write_json(evidence/(label+'-assertions.json'),report)
            assert not errors,errors
        result['phases'].append({'phase':label,'process':process,'passed':True})

    try:
        selected={r['name']:r['enabled'] for r in R.read_json(mods/'mod-list.json')['mods']}
        info=R.read_json(helper/'info.json')
        engine_version=R.read_json(ROOT/'.codex/esir/factorio-development.json')['engine_version']
        info['dependencies']=['base = '+engine_version]+['? '+n for n,e in sorted(selected.items()) if e and n not in ('base',info['name'])]
        R.write_json(helper/'info.json',info)
        shutil.copyfile(ROOT/'scripts/qc/scrap-recycling/transition.lua',helper/'native-suite.lua')
        shutil.copyfile(ROOT/'scripts/qc/scrap-recycling/expected.lua',helper/'expected.lua')
        before_source=ROOT/'exotic-space-industries-remembrance'
        if source_mode is None: before_source=args.baseline
        if transition.startswith('pre-utility-'): before_source=args.pre_utility_baseline or args.baseline
        install_source(before_source)
        mode(source_mode)
        clear_settings('before')
        envelope={'run_id':record['run_id'],'suite':'scrap-transition','profile':transition+'-'+args.quality,
            'phase':'candidate','cases':['candidate'],'deadline_ticks':600,'checkpoint':True,'engine_version':engine_version,
            'input_hash':'pending','expected_mods':selected,'parameters':{'source_mode':source_mode,'target_mode':target_mode,'pre_utility':transition.startswith('pre-utility-')}}
        frozen=freeze(envelope,'before')
        common=['--config',R.native_path(record['config']),'--mod-directory',R.native_path(mods),'--disable-audio','--disable-migration-window']
        seed=scratch/'transition-seed.zip'
        launch('create',['--create',seed],envelope,frozen,terminal=False)
        settings=write/'server-settings.json'
        R.write_json(settings,{'name':'Private salvage transition','description':'Managed fixture',
            'visibility':{'public':False,'lan':False},'require_user_verification':False,'auto_pause':False,'autosave_interval':0})
        (write/'saves').mkdir(exist_ok=True)
        checkpoint=write/'saves/native-checkpoint.zip'
        launch('before',['--start-server',seed,'--server-settings',settings,'--bind','127.0.0.1','--port','34439'],envelope,frozen,checkpoint)
        result['checkpoint_sha256']=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        install_source(ROOT/'exotic-space-industries-remembrance');mode(target_mode)
        clear_settings('after')
        attestation=write/'script-output/native-setting-defaults.json'
        if attestation.exists(): attestation.unlink()
        envelope={**envelope,'phase':'configuration','cases':['configuration'],'checkpoint':False,'input_hash':'pending'}
        frozen=freeze(envelope,'after')
        launch('after',['--test-save',checkpoint,'--test-arg',json.dumps(envelope,separators=(',',':')),'--test-ticks','602'],envelope,frozen)
        result['overall_status']='ok'
    except Exception as error:
        result['error']=str(error) or type(error).__name__
    finally:
        R.write_json(evidence/'transition-result.json',result)
    return result


def run(args):
    transitions=[name for name in TRANSITIONS if not name.startswith('pre-utility-') or args.pre_utility_baseline] if args.transition=='all' else [args.transition]
    if args.transition=='utility-upgrades':
        transitions=[name for name in TRANSITIONS if not name.startswith('legacy-')]
    record=R.managed('stage',{'engine':str(args.engine.absolute()),'base_only':False,'quality':args.quality,
        'test_dependencies':[],'scenario':'scrap-transitions/'+args.quality,
        'reproduction':'python -B scripts/qc/scrap-recycling/transitions.py '+ ' '.join(sys.argv[1:])})
    record['harness_hash']=R.HARNESS_HASH
    result={'quality':args.quality,'run_id':record['run_id'],'overall_status':'failed','transitions':[]}
    try:
        for transition in transitions:
            case=run_case(args,record,transition)
            result['transitions'].append(case)
            print(json.dumps({'transition':transition,'overall_status':case['overall_status'],'error':case.get('error')}),flush=True)
            if case['overall_status']!='ok': break
        R.managed('validate',{'run_id':record['run_id']})
        if len(result['transitions'])==len(transitions) and all(r['overall_status']=='ok' for r in result['transitions']):
            result['overall_status']='ok'
    except Exception as error:
        result['error']=str(error) or type(error).__name__
    finally:
        R.write_json(Path(record['evidence'])/'transition-matrix.json',result)
        R.managed('finish',{'run_id':record['run_id'],'overall_status':result['overall_status'],'result':result})
        print(json.dumps(result))
    return result['overall_status']=='ok'


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--engine',type=Path,required=True)
    parser.add_argument('--baseline',type=Path,required=True)
    parser.add_argument('--pre-utility-baseline',type=Path)
    parser.add_argument('--quality',choices=['enabled','disabled'],required=True)
    parser.add_argument('--transition',choices=[*TRANSITIONS,'all','utility-upgrades'],required=True)
    raise SystemExit(0 if run(parser.parse_args()) else 1)
