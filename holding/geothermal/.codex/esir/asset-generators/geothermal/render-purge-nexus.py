"""Render a verified purge presentation derivative with bound inputs and receipts."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--quality',choices=('smoke','final','ultra'),required=True)
    parser.add_argument('--gpu-memory-policy',choices=('reserved','all-available'),default='reserved')
    parser.add_argument('--ortho-scale',type=float,required=True)
    parser.add_argument('--passes',default='object')
    parser.add_argument('--transparent-bounces',type=int,default=64)
    parser.add_argument('--preset-world-strength-scale',type=float,default=1.,
        help='Explicit non-emissive preset fill comparison; recorded with the render command')
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    if not math.isfinite(args.preset_world_strength_scale) or args.preset_world_strength_scale<0:
        parser.error('--preset-world-strength-scale must be finite and non-negative')
    source,output=args.input.resolve(),args.output.resolve()
    if not source.is_relative_to(ROOT/'output') or not output.is_relative_to(ROOT/'output') or output.exists():
        raise ValueError('Use a retained task source and fresh output revision inside repository output')
    verification=source.with_name(source.stem+'-verification.json')
    receipt=json.loads(verification.read_text())
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    manifest=source.with_suffix('.json')
    if (not receipt['passed'] or receipt.get('neXus_loaded') is not False
            or receipt.get('input_sha256')!=sha(source) or receipt.get('manifest_sha256')!=sha(manifest)):
        raise ValueError('Need complete clean verification bound to this source and manifest')
    prepared=json.loads(manifest.read_text())
    if prepared.get('resources',{}).get('cpu_threads',0) not in range(1,7):
        raise ValueError('Purge preparation must carry the six-worker limit or a stricter one')
    skill=Path.home()/'.codex/skills/blender-nexus'
    options=argparse.Namespace(skill=str(skill),input=str(source),output=str(output),
        asset_name='geothermal-purge-'+source.stem,passes=args.passes,quality=args.quality,
        blender=r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe',initial_angle=0.,
        ortho_scale=args.ortho_scale,transparent_bounces=args.transparent_bounces)
    commands=runpy.run_path(str(ROOT/'.codex/skills/esir-asset-pipeline/scripts/nexus/run_nexus.py'))['commands'](options)
    commands[1][commands[1].index('--python')+1]=str(HERE/'render-purge-nexus-preset.py')
    # A purge family is reviewed against an explicit common native envelope.
    # Reject clipping before frames render; never silently enlarge that camera.
    commands[1].append('--no-auto-ortho-scale')
    commands[1].extend(['--preset-world-strength-scale',str(args.preset_world_strength_scale)])
    sys.path.insert(0,str(skill/'scripts'))
    from nexus_common import GpuLock,gpu_memory,gpu_memory_policy,write_json
    policy=gpu_memory_policy(args.gpu_memory_policy)
    if args.plan:
        print(json.dumps({'command':commands[1],'policy':policy,'source':str(source),'poses':len(prepared['poses'])}))
        return
    output.mkdir(parents=True)
    write_json(output/'source-verification.json',{'receipt':str(verification),'receipt_sha256':sha(verification),**receipt})
    write_json(output/'command.json',commands[1])
    write_json(output/'resource-policy.json',policy)
    binder=HERE/'bind-purge-nexus-render.py'
    subprocess.run([sys.executable,'-B',str(binder),'admit','--render',str(output),'--preparation',str(manifest)],check=True)
    lock=GpuLock()
    try:
        before=gpu_memory()
        write_json(output/'gpu-before.json',before)
        if any(g['free']<policy['vram_headroom_gib']*1024**3 for g in before):
            raise RuntimeError('Insufficient GPU memory for selected job policy')
        with (output/'render.log').open('w',encoding='utf8') as log:
            result=subprocess.run(commands[1],stdout=log,stderr=subprocess.STDOUT,check=False)
        write_json(output/'render-result.json',{'exit_code':result.returncode,'gpu_after':gpu_memory(),'policy':policy})
        if result.returncode:
            raise SystemExit(result.returncode)
        subprocess.run([sys.executable,'-B',str(binder),'complete','--render',str(output)],check=True)
    finally:
        lock.close()


if __name__=='__main__':
    main()
