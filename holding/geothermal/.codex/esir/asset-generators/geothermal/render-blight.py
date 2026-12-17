"""Sequential preparation/render of the four grounded Bloom variations."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--blender',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--plan',action='store_true')
args=parser.parse_args()
plan={'variants':4,'animation':False,'passes':['Object','Shadow','Light A'],
    'generator_sha256':hashlib.sha256((HERE/'prepare-blight.py').read_bytes()).hexdigest(),
    'renderer_sha256':hashlib.sha256((HERE/'render-geothermal.py').read_bytes()).hexdigest()}
if args.plan:
    print(json.dumps(plan));raise SystemExit(0)
assert args.output.resolve().is_relative_to(ROOT/'.factorio-qc/managed')
args.output.mkdir(parents=True,exist_ok=False)
(args.output/'plan.json').write_text(json.dumps(plan,indent=2)+'\n')
source=args.output/'prepared.blend'
jobs=[('prepare','prepare-blight.py',['--output',str(source)]),
    ('render','render-geothermal.py',['--preset-blend',str(ROOT/'factorioRenderingPreset_v4.blend'),
        '--input',str(source),'--asset-name','mantle-bloom-blight','--output-dir',str(args.output/'render'),
        '--passes','object,shadow,light-alpha','--quality','final','--samples','64','--cycles-compute-device','cuda',
        '--frames','4','--directions','1','--animation-frames','4','--initial-angle','0','--ortho-scale','2.4',
        '--auto-ortho-max','4','--tile-size','64','--no-normalize','--preset-world-strength-scale','3',
        '--preset-sun-energy-scale','1.15','--material-report','--footprint-tiles','1.1x1.6','--fail-framing-risk'])]
results=[]
for name,script,arguments in jobs:
    started=time.time()
    with (args.output/(name+'.log')).open('w') as log:
        result=subprocess.run([str(args.blender),'--background','--factory-startup','--threads','6',
            '--python-exit-code','1','--python',str(HERE/script),'--',*arguments],cwd=ROOT,
            stdout=log,stderr=subprocess.STDOUT)
    row={'job':name,'exit_code':result.returncode,'seconds':time.time()-started}
    results.append(row);(args.output/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    print(json.dumps(row),flush=True)
    if result.returncode:raise SystemExit(result.returncode)
