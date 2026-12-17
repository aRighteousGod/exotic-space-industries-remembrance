"""Two private loopback clients qualify arrival agreement and saved continuation."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'scripts/qc/native-tests'))
import runner
from host_resources import cpu_policy,GpuLock,observe_memory,enforce_child


def main(output,port,engine):
    engine=engine.resolve()
    version=subprocess.run([str(engine),'--version'],capture_output=True,text=True,check=True,
        creationflags=subprocess.CREATE_NO_WINDOW).stdout
    if 'Version: 2.1.24 ' not in version or 'steam' in version.lower():
        raise ValueError('Two isolated identities require the licensed standalone Factorio 2.1.24 executable')
    cpu=cpu_policy();gpu_lock=GpuLock();observations=[observe_memory()]
    record=runner.managed('stage',{'quality':'enabled','base_only':False,'test_dependencies':[],
        'scenario':'arrival-effects/two-client-reload','engine':str(engine),
        'reproduction':subprocess.list2cmdline(['python',*sys.argv])})
    output.mkdir(parents=True,exist_ok=True);runner.write_json(output/'context.json',record)
    evidence=Path(record['evidence']);write=Path(record['write_data'])
    helper=Path(record['mutable']['esir-qc-native-tests']);main_mod=Path(record['mutable']['exotic-space-industries-remembrance'])
    children=[];streams=[];reports=[];started=time.time()
    result={'passed':False,'run_id':record['run_id'],'actual_clients':2,'engine':'2.1.24','cpu_policy':cpu}
    result['executable']={'path':str(engine),'version':version.strip(),
        'sha256':hashlib.sha256(engine.read_bytes()).hexdigest()}
    environment=os.environ.copy();environment.update(SteamAppId='427520',SteamGameId='427520')
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    def spawn(arguments,label):
        path=evidence/(label+'.log');stream=path.open('w',encoding='utf-8');streams.append(stream)
        process=subprocess.Popen([record['engine'],*map(str,arguments)],stdout=stream,stderr=subprocess.STDOUT,
            env=environment,startupinfo=startup,creationflags=subprocess.CREATE_NO_WINDOW|0x4000)
        enforce_child(process)
        children.append((process,path));return process
    def stop(process):
        if process.poll() is None:
            process.terminate()
            try:process.wait(timeout=15)
            except subprocess.TimeoutExpired:process.kill();process.wait(timeout=15)
        children[:]=[pair for pair in children if pair[0] is not process]
    def wait(predicate,label,timeout=420):
        deadline=time.monotonic()+timeout;last_memory=time.monotonic()
        while time.monotonic()<deadline:
            if time.monotonic()-last_memory>=5:
                for process,_ in children:enforce_child(process)
                observations.append(observe_memory());last_memory=time.monotonic()
            for process,path in children:
                text=path.read_text(errors='replace')
                if process.poll() is not None or any(s in text.lower() for s in (*runner.FATAL_MARKERS,'desynchronization','connection refused','userwiththatnamealreadyingame')):
                    raise RuntimeError(label+' failed: '+text[-3000:])
            value=predicate()
            if value:return value
            time.sleep(.25)
        raise TimeoutError(label)
    def matching(label,roots):
        paths=[root/'script-output/arrival-multiplayer'/f'{label}.json' for root in roots]
        if not all(path.exists() and path.stat().st_mtime>=started for path in paths):return False
        values=[json.loads(path.read_text()) for path in paths]
        assert values[0]['passed'] and all(value==values[0] for value in values),'Peer arrival reports disagree'
        assert values[0]['run_id']==record['run_id'] and values[0]['input_hash']==identity
        shutil.copy2(paths[0],evidence/f'{label}.json')
        reports.append({'label':label,'tick':values[0]['tick'],'matching_clients':len(roots)-1})
        return values[0]
    try:
        # Native server_save canonicalizes this parent instead of creating it.
        (write/'saves').mkdir(exist_ok=True)
        (main_mod/'lib/qc-arrival-multiplayer.lua').write_bytes((HERE/'multiplayer.lua').read_bytes())
        with (main_mod/'control.lua').open('a',encoding='utf-8') as stream:stream.write('\nrequire("lib/qc-arrival-multiplayer")\n')
        runner.write_json(helper/'info.json',{'name':'esir-qc-native-tests','version':'0.0.1','title':'Private arrival multiplayer',
            'author':'ESIR','factorio_version':'2.1','dependencies':['base = 2.1.24','exotic-space-industries-remembrance']})
        (helper/'control.lua').write_text('''script.on_init(function()
 if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true) end
end)
script.on_event(defines.events.on_player_joined_game,function() remote.call("esir-arrival-multiplayer","joined") end)
script.on_event(defines.events.on_tick,function(e) remote.call("esir-arrival-multiplayer","step",e.tick) end)
''',encoding='utf-8')
        cfg={'run_id':record['run_id'],'input_hash':'pending'}
        (helper/'arrival-mp-config.lua').write_text('return '+runner.lua(cfg))
        identity=runner.source_hash({'main':main_mod,'helper':helper})[0]
        cfg['input_hash']=identity;(helper/'arrival-mp-config.lua').write_text('return '+runner.lua(cfg))
        frozen,inputs=runner.source_hash({'main':main_mod,'helper':helper})
        runner.write_json(evidence/'inputs.json',{'identity':identity,'frozen':frozen,'files':inputs})
        settings=evidence/'server-settings.json'
        runner.write_json(settings,{'name':'Private ESIR arrival QC','description':'Two loopback clients',
            'visibility':{'public':False,'lan':False},'require_user_verification':False,'auto_pause':True,'autosave_interval':0})
        common=['--mod-directory',runner.native_path(record['mods']),'--disable-audio','--disable-migration-window']
        server_args=['--config',runner.native_path(record['config']),*common,'--server-settings',runner.native_path(settings),
            '--bind','127.0.0.1','--port',str(port)]
        peer_roots=[];peer_configs=[]
        for number in (1,2):
            directory=write/f'peer-{number}';directory.mkdir();peer_roots.append(directory)
            runner.write_json(directory/'player-data.json',{'service-username':f'ESIR.Arrival.QC.{number}'})
            data=Path(record['engine']).parents[2]/'data';config=directory/'config.ini'
            config.write_text(f'[path]\nread-data={data.as_posix()}\nwrite-data={directory.as_posix()}\n'
                '[general]\ncheck-updates=false\nlocale=en\n[graphics]\nfull-screen=false\n'
                'max-sprite-loading-threads=2\nvideo-memory-usage=low\ncache-sprite-atlas=true\nhalt-rendering-when-minimized=false\n')
            peer_configs.append(config)
        def connect(number,phase):
            return spawn(['--config',runner.native_path(peer_configs[number]),*common,'--window-size','800x600',
                '--force-graphics-preset','very-low','--mp-connect',f'127.0.0.1:{port}'],f'{phase}-peer-{number+1}')
        seed=Path(record['scratch'])/'arrival-mp-seed.zip'
        created=runner.run_process([record['engine'],'--config',runner.native_path(record['config']),*common,
            '--create',str(seed),'--map-gen-seed','17961'],evidence/'create.log',600)
        assert created['exit_code']==0 and not created['fatal'] and not created['timed_out']
        server=spawn([*server_args,'--start-server',str(seed)],'initial-server')
        wait(lambda:'Hosting game at' in (evidence/'initial-server.log').read_text(errors='replace'),'server startup')
        one=connect(0,'initial');wait(lambda:matching('first-client',[write,peer_roots[0]]),'first client')
        two=connect(1,'initial');wait(lambda:matching('checkpoint',[write,*peer_roots]),'two-client checkpoint')
        for label in ('both-clients','active'):
            if not matching(label,[write,*peer_roots]):raise RuntimeError('Missing peer report: '+label)
        checkpoint=write/'saves/arrival-mp-checkpoint.zip'
        def saved():
            if not checkpoint.exists():return False
            try:
                with zipfile.ZipFile(checkpoint) as archive:return archive.testzip() is None and 'Saving finished' in (evidence/'initial-server.log').read_text(errors='replace')
            except (OSError,zipfile.BadZipFile):return False
        wait(saved,'checkpoint publication',60)
        stop(one);stop(two);stop(server)
        result['checkpoint_sha256']=hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        shutil.copy2(checkpoint,output/'arrival-mp-checkpoint.zip')
        server=spawn([*server_args,'--start-server',str(checkpoint)],'reload-server')
        wait(lambda:'Hosting game at' in (evidence/'reload-server.log').read_text(errors='replace'),'reloaded server')
        one=connect(0,'reload');two=connect(1,'reload')
        wait(lambda:matching('rejoined',[write,*peer_roots]),'saved arrival continuation')
        wait(lambda:matching('complete',[write,*peer_roots]),'multiplayer cleanup')
        assert runner.source_hash({'main':main_mod,'helper':helper})[0]==frozen
        runner.managed('validate',{'run_id':record['run_id']})
        result['passed']=True
    except Exception as error:result['error']=str(error)
    finally:
        for process,_ in list(children):stop(process)
        for stream in streams:stream.close()
        result['gpu_memory_samples']=observations;gpu_lock.close()
        result.update(reports=reports,elapsed_seconds=time.time()-started)
        runner.write_json(output/'result.json',result);runner.write_json(evidence/'multiplayer-result.json',result)
        runner.managed('finish',{'run_id':record['run_id'],'overall_status':'ok' if result['passed'] else 'failed','result':result})
    print(json.dumps({k:v for k,v in result.items() if k!='gpu_memory_samples'},indent=2));return result['passed']


if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True);parser.add_argument('--port',type=int,default=34447)
    parser.add_argument('--engine',type=Path,required=True,help='Licensed standalone 2.1.24 executable; Steam overrides private peer identities')
    args=parser.parse_args();raise SystemExit(0 if main(args.output,args.port,args.engine) else 1)
