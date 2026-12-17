"""Render all density candidates from the same meshes, and retain frame/bake receipts."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor

os.environ["OPENBLAS_NUM_THREADS"] = "1"
os.environ["OMP_NUM_THREADS"] = "1"
import numpy as np
from PIL import Image

from choreography import VARIANTS
from render_geometry import LAYERS, MATERIALS, build_layers
import particle_smoke

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
ISO = np.sqrt(.5)
AXES = np.array([[1,0,0],[0,ISO,-ISO],[0,ISO,ISO]], dtype=np.float32)
V1 = REPO / ".codex/esir/asset-generators/arrival-effects"


def signature(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compiler(build):
    build.mkdir(parents=True, exist_ok=True)
    source = HERE / "ComparisonRaster.cs"
    target = build / ("comparison-raster-" + signature(source)[:14] + ".exe")
    if not target.is_file():
        csc = Path(os.environ["WINDIR"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([str(csc), "/nologo", "/optimize+", "/out:"+str(target), str(source)], check=True)
    return target


def write_json(path, data):
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(data, indent=2)+"\n", encoding="utf-8")
    tmp.replace(path)


def read_exact(stream, count):
    data=stream.read(count)
    if len(data)!=count:
        raise RuntimeError(f"Comparison renderer closed early ({len(data)} of {count} bytes)")
    return data


def read_layer(worker, geometry):
    dest = worker.stdin
    if geometry is None:
        dest.write(struct.pack("<i",0))
    else:
        vertices, faces, indices, smooth = geometry
        dest.write(struct.pack("<ii",len(vertices),len(faces)))
        for arr in [vertices, faces, indices, smooth]:
            dest.write(np.ascontiguousarray(arr).data)
    dest.flush()
    left,top,w,h=struct.unpack("<4i",read_exact(worker.stdout,16))
    result=Image.new("RGBA",(672,672))
    if w and h:
        tile=Image.frombytes("RGBA",(w,h),read_exact(worker.stdout,w*h*4))
        result.paste(tile,(left,top))
    return result


def candidate(task):
    root, exe, density, particle_count, name, frames, choreography, destination = task
    start=time.monotonic()
    key=str(particle_count) if particle_count else f"{density}x"
    expected=particle_count or 540*density
    cache=root/"nexus"/key
    native=json.loads((cache/"receipt.json").read_text())
    if native["peak"]!=expected or native["state"]!="complete":
        raise ValueError("Unqualified native source: "+str(cache))
    all_frames = list(range(1,native["frames"]+1))
    frames = frames or all_frames
    if min(frames)<1 or max(frames)>native["frames"]:
        raise ValueError("Requested poses exceed the native take")
    full = frames == all_frames
    output = destination or root/("comparison" if full else "inspection")/key/name
    output.mkdir(parents=True,exist_ok=True)
    for layer in LAYERS:
        (output/layer).mkdir(exist_ok=True)
    meta=output/"render-manifest.json"
    hashes={p:signature(HERE/p) for p in ("choreography.py","render_geometry.py","ComparisonRaster.cs","compare.py")}
    hashes[choreography.name]=signature(choreography)
    hashes["particle_smoke.py"]=signature(HERE/"particle_smoke.py")
    spec=importlib.util.spec_from_file_location("spectral_comparison_take",choreography)
    artwork=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(artwork)
    if hasattr(artwork,"bind_native"):
        artwork.bind_native(cache)
        hashes["liquid.json"]=signature(cache/"liquid.json")
        hashes["fluid-recipe.json"]=signature(cache/native["run"]/"recipe.json")
        hashes["suture_layout.py"]=signature(choreography.with_name("suture_layout.py"))
    previous=json.loads(meta.read_text()) if meta.exists() else {}
    identical=previous.get("input_hashes")==hashes and previous.get("native_hash")==native.get("sha256")
    if identical and previous.get("state")=="complete" and [r["frame"] for r in previous["rendered"]]==frames:
        if all((output/l/f"{f:04d}.png").is_file() for f in frames for l in LAYERS):
            return str(output)
    with np.load(cache/"particles.npz") as z:
        offsets,ids,pos,age=[z[k] for k in ("offsets","ids","positions","age")]
    if (len(offsets)!=native["frames"]+1 or offsets[0]!=0 or offsets[-1]!=len(ids)
            or np.diff(offsets).min()<0 or np.diff(offsets).max()!=expected):
        raise ValueError("Particle archive and qualified population disagree: "+str(cache))
    palette=np.asarray([(*c,*values) for c,*values in MATERIALS.values()],np.float32)
    worker=subprocess.Popen([str(exe)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                            creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    report=dict(state="running",variant=name,density=density,frames=native["frames"],fps=60,
                particle_count=particle_count,input_hashes=hashes,native_hash=native.get("sha256"),peak=native["peak"],
                method="Orthographic 2x software triangle raster, same meshes and materials as Cycles; local lighting approximation",
                rendered=[], layers=list(LAYERS))
    write_json(meta,report)
    try:
        worker.stdin.write(struct.pack("<i",len(palette)))
        worker.stdin.write(palette.data)
        for f in frames:
            a,b=offsets[f-1:f+1]
            begin=time.monotonic()
            geom=artwork.arrival_frame(name,f,density,ids[a:b],pos[a:b],age[a:b])
            parts=build_layers(geom,AXES)
            smoke=particle_smoke.field(geom.get("smoke",[]))
            bounds={}
            for layer in LAYERS:
                im=read_layer(worker,parts[layer])
                opacity=geom.get("layer_opacity",{}).get(layer,1)
                if opacity<1:
                    im.putalpha(im.getchannel("A").point(lambda a:round(a*opacity)))
                if layer=="ground" and smoke is not None:
                    cloud=particle_smoke.comparison_image(smoke)
                    cloud.alpha_composite(im)
                    im=cloud
                bounds[layer]=im.getchannel("A").getbbox()
                target=output/layer/f"{f:04d}.png"
                im.save(target.with_suffix(".part"),format="PNG",compress_level=2)
                target.with_suffix(".part").replace(target)
            report["rendered"].append(dict(frame=f,seconds=round(time.monotonic()-begin,4),
                                           native_points=int(b-a),bounds=bounds))
            if len(report["rendered"])%24==0:
                write_json(meta,report)
        worker.stdin.close()
        if worker.wait(timeout=10)!=0:
            raise RuntimeError("Comparison renderer exited with an error")
        report["state"]="complete"
        report["wall_seconds"]=time.monotonic()-start
    except BaseException as exc:
        report.update(state="failed",error=repr(exc))
        raise
    finally:
        if worker.poll() is None:
            worker.kill()
            worker.wait()
        write_json(meta,report)
    return str(output)


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,default=REPO/"output/arrival-effects/spectral-v2")
    population=ap.add_mutually_exclusive_group(required=True)
    population.add_argument("--density",type=int,choices=(1,4,8,16),nargs="+")
    population.add_argument("--particle-count",type=int,choices=(64000,128000,143720))
    ap.add_argument("--variant",choices=VARIANTS,nargs="+",default=VARIANTS)
    ap.add_argument("--output",type=Path,help="Fresh output for a single choreography revision.")
    ap.add_argument("--choreography",type=Path,default=HERE/"choreography.py")
    ap.add_argument("--frames",type=int,nargs="+")
    ap.add_argument("--workers",type=int,choices=(1,2,3,4),default=3)
    args=ap.parse_args()
    sys.path.insert(0,str(V1))
    from host_resources import cpu_policy
    cpu_policy()
    exe=compiler(args.root/"tools")
    tasks=[(args.root,exe,n,args.particle_count,v,args.frames,args.choreography.resolve(),args.output)
           for n in (args.density or [None]) for v in args.variant]
    if args.output and len(tasks)!=1:
        ap.error("--output requires exactly one variant and population")
    if len(tasks)==1:
        print(candidate(tasks[0]),flush=True)
        return
    with ProcessPoolExecutor(min(args.workers,len(tasks))) as pool:
        for path in pool.map(candidate,tasks):
            print(path,flush=True)


if __name__=="__main__":
    main()
