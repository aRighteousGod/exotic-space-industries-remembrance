"""Sequential missing-motion renders using retained alpha source revisions.

Supply an already registered managed output directory. No paid calls or parallel
Blender launches. Existing partial outputs are preserved and require a new batch
directory; never mix old lance frames with revised source inputs.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
from PIL import Image
from blender_process import run_blender

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from render_quality import resolve_quality

# User budget: seven of this workstation's eight cores (14 logical workers).
CPU_THREADS=14
CPU_RESERVE_PERCENT=12.5

def digest(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def render_arguments(args,row,prepared,target,role,scale,glow):
    return [str(args.blender),"--background","--factory-startup","--threads",str(CPU_THREADS),"--python-exit-code","1",
        "--python",str(HERE/"render-geothermal.py"),"--","--preset-blend",str(ROOT/"factorioRenderingPreset_v4.blend"),
        "--input",str(prepared),"--asset-name",row["name"],"--asset-role",role,"--output-dir",str(target),
        "--passes","object,shadow"+(",light-alpha" if role!="base" and glow else ""),"--quality",args.quality,
        "--cycles-compute-device","cuda","--cpu-threads",str(CPU_THREADS),"--cpu-reserve-percent",str(CPU_RESERVE_PERCENT),
        "--frames","4" if role=="base" else "128","--directions","4",
        "--animation-frames","1" if role=="base" else "32","--initial-angle","0",
        "--ortho-scale",str(scale),"--auto-ortho-max","32","--tile-size","64",
        "--no-normalize","--preset-world-strength-scale","3","--preset-sun-energy-scale","1.15",
        "--material-report","--footprint-tiles","x".join(str(v) for v in row["footprint"]),"--fail-framing-risk"]

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,required=True)
    parser.add_argument("--blender",type=Path,required=True)
    parser.add_argument("--quality",choices=("final","ultra"),default="final")
    parser.add_argument("--managed-run-id",help="Registered managed scratch owner, including capacity-selected overflow")
    parser.add_argument("--only",nargs="+")
    parser.add_argument("--source-overrides",type=Path,help="Explicit hash-bound corrected sources and footprints")
    parser.add_argument("--roles",nargs="+",choices=("base","motion"),default=["base","motion"],
        help="Render only the requested final roles; permits native base alignment before expensive motion")
    parser.add_argument("--plan",action="store_true")
    args=parser.parse_args()
    declaration=json.loads((HERE/"alpha-assets.json").read_text())
    overrides=json.loads(args.source_overrides.read_text()) if args.source_overrides else {}
    assert len(set(args.roles))==len(args.roles), "Duplicate render role"
    rows=[]
    for name,kind,revision in declaration["machines"]:
        if kind=="heat-pipe" or args.only and name not in args.only:continue
        old=ROOT/"output/meshy/geothermal"/name/revision/"factorio-preset-render-manifest.json"
        render=json.loads(old.read_text())
        source=Path(render["source"])
        if name=="cultivation-vessel":source=ROOT/"output/meshy/geothermal/cultivation-vessel/sealed-r3/prepared.blend"
        replacement=overrides.get(name)
        footprint=render["preflight"]["framing"]["footprint"]["tiles"]
        if replacement:
            assert set(replacement)=={'source','source_sha256','footprint'}
            source=Path(replacement['source'])
            assert digest(source)==replacement['source_sha256'], "Corrected source changed"
            footprint=replacement['footprint']
            assert len(footprint)==2 and all(isinstance(value,int) and value>0 for value in footprint)
        assert source.is_file(),source
        rows.append({"name":name,"source":str(source),"source_sha256":digest(source),
            "ortho_scale":max(render["ortho_scale"],7 if name=="cultivation-vessel" else 0),
            "footprint":footprint,
            "prior_manifest":str(old),"prior_manifest_sha256":digest(old)})
    if args.only:assert set(args.only)=={row["name"] for row in rows},"Unknown/static requested family"
    assert set(overrides)<={row['name'] for row in rows}, "Unused source override"
    assert args.roles==['base','motion'] or all(row['name']!='cultivation-vessel' for row in rows), "Cultivation requires its native full pass"
    shared=ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'
    inputs=[Path(__file__),HERE/'render-geothermal.py',HERE/'prepare-machinery-motion.py',HERE/'blender_process.py',
        HERE/'alpha-assets.json',ROOT/'factorioRenderingPreset_v4.blend',
        *[shared/name for name in ('render_factorio_preset.py','render_quality.py','render_resources.py','png_frames.py')]]
    bindings={str(path):digest(path) for path in inputs}
    if args.source_overrides:bindings[str(args.source_overrides.resolve())]=digest(args.source_overrides)
    plan={"rows":rows,"renderer_sha256":digest(HERE/"render-geothermal.py"),"bindings":bindings,
        "render_quality":resolve_quality({'quality':args.quality}),"gpu_backend":"CUDA","cpu_threads":CPU_THREADS,
        "cpu_reserve_percent":CPU_RESERVE_PERCENT,
        "directions":4,"motion_frames":32,"parallel_jobs":1,"roles":args.roles}
    if args.plan:
        print(json.dumps(plan,indent=2));return
    if args.managed_run_id:
        sys.path.insert(0,str(ROOT/'scripts'))
        from esir_qc_storage import dispatch
        managed=dispatch(ROOT,'status',{'run_id':args.managed_run_id})
        assert not managed['closed'] and not managed['view_released']
        assert managed['workflow']=='geothermal-machinery-motion' and managed['source_mode']=='read-only'
        registry=json.loads((ROOT/'.factorio-qc/housekeeping'/(args.managed_run_id+'.json')).read_text(encoding='utf-8-sig'))
        assert registry['status']=='running' and registry['task_open']
        assert Path(managed['evidence_root']).resolve()==(ROOT/registry['payload_path']).resolve()
        scratch=Path(managed['scratch_root']).resolve()
        marker=json.loads((scratch/'.esir-owner.json').read_text())
        assert marker['owner']==args.managed_run_id and marker['role']=='scratch'
        assert args.output.resolve().is_relative_to(scratch) and args.output.resolve()!=scratch
        plan['managed_storage']={key:managed[key] for key in ('run_id','scratch_root','evidence_root','estimate_bytes')}
    else:
        assert args.output.resolve().is_relative_to((ROOT/".factorio-qc/managed").resolve())
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/"plan.json").write_text(json.dumps(plan,indent=2))
    results=[]
    for row in rows:
        # A main-agent owned marker pauses admission between complete families,
        # allowing a priority pilot without overlapping Blender/GPU processes.
        pause=args.output.with_suffix(".pause")
        if pause.exists():
            print(json.dumps({"status":"paused-before-family","asset":row["name"],"marker":str(pause)}),flush=True)
        while pause.exists():time.sleep(2)
        assert all(digest(Path(path))==expected for path,expected in bindings.items()),"Batch implementation changed"
        assert digest(Path(row["source"]))==row["source_sha256"],"Source changed during batch"
        assert digest(Path(row["prior_manifest"]))==row["prior_manifest_sha256"],"Source manifest changed during batch"
        prepared=args.output/row["name"]/"prepared.blend"
        prepared.parent.mkdir(parents=True)
        run_blender([str(args.blender),"--background","--factory-startup","--threads",str(CPU_THREADS),"--python-exit-code","1",
            "--python",str(HERE/"prepare-machinery-motion.py"),"--","--input",row["source"],"--output",str(prepared)],
            cwd=ROOT,log_path=prepared.parent/"preparation.log",receipt_path=prepared.parent/"preparation-process.json",check=True)
        prepared_hash=digest(prepared)
        roles=json.loads(prepared.with_suffix(".json").read_text())
        glow=any(obj["object"].startswith("geo_glow_") for obj in roles["objects"])
        preflight=prepared.parent/"common-framing";preflight.mkdir()
        run_blender(render_arguments(args,row,prepared,preflight,"full",row["ortho_scale"],glow)+["--preflight-only"],
            cwd=ROOT,log_path=preflight/"blender.log",receipt_path=preflight/"process.json",check=True)
        framing=json.loads((preflight/"factorio-preset-render-manifest.json").read_text())
        assert framing["preflight"]["passed"] and framing["preflight"]["framing_checked_poses"]==128
        resources=framing['scene']['render_resources']
        assert resources['cycles_device']['selected']=='CUDA' and resources['cycles_device']['scene_device']=='GPU'
        assert not resources['cycles_device']['include_cpu'] and resources['cpu']['threads']==CPU_THREADS
        quality=framing['scene']['render_quality']
        assert all(quality[key]==value for key,value in plan['render_quality'].items()),"Resolved quality differs from plan"
        scale=framing["ortho_scale"];dimensions=None
        # Transparent chamber walls and the contained organism must share a
        # beauty pass: an opaque fixed holdout would hide the interior creature.
        for role in (("full",) if row["name"]=="cultivation-vessel" else args.roles):
            assert all(digest(Path(path))==expected for path,expected in bindings.items()),"Batch implementation changed"
            assert digest(prepared)==prepared_hash,"Prepared source changed during batch"
            assert digest(HERE/"render-geothermal.py")==plan["renderer_sha256"],"Renderer changed during batch"
            target=args.output/row["name"]/role;target.mkdir(parents=True)
            frames=4 if role=="base" else 128
            arguments=render_arguments(args,row,prepared,target,role,scale,glow)+["--no-auto-ortho-scale"]
            started=time.time()
            print(json.dumps({"asset":row["name"],"role":role,"status":"rendering"}),flush=True)
            result=run_blender(arguments,cwd=ROOT,log_path=target/"blender.log",receipt_path=target/"process.json")
            record={"asset":row["name"],"role":role,"exit_code":result.returncode,"seconds":time.time()-started,
                "path":str(target),"source_sha256":row["source_sha256"],"visual_acceptance":False}
            results.append(record);(args.output/"results.json").write_text(json.dumps(results,indent=2))
            print(json.dumps(record),flush=True)
            if result.returncode:raise SystemExit(result.returncode)
            manifest=json.loads((target/"factorio-preset-render-manifest.json").read_text())
            assert manifest["geothermal_source_sha256"]==prepared_hash and manifest["geothermal_asset_role"]==role
            assert manifest["frames"]==frames and manifest["directions"]==4 and manifest["preflight"]["passed"]
            assert manifest["ortho_scale"]==scale and not manifest["auto_ortho_scale"]
            assert all(manifest['scene']['render_quality'][key]==value for key,value in plan['render_quality'].items())
            resources=manifest['scene']['render_resources']
            assert resources['cycles_device']['selected']=='CUDA' and resources['cycles_device']['scene_device']=='GPU'
            assert not resources['cycles_device']['include_cpu'] and resources['cpu']['threads']==CPU_THREADS
            for folder in ["Object","Shadow"]+(["Light A"] if role!="base" and glow else []):
                images=sorted((target/folder).glob("[0-9][0-9][0-9][0-9].png"))
                assert [image.stem for image in images]==[f"{frame:04d}" for frame in range(1,frames+1)]
                for image in images:
                    with Image.open(image) as bitmap:
                        dimensions=dimensions or bitmap.size
                        assert bitmap.size==dimensions and bitmap.mode=="RGBA"
            record["inventory_verified"]=True;record["camera_scale"]=scale;record["resolution"]=dimensions
            (args.output/"results.json").write_text(json.dumps(results,indent=2))

if __name__=="__main__":main()
