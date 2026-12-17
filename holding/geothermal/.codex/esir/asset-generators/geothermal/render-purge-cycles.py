"""Render the retained purge turret with eight fixed facings and independent aim.

One camera covers every production pose. No model generation or gameplay edits.
Base pipes never rotate with the head; ownership trim remains a separate pass.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import subprocess
import time
import sys

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from render_quality import add_quality_arguments, append_quality_flags
parser=argparse.ArgumentParser(description=__doc__)
add_quality_arguments(parser,default='final')
parser.add_argument("--blender",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--prepared",type=Path,help="Preserved replacement derivative directory; legacy sources otherwise")
parser.add_argument("--pilot",action="store_true",help="Render 16 representative head samples before the complete 64-direction set")
parser.add_argument("--plan",action="store_true")
parser.add_argument("--resume",action="store_true",help="Resume an existing journalled replacement render with identical inputs")
parser.add_argument("--gpu-memory-policy",choices=('reserved','all-available'),default='reserved')
args=parser.parse_args()
quality_flags=[]
append_quality_flags(quality_flags,vars(args))
sys.path.insert(0,str(Path.home()/'.codex/skills/blender-nexus/scripts'))
from nexus_common import GpuLock, gpu_memory, gpu_memory_policy, write_json


def run_guarded(command,log,target):
    policy=gpu_memory_policy(args.gpu_memory_policy)
    lock=GpuLock()
    try:
        before=gpu_memory()
        if any(g['free']<policy['vram_headroom_gib']*1024**3 for g in before):
            raise RuntimeError('Insufficient memory for selected GPU policy')
        write_json(target/'resource-policy.json',{'policy':policy,'driver_before':before})
        return subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    finally:
        lock.close()


assert args.output.resolve().is_relative_to((ROOT/".factorio-qc/managed").resolve())
if args.prepared:
    prepared=args.prepared.resolve(); metadata=prepared/'prepared.json'; source=prepared/'prepared.blend'
    digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    record=json.loads(metadata.read_text())
    assert digest(source)==record['prepared_sha256'] and record['direction_count']==64
    directions=16 if args.pilot else 64
    def replacement_command(target,role,count,scale):
        return [str(args.blender),"--background","--factory-startup","--threads","6","--python-exit-code","1",
            "--python",str(HERE/"render-geothermal.py"),"--","--preset-blend",str(ROOT/"factorioRenderingPreset_v4.blend"),
            "--input",str(source),"--asset-name","purge-replacement","--asset-role",role,"--output-dir",str(target),
            "--passes","object,shadow"+(",mask" if role=="free-motion" else ""),*quality_flags,
            "--cycles-compute-device","auto","--cpu-threads","6","--frames",str(count),"--directions",str(count),"--animation-frames","1",
            "--initial-angle","0","--ortho-scale",str(scale),"--auto-ortho-max","16","--tile-size","64","--no-normalize",
            "--material-report","--footprint-tiles","2x3","--fail-framing-risk","--frame-journal"]
    jobs=[('base','base',8),('idle','free-motion',directions)]
    if args.plan:
        print(json.dumps({'source':str(source),'source_sha256':digest(source),'metadata_sha256':digest(metadata),
            'jobs':[{'name':name,'command':replacement_command(args.output/name,role,count,5)} for name,role,count in jobs],
            'preflight':'All 8 chassis and 64 head poses; shared origin/camera; preset lighting without legacy boosts'}))
        raise SystemExit(0)
    bound_files=[source,metadata,HERE/'render-geothermal.py',Path(__file__),HERE/'purge_render_journal.py',
                 ROOT/'factorioRenderingPreset_v4.blend',args.blender.resolve()]
    bound_files += [ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'/name for name in
                    ('render_factorio_preset.py','render_quality.py','render_resources.py','png_frames.py')]
    bindings={str(path):digest(path) for path in bound_files}
    identity={'bindings':bindings,'quality_flags':quality_flags,'directions':directions,
              'blender':str(args.blender.resolve()),'gpu_memory_policy':args.gpu_memory_policy}
    input_path=args.output/'render-inputs.json'
    if args.resume:
        assert input_path.is_file() and json.loads(input_path.read_text())==identity, 'Missing or changed render inputs; use fresh output'
    else:
        args.output.mkdir(parents=True,exist_ok=False)
        write_json(input_path,identity)
    results=json.loads((args.output/'results.json').read_text()) if (args.output/'results.json').exists() else []
    scales=[]
    def run(name,role,count,scale,preflight=False):
        assert all(digest(Path(path))==sha for path,sha in bindings.items()), 'Source changed during render'
        target=args.output/name
        previous=next((row for row in reversed(results) if row['role']==name),None)
        if previous and previous['exit_code']==0:
            manifest_path=target/'factorio-preset-render-manifest.json'
            assert digest(manifest_path)==previous['manifest_sha256'], 'Completed render manifest changed'
            if not preflight:
                from purge_render_journal import FrameJournal
                assert digest(target/'frame-journal.json')==previous['journal_sha256'], 'Completed frame journal changed'
                journal=json.loads((target/'frame-journal.json').read_text())
                folders=['Object','Shadow']+(['ColorMask'] if role=='free-motion' else [])
                assert not FrameJournal(target,journal['contract'],folders,range(1,count+1)).pending()
            return json.loads(manifest_path.read_text())
        target.mkdir(exist_ok=args.resume);start=time.time()
        command=replacement_command(target,role,count,scale)
        command += ['--preflight-only'] if preflight else ['--no-auto-ortho-scale']
        with (target/('blender-resume-'+str(time.time_ns())+'.log' if args.resume else 'blender.log')).open('w') as log:
            result=run_guarded(command,log,target)
        row={'role':name,'frames':count,'exit_code':result.returncode,'seconds':time.time()-start}
        if not result.returncode:
            row['manifest_sha256']=digest(target/'factorio-preset-render-manifest.json')
            if not preflight:row['journal_sha256']=digest(target/'frame-journal.json')
        with (args.output/'attempts.jsonl').open('a') as history:history.write(json.dumps(row)+'\n')
        results[:]=[old for old in results if old['role']!=name]
        results.append(row);write_json(args.output/'results.json',results);print(json.dumps(row),flush=True)
        if result.returncode:raise SystemExit(result.returncode)
        manifest=json.loads((target/'factorio-preset-render-manifest.json').read_text())
        assert manifest['preflight']['passed'] and manifest['preflight']['framing_checked_poses']==count
        return manifest
    for name,role,count in [('base','base',8),('head','free-motion',64)]:
        scales.append(run('preflight-'+name,role,count,5,True)['ortho_scale'])
    # Blender's compositor can round an odd absolute reduction target upward.
    # Use one even delivered canvas for both layers at exactly 64 pixels/tile,
    # retaining the all-pose envelope without changing sprite/world scale.
    scale=math.ceil(max(scales)*32)/32
    (args.output/'replacement-source.json').write_text(json.dumps({'bindings':bindings,'prepared':str(prepared),
        'direction_count':directions,'pilot':args.pilot,'ortho_scale':scale,'lighting':'preset-default'},indent=2)+'\n')
    for name,role,count in jobs:run(name,role,count,scale)
    raise SystemExit(0)
assert not args.pilot and not args.plan, 'Plan/pilot require the replacement derivative'
args.output.mkdir(parents=True,exist_ok=False)
sources={key:ROOT/"output/meshy/geothermal/purge-turret"/name for key,name in
    (("idle","idle.blend"),("attack","prepared.blend"))}
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
hashes={key:digest(path) for key,path in sources.items()}
renderer_hash=digest(HERE/"render-geothermal.py")
results=[]

def command(source,target,role,frames,directions,scale):
    return [str(args.blender),"--background","--factory-startup","--threads","6","--python-exit-code","1",
        "--python",str(HERE/"render-geothermal.py"),"--","--preset-blend",str(ROOT/"factorioRenderingPreset_v4.blend"),
        "--input",str(source),"--asset-name","purge-turret","--asset-role",role,"--output-dir",str(target),
        "--passes","object,shadow"+(",mask" if role!="base" else ""),*quality_flags,
        "--cycles-compute-device","cuda","--frames",str(frames),"--directions",str(directions),
        "--animation-frames",str(frames//directions),"--initial-angle","0","--ortho-scale",str(scale),
        "--auto-ortho-max","32","--tile-size","64","--no-normalize","--preset-world-strength-scale","3",
        "--preset-sun-energy-scale","1.15","--material-report","--footprint-tiles","3x3","--fail-framing-risk"]

preflight=args.output/"common-framing";preflight.mkdir()
with (preflight/"blender.log").open("w") as log:
    run_guarded(command(sources["attack"],preflight,"full",512,16,6)+["--preflight-only"],log,preflight).check_returncode()
framing=json.loads((preflight/"factorio-preset-render-manifest.json").read_text())
assert framing["preflight"]["passed"] and framing["preflight"]["framing_checked_poses"]==512
scale=framing["ortho_scale"]
for name,source,role,frames,directions in (("base","idle","base",8,8),
    ("idle","idle","free-motion",16,16),("attack","attack","free-motion",512,16)):
    assert digest(sources[source])==hashes[source] and digest(HERE/"render-geothermal.py")==renderer_hash
    target=args.output/name;target.mkdir();started=time.time()
    print(json.dumps({"role":name,"status":"rendering","frames":frames}),flush=True)
    with (target/"blender.log").open("w") as log:
        result=run_guarded(command(sources[source],target,role,frames,directions,scale)+["--no-auto-ortho-scale"],log,target)
    row={"role":name,"source_sha256":hashes[source],"exit_code":result.returncode,
        "seconds":time.time()-started,"frames":frames,"review":"pending complete frame and native composition review"}
    results.append(row);(args.output/"results.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(row),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
