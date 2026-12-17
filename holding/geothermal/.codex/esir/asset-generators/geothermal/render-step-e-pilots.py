"""Sequential retained-source pilots. No paid requests or shipping mutations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

ROOT=Path(__file__).resolve().parents[4]
HERE=Path(__file__).resolve().parent
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--blender",type=Path,required=True)
parser.add_argument("--output",type=Path,required=True)
parser.add_argument("--only",nargs="+",help="Run only named families after a targeted correction")
args=parser.parse_args()
assert args.output.resolve().is_relative_to((ROOT/".factorio-qc/managed").resolve())
args.output.mkdir(parents=True,exist_ok=False)
results=[]

def run(script,arguments,label):
    path=args.output/(label+".log")
    began=time.time()
    with path.open("w") as log:
        result=subprocess.run([str(args.blender),"--background","--factory-startup","--threads","6","--python-exit-code","1",
            "--python",str(HERE/script),"--",*map(str,arguments)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    row={"job":label,"exit_code":result.returncode,"seconds":time.time()-began,"log":str(path)}
    results.append(row);(args.output/"results.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(row),flush=True)
    if result.returncode:raise SystemExit(result.returncode)

def render(source,name,size,frames=4,directions=4,glow=False,samples=24):
    target=args.output/name
    run("render-geothermal.py",["--preset-blend",ROOT/"factorioRenderingPreset_v4.blend","--input",source,
        "--asset-name",name,"--output-dir",target,"--passes","object,shadow"+(",light-alpha" if glow else ""),
        "--quality","final" if samples==64 else "smoke","--samples",samples,"--cycles-compute-device","cuda","--frames",frames,
        "--directions",directions,"--animation-frames",frames//directions,"--initial-angle","0",
        "--ortho-scale",size*1.8,"--auto-ortho-max","32","--tile-size","64","--no-normalize",
        "--preset-world-strength-scale","3","--preset-sun-energy-scale","1.15","--material-report",
        "--footprint-tiles",f"{size}x{size}","--fail-framing-risk"],name)

for name,size in (("siphon",3),("brood-loom",5),("furnace",4)):
    if args.only and name not in args.only:continue
    source=ROOT/"output/meshy/geothermal"/(name+"-textured.glb")
    prepared=args.output/name/"prepared.blend"
    run("prepare-bloom.py",["--source",source,"--output",prepared,"--asset",name,"--palette","mineral"],name+"-prepare")
    render(prepared,name,size,glow=name=="furnace")
if not args.only or "encasement" in args.only:
    kit=args.output/"encasement-kit/prepared.blend"
    run("prepare-encasement.py",["--source",ROOT/"output/meshy/geothermal/encasement-kit-textured.glb","--output",kit],"kit-prepare")
    envelopes=args.output/"encasement/prepared.blend"
    run("assemble-encasement.py",["--input",kit,"--output",envelopes],"kit-assemble")
    render(envelopes,"encasement",16,frames=16,directions=1,glow=True,samples=64)
if not args.only or "cultivation" in args.only:
    render(ROOT/"output/meshy/geothermal/cultivation-vessel/sealed-r3/prepared.blend","cultivation",5)
if not args.only or "scavenger" in args.only:
    source=ROOT/"output/meshy/geothermal/scavenger-textured.glb"
    prepared=args.output/"scavenger/seam.blend"
    run("prepare-bloom.py",["--source",source,"--output",prepared,"--asset","scavenger","--static"],"scavenger-prepare")
    mobile=args.output/"scavenger/animated"
    run("prepare-bloom-mobile.py",["--input",prepared,"--output",mobile,"--asset","scavenger"],"scavenger-mobile")
    render(mobile/"move.blend","scavenger",1,frames=16,directions=4,glow=True)
