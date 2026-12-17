"""Sequential final/ultra render launcher with explicit device selection."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).parent
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_common import GpuLock,gpu_memory

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True)
    parser.add_argument('--families',required=True)
    parser.add_argument('--quality',choices=('final','ultra'),default='final')
    parser.add_argument('--device',choices=('gpu','cpu'),default='gpu')
    parser.add_argument('--wait-for-gpu',action='store_true')
    parser.add_argument('--catalogue',type=Path,default=HERE/'catalogue.json')
    parser.add_argument('--presentation',choices=('contrast','faceted'),default='contrast')
    parser.add_argument('--kinds',default='body,flight,tracer,residue')
    parser.add_argument('--source',type=Path)
    parser.add_argument('--resume',action='store_true')
    args=parser.parse_args();root=Path(args.root).resolve()
    catalogue_path=args.catalogue.resolve()
    catalogue=json.loads(catalogue_path.read_text())
    renderer=HERE/('render_faceted.py' if args.presentation=='faceted' else 'render.py')
    if catalogue.get('presentation','contrast')!=args.presentation:
        raise ValueError('Catalogue and renderer presentation differ')
    snapshot=root/'catalogue.json'
    if snapshot.exists() and snapshot.read_bytes()!=catalogue_path.read_bytes():
        raise ValueError('Use a fresh root for a different catalogue')
    snapshot.write_bytes(catalogue_path.read_bytes())
    environment=dict(os.environ,ESIR_BULLET_CATALOGUE=str(snapshot),ESIR_BULLET_KINDS=args.kinds)
    kinds=args.kinds.split(',')
    if not set(kinds)<= {'body','flight','tracer','residue'}:raise ValueError('Unknown render kind')
    source=(args.source or root/'source/independent.blend').resolve()
    selected=args.families.split(',')
    families=[next(f for f in catalogue['families'] if f['key']==key) for key in selected]
    resolution=catalogue.get('render_resolution',128)
    for family in families:
        key=family['key'];output=root/'renders-r2'/key
        if output.exists():
            receipt_path=root/(key+'-render-receipt.json')
            if args.resume and receipt_path.exists():
                receipt=json.loads(receipt_path.read_text())
                assert receipt['exit_code']==0 and receipt['catalogue_sha256']==hashlib.sha256(snapshot.read_bytes()).hexdigest()
                assert receipt['generator_sha256']==hashlib.sha256(renderer.read_bytes()).hexdigest()
                if family.get('effect_revision'):
                    assert receipt['effect_generator_sha256']==hashlib.sha256((HERE/'vivid_effects.py').read_bytes()).hexdigest()
                print(json.dumps({'family':key,'reused_completed_render':True}),flush=True)
                continue
            raise FileExistsError('Use a fresh render revision: '+str(output))
        counts={'flight':family.get('flight_frames',8),'tracer':6}
        if family['residue']:counts['residue']=12
        if catalogue.get('separate_body'):counts['body']=8
        frames=2*sum(count for kind,count in counts.items() if kind in kinds)
        command=[r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',
            '--background','--factory-startup','--disable-autoexec','--threads','14','--python-exit-code','1',
            '--python',str(renderer),'--','--preset-blend',str(ROOT/'factorioRenderingPreset_v4.blend'),
            '--input',str(source),'--asset-name',key,'--output-dir',str(output),
            '--frames',str(frames),'--animation-frames',str(frames),'--directions','1','--passes','object',
            '--quality',args.quality,'--no-normalize','--fail-framing-risk','--fps','60','--initial-angle','0',
            '--ortho-scale','3.2','--resolution',str(resolution),'--cpu-threads','14','--cpu-reserve-percent','10',
            '--cycles-compute-device','cpu' if args.device=='cpu' else 'auto']
        if args.device=='gpu' and args.wait_for_gpu:
            while True:
                observed=gpu_memory()
                # Keep the 1 GiB reserve plus 256 MiB for these small effect scenes.
                ready=all(g['free']>=1280*1024**2 for g in observed)
                (root/'gpu-wait.json').write_text(json.dumps({'family':key,'time':time.time(),
                    'state':'ready' if ready else 'waiting','gpu':observed},indent=2)+'\n')
                if ready:break
                time.sleep(5)
        lock=GpuLock();started=time.time()
        record={'family':key,'command':command,'started':started,
            'generator_sha256':hashlib.sha256(renderer.read_bytes()).hexdigest(),
            'shared_renderer_sha256':hashlib.sha256((HERE/'render.py').read_bytes()).hexdigest(),
            'catalogue_sha256':hashlib.sha256(snapshot.read_bytes()).hexdigest(),
            'presentation':args.presentation,
            'gpu_before':gpu_memory(),'cpu_corender':False,'quality':args.quality,'requested_device':args.device}
        if family.get('effect_revision'):
            record['effect_generator_sha256']=hashlib.sha256((HERE/'vivid_effects.py').read_bytes()).hexdigest()
        try:
            if args.device=='gpu' and any(g['free']<1024**3 for g in record['gpu_before']):
                raise RuntimeError('VRAM headroom below 1 GiB')
            with (root/(key+'-r2-render.log')).open('w') as log:
                child=subprocess.run(command,cwd=ROOT,env=environment,stdout=log,stderr=subprocess.STDOUT)
            record['exit_code']=child.returncode
            record['elapsed_seconds']=time.time()-started;record['gpu_after']=gpu_memory()
        except Exception as error:
            record.update(exit_code=None,error=str(error),elapsed_seconds=time.time()-started)
            (root/(key+'-blocked-render.json')).write_text(json.dumps(record,indent=2)+'\n')
            raise
        finally:lock.close()
        (root/(key+'-render-receipt.json')).write_text(json.dumps(record,indent=2)+'\n')
        if record['exit_code']:raise RuntimeError('Render failed: '+key)
        manifest=json.loads((output/'factorio-preset-render-manifest.json').read_text())
        if not manifest['preflight']['passed']:raise RuntimeError('Framing rejected: '+key)
        if manifest['quality']!=args.quality:raise RuntimeError('Render quality mismatch: '+key)
        print(json.dumps({'family':key,'quality':args.quality,'frames':frames,'seconds':record['elapsed_seconds']}),flush=True)

if __name__=='__main__':main()
