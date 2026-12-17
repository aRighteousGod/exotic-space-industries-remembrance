"""Render both full directional cycles from the independently reviewed scar pilot."""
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
for action in ("move","attack"):
    source=args.batch_root/"remaining-pilots-r4/scavenger/animated"/(action+".blend")
    target=args.batch_root/("scavenger-"+action+"-final-r4")
    target.mkdir(parents=True,exist_ok=False)
    source_hash=hashlib.sha256(source.read_bytes()).hexdigest();started=time.time()
    command=[str(args.blender),"--background","--factory-startup","--threads","6","--python-exit-code","1",
        "--python",str(HERE/"render-geothermal.py"),"--","--preset-blend",str(ROOT/"factorioRenderingPreset_v4.blend"),
        "--input",str(source),"--asset-name","scavenger-"+action,"--output-dir",str(target),
        "--passes","object,shadow,light-alpha","--quality","final","--samples","64",
        "--cycles-compute-device","cuda","--frames","256","--directions","16","--animation-frames","16",
        "--initial-angle","0","--ortho-scale","1.8","--auto-ortho-max","32","--tile-size","128",
        "--no-normalize","--preset-world-strength-scale","3","--preset-sun-energy-scale","1.15",
        "--material-report","--footprint-tiles","1x1","--fail-framing-risk"]
    with (target/"blender.log").open("w") as log:
        result=subprocess.run(command,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    record={"action":action,"source":str(source),"source_sha256":source_hash,"exit_code":result.returncode,
        "seconds":time.time()-started,"target":str(target),"review":"pending complete cycle review"}
    results.append(record);(args.batch_root/"scavenger-scar-cycle-results.json").write_text(json.dumps(results,indent=2))
    print(json.dumps(record),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
