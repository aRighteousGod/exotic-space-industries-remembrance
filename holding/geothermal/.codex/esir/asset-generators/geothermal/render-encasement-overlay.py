"""Render the local translucent encasement pilot or its complete size inventory.

Run only through the main agent's sequential GPU queue. No paid generation or
shipping mutation. Native composition is required before promotion.
"""
import argparse
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--blender",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--full",action="store_true")
parser.add_argument("--animate",action="store_true",help="32-frame seated pulse within each rescue stage")
parser.add_argument("--sizes",type=int,nargs="+",choices=(2,3,5,9),help="Exact remaining source bands; one-tile uses the two-tile source")
args=parser.parse_args()
assert args.output.resolve().is_relative_to((ROOT/".factorio-qc/managed").resolve())
args.output.mkdir(parents=True,exist_ok=False)
sizes=args.sizes or ([2,3,5,9] if args.full else [3])
assert len(set(sizes))==len(sizes)
cycle=32 if args.animate else 1
results=[]
def run(script,arguments,label):
    started=time.time()
    with (args.output/(label+".log")).open("w") as log:
        result=subprocess.run([str(args.blender),"--background","--factory-startup","--threads","6",
            "--python-exit-code","1","--python",str(HERE/script),"--",*map(str,arguments)],
            cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    results.append({"job":label,"exit_code":result.returncode,"seconds":time.time()-started})
    (args.output/"results.json").write_text(json.dumps(results,indent=2)+"\n")
    print(json.dumps(results[-1]),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
bands=[]
for band in sizes:
    # Separate cameras avoid paying nine-tile raster cost for every small band.
    target=args.output if len(sizes)==1 else args.output/f"band-{band}"
    source=target/"prepared.blend";target.mkdir(parents=True,exist_ok=True)
    label="" if len(sizes)==1 else f"band-{band}-"
    run("prepare-encasement-overlay.py",["--output",source,"--sizes",band,"--animation-frames",cycle],label+"prepare")
    size=band*1.6
    run("render-geothermal.py",["--preset-blend",ROOT/"factorioRenderingPreset_v4.blend","--input",source,
        "--asset-name","encasement-upper","--output-dir",target/"render","--passes","object,shadow",
        "--quality","final","--samples","64","--cycles-compute-device","cuda","--frames",4*cycle,
        "--directions","1","--animation-frames",4*cycle,"--initial-angle","0",
        "--ortho-scale",size*1.8,"--auto-ortho-max","32","--tile-size","64","--no-normalize",
        "--preset-world-strength-scale","3","--preset-sun-energy-scale","1.15","--material-report",
        "--footprint-tiles",f"{size}x{size}","--fail-framing-risk"],label+"render")
    bands.append({"size":band,"source":str(target/"render"),"animation_frames":cycle})
    (args.output/"bands.json").write_text(json.dumps({"bands":bands},indent=2)+"\n")
