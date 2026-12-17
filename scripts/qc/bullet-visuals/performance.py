"""Private native 100-turret plus minigun benchmarks; no screenshots in timing runs."""
from pathlib import Path
import csv
import hashlib
import importlib.util
import json
import os
import re
import statistics
import sys
import threading
from graphics_observer import observe

ROOT=Path(__file__).resolve().parents[3];HERE=Path(__file__).resolve().parent
OUTPUT=ROOT/'output/bullet-visuals/production-r1'
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner

def run(fidelity):
    record=runner.managed('stage',{'engine':None,'base_only':False,'quality':'enabled','scenario':'bullet-visuals-performance/'+fidelity,
        'reproduction':'python scripts/qc/bullet-visuals/performance.py '+fidelity})
    evidence=Path(record['evidence']);write=Path(record['write_data']);helper=Path(record['mutable']['esir-qc-native-tests']);main=Path(record['mutable']['exotic-space-industries-remembrance'])
    print(json.dumps({'run_id':record['run_id'],'fidelity':fidelity,'stage':'registered'}),flush=True)
    result={'run_id':record['run_id'],'fidelity':fidelity,'overall_status':'failed','scene':'100 gun turrets plus one electric Gatling turret',
        'engine_version':'2.1.24','screenshots_during_timing':False,'headless_samples':3,'benchmark_ticks':3600}
    try:
        selected=runner.read_json(Path(record['mods'])/'mod-list.json')
        info=runner.read_json(helper/'info.json');info['dependencies']=['base = 2.1.24']+['? '+m['name'] for m in selected['mods'] if m['enabled'] and m['name'] not in ('base',info['name'])]
        runner.write_json(helper/'info.json',info)
        spec=importlib.util.spec_from_file_location('bullet_stage',ROOT/'scripts/qc/bullet-visuals/adapter.py')
        module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        result['staged_assets']=module.stage(ROOT,main,helper,{'fidelity':fidelity,'ballistic':True,'quality':'enabled'})
        (helper/'control.lua').write_bytes((HERE/'performance.lua').read_bytes())
        (helper/'performance-config.lua').write_text('return '+runner.lua({'run_id':record['run_id'],'fidelity':fidelity})+'\n')
        with (helper/'data.lua').open('a') as stream:stream.write('''
for _,r in ipairs{{"gun-turret","esir-bullet-perf-gun"},{"ei-gatling-turret","esir-bullet-perf-minigun"}} do
 local p=table.deepcopy(data.raw["ammo-turret"][r[1]]);p.name=r[2];p.inventory_size=10;p.minable=nil;data:extend{p}
end
data:extend{{type="electric-energy-interface",name="esir-bullet-perf-power",flags={"not-on-map"},
 energy_source={type="electric",buffer_capacity="1GJ",usage_priority="primary-output"},energy_production="1GW",energy_usage="0W",
 picture={filename="__core__/graphics/empty.png",width=1,height=1},collision_box={{0,0},{0,0}},selection_box={{0,0},{0,0}}}}
''')
        frozen,inputs=runner.source_hash({'main':main,'helper':helper});runner.write_json(evidence/'inputs.json',{'sha256':frozen,'files':inputs})
        common=['--config',runner.native_path(record['config']),'--mod-directory',runner.native_path(record['mods']),'--disable-audio','--disable-migration-window']
        seed=Path(record['scratch'])/'seed.zip'
        mapgen=write/'map-gen-settings.json';runner.write_json(mapgen,{'seed':271828})
        result['map_seed']=271828
        process=runner.run_process([record['engine'],*common,'--create',seed,'--map-gen-settings',mapgen],evidence/'create.log',600)
        if process['exit_code'] or process['fatal']:raise RuntimeError('Performance seed creation failed')
        settings=write/'server-settings.json';runner.write_json(settings,{'name':'Private bullet performance','description':'Managed fixed firing scene','visibility':{'public':False,'lan':False},'require_user_verification':False,'auto_pause':False,'autosave_interval':0})
        save=write/'saves/bullet-performance.zip'
        save.parent.mkdir(exist_ok=True)
        process=runner.run_process([record['engine'],*common,'--start-server',seed,'--server-settings',settings,'--bind','127.0.0.1','--port','34449'],evidence/'warmup.log',600,save)
        if not process['checkpoint_verified']:raise RuntimeError('Performance checkpoint missing')
        ready=runner.read_json(write/'script-output/bullet-performance-ready.json');assert ready['inventory']['population']==101
        result['ready']=ready;result['save_sha256']=hashlib.sha256(save.read_bytes()).hexdigest()
        print(json.dumps({'run_id':record['run_id'],'stage':'warmup-complete','population':ready['inventory']['population']}),flush=True)
        timing=evidence/'headless.log'
        process=runner.run_process([record['engine'],*common,'--benchmark',save,'--benchmark-ticks','3600','--benchmark-runs','3','--benchmark-verbose','all'],timing,600)
        if process['exit_code'] or process['fatal']:raise RuntimeError('Headless benchmark failed')
        runs=[];current=[];columns=None
        for line in timing.read_text(errors='replace').splitlines():
            values=[v.strip() for v in next(csv.reader([line]))]
            if 'wholeUpdate' in values and 'tick' in values:
                if current:runs.append(current);current=[]
                columns=values;continue
            if columns and re.match(r'^\s*t?\d+,',line):
                tick=int(values[0].removeprefix('t'))
                if current and tick<=current[-1][0]:runs.append(current);current=[]
                current.append((tick,float(values[columns.index('wholeUpdate')])/1e6))
        if current:runs.append(current)
        assert len(runs)==3 and all(len(r)==3600 for r in runs)
        # Discard the first 600 replay ticks from each equal sample.
        result['headless_mean_ms']=[statistics.mean(v for _,v in r[600:]) for r in runs]
        result['headless_p95_ms']=[sorted(v for _,v in r[600:])[2849] for r in runs]
        ending=runner.read_json(write/'script-output/bullet-performance-end.json');assert ending['shots']>0
        result['ending']=ending
        print(json.dumps({'run_id':record['run_id'],'stage':'headless-complete','mean_ms':result['headless_mean_ms']}),flush=True)
        stats=evidence/'graphics.csv'
        for marker in ('bullet-performance-warm.json','bullet-performance-end.json'):
            (write/'script-output'/marker).unlink(missing_ok=True)
        stop=threading.Event();observer=threading.Thread(target=observe,args=(record,stop),daemon=True);observer.start()
        previous_environment={key:os.environ.get(key) for key in ('SteamAppId','SteamGameId')}
        os.environ.update(SteamAppId='427520',SteamGameId='427520')
        try:
            process=runner.run_process([record['engine'],*common,'--benchmark-graphics',save,'--benchmark-ticks','3600','--benchmark-runs','1',
                '--window-size','1920x1080','--graphics-quality','high','--video-memory-usage','low','--output-perf-stats',stats],evidence/'graphics.log',600)
        finally:
            stop.set();observer.join(timeout=10)
            for key,value in previous_environment.items():
                if value is None:os.environ.pop(key,None)
                else:os.environ[key]=value
        if process['exit_code'] or process['fatal'] or not stats.exists():raise RuntimeError('Graphics benchmark failed')
        runner.verify_engine_log(record,evidence/'graphics.log')
        warm=write/'script-output/bullet-performance-warm.json'
        assert warm.exists() and warm.stat().st_mtime>=process['started']
        graphical_end=write/'script-output/bullet-performance-end.json'
        assert graphical_end.exists() and graphical_end.stat().st_mtime>=process['started']
        result['graphics_ending']=runner.read_json(graphical_end)
        assert result['graphics_ending']['viewer'], 'Graphics benchmark has no positioned player viewport'
        capture=runner.read_json(evidence/'graphics-observation.json');assert capture['passed'],capture
        capture.update(sha256=hashlib.sha256(stats.read_bytes()).hexdigest(),clean_exit=process['exit_code'])
        spec=importlib.util.spec_from_file_location('native_graphics_stats',ROOT/'scripts/qc/native_graphics_stats.py')
        parser=importlib.util.module_from_spec(spec);spec.loader.exec_module(parser)
        result['graphics_capture']=capture;result['graphics_summary']=parser.summarize(stats,capture)
        result['graphics_stats']=str(stats);result['graphics_zoom']=2**(-7/3);result['graphics_warmup_ticks']=600
        if runner.source_hash({'main':main,'helper':helper})[0]!=frozen:raise RuntimeError('Source changed during benchmark')
        runner.managed('validate',{'run_id':record['run_id']})
        result['overall_status']='ok'
    except Exception as error:result['error']=str(error)
    finally:
        runner.write_json(evidence/'result.json',result)
        runner.write_json(OUTPUT/(fidelity+'-performance.json'),result)
        result['housekeeping']=runner.managed('finish',{'run_id':record['run_id'],'overall_status':result['overall_status'],'result':result})
        print(json.dumps({k:result.get(k) for k in ('run_id','fidelity','overall_status','error','headless_mean_ms')}),flush=True)
    return result['overall_status']=='ok'

if __name__=='__main__':
    for fidelity in (sys.argv[1:] or ['off','lean','standard']):
        if fidelity not in ('off','lean','standard'):raise ValueError(fidelity)
        if not run(fidelity):raise SystemExit(1)
