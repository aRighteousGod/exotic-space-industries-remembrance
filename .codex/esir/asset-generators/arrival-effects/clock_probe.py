"""Small base-only native rendered calibration, independent of ESIR artwork."""
import json,os,shutil,subprocess,sys,time
from pathlib import Path
from PIL import Image,ImageDraw
HERE=Path(__file__).resolve().parent;REPO=HERE.parents[3]
sys.path.insert(0,str(REPO/'scripts/qc/native-tests'))
import runner
from host_resources import cpu_policy,GpuLock,observe_memory,enforce_child

cpu_policy();lock=GpuLock();samples=[observe_memory()]
record=runner.managed('stage',{'engine':None,'base_only':True,'quality':'disabled','test_dependencies':[],
    'scenario':'arrival-effects/native-clock-calibration','reproduction':'python -B .codex/esir/asset-generators/arrival-effects/clock_probe.py'})
output=REPO/'output/arrival-effects/production-v1/clock-calibration';output.mkdir(exist_ok=True)
runner.write_json(output/'context.json',record)
helper=Path(record['mutable']['esir-qc-native-tests']);evidence=Path(record['evidence']);write=Path(record['write_data'])
worker=None;result={'passed':False,'run_id':record['run_id']}
try:
    (helper/'control.lua').write_bytes((HERE/'clock_probe.lua').read_bytes())
    runner.write_json(helper/'info.json',{'name':'esir-qc-native-tests','version':'0.0.1','title':'Clock calibration','author':'ESIR','factorio_version':'2.1','dependencies':['base = 2.1.24']})
    atlas=Image.new('RGBA',(256,144),(0,0,0,255));draw=ImageDraw.Draw(atlas)
    for frame in range(144):
        x=frame%16*16;y=frame//16*16
        for bit in range(9):
            if frame&(1<<bit):
                left=x+2+bit%3*4;top=y+2+bit//3*4;draw.rectangle((left,top,left+3,top+3),fill='white')
    atlas.save(helper/'clock.png')
    (helper/'data.lua').write_text('data:extend{{type="animation",name="esir-arrival-clock-0",filename="__esir-qc-native-tests__/clock.png",width=16,height=16,frame_count=144,line_length=16,animation_speed=1}}')
    common=['--config',runner.native_path(record['config']),'--mod-directory',runner.native_path(record['mods']),'--disable-audio','--disable-migration-window']
    seed=Path(record['scratch'])/'clock.zip'
    created=runner.run_process([record['engine'],*common,'--create',str(seed)],evidence/'create.log',120)
    assert created['exit_code']==0 and not created['fatal']
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    environment=os.environ.copy();environment.update(SteamAppId='427520',SteamGameId='427520')
    with (evidence/'clock.log').open('w') as log:
        worker=subprocess.Popen([record['engine'],*common,'--load-game',str(seed),'--window-size','800x600','--force-graphics-preset','very-low'],stdout=log,stderr=log,env=environment,startupinfo=startup,creationflags=0x4000)
        enforce_child(worker);started=time.monotonic();last=started;report=write/'script-output/clock-probe/report.json'
        while not report.exists() and worker.poll() is None and time.monotonic()-started<300:
            if time.monotonic()-last>5:enforce_child(worker);samples.append(observe_memory());last=time.monotonic()
            if any(x in (evidence/'clock.log').read_text(errors='replace').lower() for x in runner.FATAL_MARKERS):break
            time.sleep(.25)
        if not report.exists():raise RuntimeError('Clock calibration did not finish')
        time.sleep(2);worker.terminate();worker.wait(timeout=15);worker=None
    captures=write/'script-output/clock-probe';shutil.copytree(captures,evidence/'clock-probe')
    rows=json.loads(report.read_text())['observations']
    for row in rows:
        with Image.open(write/'script-output'/row['path']) as image:
            row['decoded']=sum(1<<bit for bit in range(9) if sum(image.convert('RGB').getpixel((32+bit%3*16,32+bit//3*16)))/3>127)
    runner.write_json(output/'decoded.json',rows)
    result.update(passed=True,observations=len(rows),gpu_samples=samples)
finally:
    if worker is not None and worker.poll() is None:worker.terminate();worker.wait(timeout=15)
    lock.close();runner.write_json(output/'result.json',result);runner.write_json(evidence/'result.json',result)
    runner.managed('finish',{'run_id':record['run_id'],'overall_status':'ok' if result['passed'] else 'failed','result':result})
print(json.dumps({k:v for k,v in result.items() if k!='gpu_samples'}))
