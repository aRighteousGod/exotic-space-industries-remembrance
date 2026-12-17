"""Verify independent NeXus output, then render through ESIR's maintained preset."""
import argparse
import json
from pathlib import Path
import subprocess
import sys


def commands(args):
    repo=Path(__file__).resolve().parents[5]
    skill=Path(args.skill).expanduser().resolve()
    source=Path(args.input).resolve()
    manifest=json.loads(source.with_suffix('.json').read_text(encoding='utf8'))
    poses=len(manifest['poses'])
    thread_limit=min(14,int(manifest.get('resources',{}).get('cpu_threads',14)))
    if not manifest.get('independent') or poses<1:
        raise ValueError('Input is not an independent NeXus transfer')
    output=Path(args.output).resolve()
    verify=[sys.executable,str(skill/'scripts/nexus.py'),'verify','--blender',args.blender,
            '--input',str(source),'--output',str(output/'transfer-verification.json')]
    renderer=repo/'.codex/skills/meshy-blender-spritesheet/scripts/render_factorio_preset.py'
    render=[args.blender,'--background','--factory-startup','--disable-autoexec','--threads',str(thread_limit),
            '--python-exit-code','1','--python',str(renderer),'--',
            '--preset-blend',str(repo/'factorioRenderingPreset_v4.blend'),
            '--input',str(source),'--asset-name',args.asset_name,'--output-dir',str(output/'Render'),
            '--frames',str(poses),'--animation-frames',str(poses),'--directions','1',
            '--passes',args.passes,'--quality',args.quality,'--no-normalize','--fail-framing-risk',
            '--fps',str(manifest['fps']),'--fps-base',str(manifest['fps_base']),
            '--unit-scale',str(manifest['unit_scale']),
            '--initial-angle',str(args.initial_angle),'--ortho-scale',str(args.ortho_scale),
            '--cpu-reserve-percent','10','--cpu-threads',str(thread_limit),'--cycles-compute-device','auto']
    if getattr(args,'transparent_bounces',None) is not None:
        render.extend(['--transparent-bounces',str(args.transparent_bounces)])
    return [verify,render]


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--skill',default=str(Path.home()/'.codex/skills/blender-nexus'))
    parser.add_argument('--input',required=True)
    parser.add_argument('--output',required=True)
    parser.add_argument('--asset-name',required=True)
    parser.add_argument('--blender',default=r'C:\Program Files\Blender Foundation\Blender 5.3\blender.exe')
    parser.add_argument('--passes',default='object,shadow')
    parser.add_argument('--quality',choices=['smoke','final','ultra'],default='smoke')
    parser.add_argument('--gpu-memory-policy',choices=['reserved','all-available'],default='reserved',
                        help='Explicit authorized job override; all-available removes the desktop VRAM reserve')
    parser.add_argument('--initial-angle',type=float,default=90.0)
    parser.add_argument('--ortho-scale',type=float,default=6.0)
    parser.add_argument('--transparent-bounces',type=int,help='Explicit optional layered-effect ray budget; retained in the preset manifest')
    parser.add_argument('--plan',action='store_true')
    args=parser.parse_args()
    planned=commands(args)
    print(json.dumps({'commands':planned,'source_frames':json.loads(Path(args.input).with_suffix('.json').read_text())['source_frames']},indent=2))
    if args.plan:
        return
    output=Path(args.output).resolve()
    output.mkdir(parents=True,exist_ok=False)
    for index,command in enumerate(planned):
        sys.path.insert(0,str(Path(args.skill).expanduser()/'scripts'))
        from nexus_common import GpuLock, gpu_memory, gpu_memory_policy, write_json
        lock=GpuLock() if index==1 else None
        try:
            if index==1:
                memory=gpu_memory()
                write_json(output/'gpu-before.json',memory)
                policy=gpu_memory_policy(args.gpu_memory_policy)
                write_json(output/'resource-policy.json',policy)
                if any(g['free']<policy['vram_headroom_gib']*1024**3 for g in memory):
                    raise RuntimeError('Insufficient free VRAM for the 1 GiB desktop headroom')
            with (output/f'stage-{index}.log').open('w',encoding='utf8') as log:
                result=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT,check=False)
            if index==1:
                write_json(output/'gpu-after.json',gpu_memory())
        finally:
            if lock:
                lock.close()
        if result.returncode:
            raise SystemExit(f'Stage {index} failed; inspect {output}')
        if index==0 and not json.loads((output/'transfer-verification.json').read_text())['passed']:
            raise SystemExit('Transfer verification failed')


if __name__=='__main__':
    main()
