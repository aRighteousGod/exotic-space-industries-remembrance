"""Managed, disposable graphical review and frame benchmark of the shipping art."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time
import zipfile

HERE=Path(__file__).resolve().parent
REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'scripts/qc/native-tests'))
from runner import managed,native_path,run_process,write_json,source_hash
from host_resources import cpu_policy,GpuLock,observe_memory,enforce_child,run_gpu_worker


def review(output,benchmark=False,motion_only=False,packed=None,focus=None,audio=None):
    if audio is not None and packed is None:
        raise ValueError("Candidate audio needs its matching artwork pack")
    if focus and (not packed or benchmark or motion_only):
        raise ValueError("A focused capture needs a staged pack and graphical review")
    cpu=cpu_policy();gpu_lock=GpuLock();observations=[observe_memory()]
    profile=json.loads((REPO/'.codex/esir/factorio-development.json').read_text())
    record=managed('stage',{'engine':None,'base_only':False,'quality':'enabled','test_dependencies':[],
        'scenario':'arrival-effects/'+('motion-benchmark' if motion_only else 'frame-benchmark' if benchmark else 'graphical-review'),
        'reproduction':'python -B .codex/esir/asset-generators/arrival-effects/native_review.py --output '+str(output)+(' --motion-only' if motion_only else ' --benchmark' if benchmark else '')+(' --packed '+str(packed) if packed else '')+(' --focus '+focus if focus else '')})
    output.mkdir(parents=True,exist_ok=True)
    write_json(output/'context.json',record)
    evidence=Path(record['evidence']);write=Path(record['write_data'])
    main=Path(record['mutable']['exotic-space-industries-remembrance'])
    helper=Path(record['mutable']['esir-qc-native-tests'])
    result={'run_id':record['run_id'],'status':'failed','benchmark':benchmark,'motion_only':motion_only,'evidence':str(evidence),'cpu_policy':cpu}
    worker=None
    try:
        # A fresh profile has no save folder; native auto_save needs its parent.
        (write/'saves').mkdir(exist_ok=True)
        # Each mutation is confined to the managed private source view.
        runtime=main/'lib/arrival-effects.lua'
        old=runtime.read_text(encoding='utf-8')
        needle='local player = game.get_player(record.player_index)'
        if old.count(needle)!=1: raise ValueError('Arrival validity hook changed; requalify review adapter')
        runtime.write_text(old.replace(needle,'local player = (storage.arrival_review_actors or {})[record.player_index] or game.get_player(record.player_index)'),encoding='utf-8')
        control=main/'control.lua'
        control.write_text(control.read_text(encoding='utf-8')+'\n'+(HERE/'review_bridge.lua').read_text(),encoding='utf-8')
        (helper/'control.lua').write_bytes((HERE/'review_control.lua').read_bytes())
        detail_views=[]
        spacing,shot_width,shot_height=12,1536,512
        from PIL import Image,ImageDraw
        if packed is not None:
            packed=Path(packed).resolve(strict=True)
            manifest=json.loads((packed/'manifest.json').read_bytes())
            duration=manifest['master_frames']
            if not manifest['complete_variant_set'] or duration!=max(v.get('frames',288) for v in manifest['variants']):
                raise ValueError('Native comparison needs a complete staged arrival set')
        else:
            shipping=(main/'lib/arrival-effects-manifest.lua').read_text()
            duration=max(map(int,re.findall(r'\bframes\s*=\s*(\d+)',shipping)))
        if not 255<duration<=510:
            raise ValueError('The graphical clock requires two native animation segments')
        capture_frames=next(v.get('frames',288) for v in manifest['variants'] if v['name']==focus) if focus else duration
        for part,(start,count) in enumerate(((0,255),(255,duration-255))):
            atlas=Image.new('RGBA',(256,((count+15)//16)*16),(0,0,0,255));draw=ImageDraw.Draw(atlas)
            for index in range(count):
                frame=start+index;x=index%16*16;y=index//16*16
                for bit in range(9):
                    if frame&(1<<bit):
                        left=x+2+(bit%3)*4;top=y+2+(bit//3)*4
                        draw.rectangle((left,top,left+3,top+3),fill=(255,255,255,255))
            atlas.save(helper/f'arrival-clock-{part}.png')
        (helper/'data.lua').write_text('''for part=0,1 do
 data:extend{{type="animation",name="esir-arrival-clock-"..part,
  filename="__esir-qc-native-tests__/arrival-clock-"..part..".png",width=16,height=16,
  frame_count=part==0 and 255 or SECOND_SEGMENT_LENGTH,line_length=16,animation_speed=1}}
end
'''.replace('SECOND_SEGMENT_LENGTH',str(duration-255)))
        write_json(helper/'info.json',{'name':'esir-qc-native-tests','version':'0.0.1','title':'Private arrival artwork review',
            'author':'ESIR','factorio_version':'2.1','dependencies':['base = '+record['engine_version'],'exotic-space-industries-remembrance']})
        if packed is not None:
            sys.path.insert(0,str(REPO/'scripts/art/arrival-spectral'))
            from native_clips import capture_layout,detail_capture_size
            spacing,shot_width,shot_height=capture_layout(manifest)
            for i,variant in enumerate(manifest['variants'],1):
                size=detail_capture_size(variant)
                if size:
                    detail_views.append(f'{{index={i},size={size}}}')
            shutil.copyfile(packed/'arrival-effects-manifest.lua',main/'lib/arrival-effects-manifest.lua')
            from pack import current_media_paths
            prototypes=current_media_paths((packed/'arrival-effects-prototypes.lua').read_text(encoding='utf-8'))
            if audio:
                sample=Path(audio).resolve(strict=True)
                needle='ei_sounds_8_path .. "arrival-effects/'+sample.name+'"'
                if prototypes.count(needle)!=1:
                    raise ValueError('Selected audio does not match a single arrival sound')
                target=helper/'sounds'/sample.name
                target.parent.mkdir(exist_ok=True)
                shutil.copyfile(sample,target)
                prototypes=prototypes.replace(needle,'"__esir-qc-native-tests__/sounds/'+sample.name+'"')
                result['staged_audio_sha256']=hashlib.sha256(target.read_bytes()).hexdigest()
            source_prefix='ei_graphics_8_path .. "graphics/arrival-effects/'
            prototypes=prototypes.replace('ei_graphics_7_path .. "graphics/arrival-effects/',source_prefix)
            if source_prefix not in prototypes: raise ValueError('Unrecognized staged arrival asset paths')
            (main/'prototypes/arrival-effects.lua').write_text(prototypes.replace(source_prefix,'"__esir-qc-native-tests__/graphics/arrival-effects/'),encoding='utf-8')
            for variant in manifest['variants']:
                for layer in variant['layers']:
                    for stripe in layer['stripes']:
                        source=(packed/stripe['file']).resolve(strict=True)
                        rel=source.relative_to(packed)
                        if hashlib.sha256(source.read_bytes()).hexdigest()!=stripe['sha256']:
                            raise ValueError('Staged stripe hash mismatch: '+str(rel))
                        target=helper/'graphics/arrival-effects'/rel
                        target.parent.mkdir(parents=True,exist_ok=True)
                        shutil.copyfile(source,target)
            result['staged_manifest_sha256']=hashlib.sha256((packed/'manifest.json').read_bytes()).hexdigest()
        (helper/'review-config.lua').write_text('return {benchmark='+str(benchmark).lower()
            +',walkout='+str(packed is not None and not benchmark).lower()
            +(',focus='+str(next(i for i,v in enumerate(manifest['variants'],1) if v['name']==focus)) if focus else '')
            +f',spacing={spacing},shot_width={shot_width},shot_height={shot_height},duration={duration},capture_frames={capture_frames}'
            +',details={'+','.join(detail_views)+'}}\n')
        fingerprint,files=source_hash({'main':main,'helper':helper})
        write_json(evidence/'review-inputs.json',{'sha256':fingerprint,'files':files,
            'clock_atlas_sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in helper.glob('arrival-clock-*.png')}})
        common=['--config',native_path(record['config']),'--mod-directory',native_path(record['mods']),
            '--disable-migration-window','--window-size','1280x720','--graphics-quality','medium',
            '--video-memory-usage','low','--single-thread-loading']
        # The selected smoke save is read-only. All saves/captures use the private profile.
        seed=REPO/profile['smoke_save']
        environment=os.environ.copy();environment.update(SteamAppId='427520',SteamGameId='427520')
        if motion_only:
            performance=(output/'motion-perf-statistics.csv').resolve()
            command=[record['engine'],*common,'--disable-audio','--benchmark-graphics',str(seed),
                '--benchmark-ticks','1800','--benchmark-runs','1','--output-perf-stats',str(performance)]
            process=run_gpu_worker(command,evidence/'motion-benchmark.log',600,observations)
            result['process']=process
            if process['exit_code'] or process['fatal'] or process['timed_out']:raise RuntimeError('Native motion benchmark failed')
            shutil.copy2(write/'script-output/arrival-review/peak.json',output/'peak.json')
            result['peak']=json.loads((output/'peak.json').read_text())
            if len(result['peak']['snapshot']['records'])!=16 or result['peak']['snapshot']['handles']!=80:
                raise RuntimeError('Motion benchmark did not contain sixteen complete arrivals')
            if not performance.exists() or not performance.stat().st_size:
                raise RuntimeError('Native graphics run produced no requested performance statistics')
            result['performance_file']=str(performance)
        elif benchmark:
            # Retain a native mid-effect save so the uncapped frame test measures
            # sixteen overlapping rituals, rather than an empty seed-save frame.
            startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
            peak=write/'saves/_autosave-arrival-peak.zip'
            with (evidence/'peak-prepare.log').open('w',encoding='utf-8') as log:
                worker=subprocess.Popen([record['engine'],*common,'--disable-audio','--load-game',str(seed)],
                    stdout=log,stderr=subprocess.STDOUT,env=environment,startupinfo=startup,creationflags=0x4000)
                enforce_child(worker)
                started=time.monotonic();last_memory=started;ready=False
                while worker.poll() is None and time.monotonic()-started<600:
                    if time.monotonic()-last_memory>=5:
                        enforce_child(worker);observations.append(observe_memory());last_memory=time.monotonic()
                    if peak.exists():
                        try:
                            with zipfile.ZipFile(peak) as archive:ready=archive.testzip() is None
                        except (OSError,zipfile.BadZipFile):pass
                        if ready:break
                    tail=(evidence/'peak-prepare.log').read_text(errors='replace')[-10000:]
                    if any(x in tail.lower() for x in ('error while running','error util.cpp','error atlasbuilder')):
                        raise RuntimeError('Native peak-scene preparation failed')
                    time.sleep(.5)
                if not ready:raise RuntimeError('Native peak save did not complete')
                worker.terminate();worker.wait(timeout=15);worker=None
            shutil.copy2(peak,evidence/'arrival-peak.zip')
            shutil.copy2(write/'script-output/arrival-review/peak.json',evidence/'peak.json')
            # The managed closeout retires binary scratch. Retain this selected
            # native benchmark input in the protected production evidence.
            shutil.copy2(peak,output/'arrival-peak.zip')
            shutil.copy2(evidence/'peak.json',output/'peak.json')
            result['peak']=json.loads((evidence/'peak.json').read_text())
            if len(result['peak']['snapshot']['records'])!=16 or result['peak']['snapshot']['handles']!=80:
                raise RuntimeError('Peak benchmark must contain sixteen complete five-handle arrivals')
            result['peak_sha256']=hashlib.sha256((evidence/'arrival-peak.zip').read_bytes()).hexdigest()
            static=run_gpu_worker([record['engine'],*common,'--disable-audio','--benchmark-frame',str(evidence/'arrival-peak.zip'),
                '--benchmark-ticks','1200','--benchmark-runs','1'],evidence/'peak-frame-benchmark.log',600,observations)
            result['static_peak_process']=static
            if static['exit_code'] or static['fatal'] or static['timed_out']:raise RuntimeError('Native peak frame benchmark failed')
            command=[record['engine'],*common,'--disable-audio','--benchmark-graphics',str(seed),
                '--benchmark-ticks','1800','--benchmark-runs','1','--benchmark-ignore-paused']
            process=run_gpu_worker(command,evidence/'frame-benchmark.log',600,observations)
            result['process']=process
            if process['exit_code'] or process['fatal'] or process['timed_out']: raise RuntimeError('Native frame benchmark failed')
        else:
            command=[record['engine'],*common,'--load-game',str(seed)]
            startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
            with (evidence/'graphical.log').open('w',encoding='utf-8') as log:
                worker=subprocess.Popen(command,stdout=log,stderr=subprocess.STDOUT,env=environment,startupinfo=startup,creationflags=0x4000)
                enforce_child(worker)
                started=time.monotonic();last_memory=started;report=write/'script-output/arrival-review/report.json'
                while worker.poll() is None and time.monotonic()-started<900:
                    if time.monotonic()-last_memory>=5:
                        enforce_child(worker);observations.append(observe_memory());last_memory=time.monotonic()
                    if report.exists():
                        data=json.loads(report.read_text())
                        if data.get('complete') and data.get('frames')==capture_frames:
                            time.sleep(3);break
                    tail=(evidence/'graphical.log').read_text(errors='replace')[-10000:]
                    if any(x in tail.lower() for x in ('error while running','error util.cpp','error atlasbuilder')):
                        raise RuntimeError('Native graphical review failed; inspect graphical.log')
                    time.sleep(.5)
                if not report.exists(): raise RuntimeError('Graphical review did not produce its completion report')
                result['report']=json.loads(report.read_text())
                if not result['report'].get('complete'): raise RuntimeError('Incomplete graphical report')
                if worker.poll() is None:worker.terminate();worker.wait(timeout=15)
                worker=None
            captures=write/'script-output/arrival-review'
            shutil.copytree(captures,evidence/'rendered')
            result['captures']=len(list((evidence/'rendered').rglob('*.png')))
            from verify_native import verify
            result['rendered_verification']=verify(evidence/'rendered',output/'sheets',duration,capture_frames)
            if not result['rendered_verification']['passed']:raise RuntimeError('Rendered frame-clock verification failed')
            if focus:
                from native_clips import walkout_qualifies
                ctx={c['name']:c for c in result['report']['contexts']}
                for name in ('factory-walkout','factory-night-walkout'):
                    if not walkout_qualifies(ctx[name]['walkout']):
                        raise ValueError('Unqualified native walk: '+name)
                seams=ctx['factory-day']['segment_checks']
                required={(i,l['name'],l['offset']+d) for i,v in enumerate(manifest['variants'],1)
                          for l in v['layers'] if l['name'].endswith('-01') for d in (-1,0,1)}
                if {(r['variant'],r['layer'],r['elapsed']) for r in seams}!=required or len(seams)!=len(required):
                    raise ValueError('Incomplete temporal segment checks')
                for series in ('animation','night','walkout','night-walkout'):
                    frames_path=captures/series
                    if sorted(p.name for p in frames_path.glob('*.png'))!=[f'{i:04d}.png' for i in range(1,capture_frames+1)]:
                        raise ValueError('Incomplete capture: '+series)
                    shutil.copytree(frames_path,output/'captures'/series)
                result['focus']=focus
            elif packed is not None:
                sys.path.insert(0,str(REPO/'scripts/art/arrival-spectral'))
                from native_clips import export_native_clips
                result['native_clips']=export_native_clips(evidence/'rendered',output/'clips',result['report'],manifest)
        if source_hash({'main':main,'helper':helper})[0]!=fingerprint: raise RuntimeError('Private source changed during review')
        managed('validate',{'run_id':record['run_id']})
        result['status']='ok'
    except Exception as error:
        result['error']=str(error)
    finally:
        if worker is not None and worker.poll() is None:worker.terminate();worker.wait(timeout=15)
        result['gpu_memory_samples']=observations
        gpu_lock.close()
        write_json(output/'result.json',result)
        write_json(evidence/'review-result.json',result)
        result['housekeeping']=managed('finish',{'run_id':record['run_id'],'overall_status':result['status'],'result':result})
        write_json(output/'result.json',result)
    print(json.dumps({k:v for k,v in result.items() if k not in ('report','housekeeping','gpu_memory_samples')},indent=2))
    return result['status']=='ok'


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--benchmark',action='store_true')
    p.add_argument('--motion-only',action='store_true',help='Collect explicit native frame statistics during the normal-view animation run')
    p.add_argument('--packed',type=Path,help='Verify these staged stripes in the private native view.')
    p.add_argument('--focus',choices=('witness-engine','palimpsest','black-suture'),
                   help='Retain one arrival over machinery at 1x, day and night, standing and walking.')
    p.add_argument('--audio',type=Path,help='Stage this selected replacement OGG beside its matching art.')
    args=p.parse_args();raise SystemExit(0 if review(args.output,args.benchmark or args.motion_only,args.motion_only,args.packed,args.focus,args.audio) else 1)
