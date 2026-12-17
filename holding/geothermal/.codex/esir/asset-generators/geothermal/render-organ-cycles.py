"""Render the three reviewed stationary organic derivatives sequentially."""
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
parser.add_argument("--batch-root",type=Path,required=True)
args=parser.parse_args()
assert args.batch_root.resolve().is_relative_to((ROOT/".factorio-qc/managed").resolve())
results=[]
for name,size,revision in (("siphon",3,"r1"),("brood-loom",5,"r1"),("furnace",4,"r3")):
    source=args.batch_root/("remaining-pilots-"+revision)/name/"prepared.blend"
    target=args.batch_root/(name+"-final-r1")
    target.mkdir(parents=True,exist_ok=False)
    source_hash=hashlib.sha256(source.read_bytes()).hexdigest();started=time.time()
    command=[str(args.blender),"--background","--factory-startup","--threads","6","--python-exit-code","1",
        "--python",str(HERE/"render-geothermal.py"),"--","--preset-blend",str(ROOT/"factorioRenderingPreset_v4.blend"),
        "--input",str(source),"--asset-name",name,"--output-dir",str(target),
        "--passes","object,shadow"+(",light-alpha" if name=="furnace" else ""),"--quality","final","--samples","64",
        "--cycles-compute-device","cuda","--frames","32","--directions","1","--animation-frames","32",
        "--initial-angle","0","--ortho-scale",str(size*1.8),"--auto-ortho-max","32","--tile-size","64",
        "--no-normalize","--preset-world-strength-scale","3","--preset-sun-energy-scale","1.15",
        "--material-report","--footprint-tiles",f"{size}x{size}","--fail-framing-risk"]
    with (target/"blender.log").open("w") as log:
        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    record={"name":name,"source":str(source),"source_sha256":source_hash,"exit_code":result.returncode,
        "seconds":time.time()-started,"target":str(target),"review":"pending full-cycle review"}
    results.append(record);(args.batch_root/"organ-cycle-results.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(record),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
