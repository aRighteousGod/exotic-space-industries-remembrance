"""Render prepared, verified FLIP families through the existing Factorio preset."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from render_quality import add_quality_arguments, append_quality_flags
parser=argparse.ArgumentParser(description=__doc__)
add_quality_arguments(parser,default='final')
parser.add_argument('--blender',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--sources',type=Path,required=True,help='Prepared FLIP family directory; rejected procedural lobes are not regenerated')
parser.add_argument('--families',default='spine,particle,splash')
parser.add_argument('--plan',action='store_true')
args=parser.parse_args()
if args.transparent_bounces is None:
    args.transparent_bounces=64
quality_flags=[]
append_quality_flags(quality_flags,vars(args))
args.sources=args.sources.resolve();args.output=args.output.resolve();args.blender=args.blender.resolve()
assert args.output.resolve().is_relative_to(ROOT/'.factorio-qc/managed')
jobs=[];bindings={}
families=args.families.split(',')
assert families and len(set(families))==len(families) and set(families)<= {'spine','particle','splash'}
for family,extent in (('spine',2.5),('particle',3.5),('splash',6)):
    if family not in families:continue
    declaration=json.loads((args.sources/(family+'.json')).read_text())
    frames=declaration['frames']
    assert frames==32 or frames==5 and declaration.get('pilot'), 'Only declared pilot or complete cycles may render'
    bindings[family]={'sources':str(args.sources),'declaration_sha256':hashlib.sha256((args.sources/(family+'.json')).read_bytes()).hexdigest(),
        'blend_sha256':declaration['output_sha256']}
    assert declaration['output_sha256']==hashlib.sha256((args.sources/(family+'.blend')).read_bytes()).hexdigest()
    assert not (args.output/family).exists() and not (args.output/(family+'.log')).exists(), 'Use a new render revision'
    jobs.append((family,HERE/'render-geothermal.py',[
        '--preset-blend',str(ROOT/'factorioRenderingPreset_v4.blend'),
        '--input',str(args.sources/(family+'.blend')),'--asset-name','purge-foam-'+family,
        '--output-dir',str(args.output/family),'--passes','object,shadow',*quality_flags,
        '--cycles-compute-device','auto','--cpu-threads','6','--frames',str(frames),'--directions','1',
        '--animation-frames',str(frames),'--initial-angle','0','--ortho-scale',str(extent),
        '--auto-ortho-max','8','--tile-size','48','--no-normalize',
        '--material-report','--footprint-tiles',f'{extent}x{extent}','--fail-framing-risk']))
if args.plan:
    print(json.dumps({'jobs':[(n,str(p),a) for n,p,a in jobs]}));raise SystemExit(0)
args.output.mkdir(parents=True,exist_ok=True)
if (args.output/'render-source.json').exists():
    assert json.loads((args.output/'render-source.json').read_text())['sources']==str(args.sources), 'Resume requires the same immutable source directory'
(args.output/'render-source.json').write_text(json.dumps({'sources':str(args.sources.resolve()),
    'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})+'\n')
results=json.loads((args.output/'results.json').read_text()) if (args.output/'results.json').exists() else []
for name,script,arguments in jobs:
    (args.output/(name+'-source.json')).write_text(json.dumps(bindings[name],indent=2)+'\n')
    start=time.time()
    with (args.output/(name+'.log')).open('w') as log:
        run=subprocess.run([str(args.blender),'--background','--factory-startup','--threads','6',
            '--python-exit-code','1','--python',str(script),'--',*arguments],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
    row={'job':name,'exit_code':run.returncode,'seconds':time.time()-start};results.append(row)
    (args.output/'results.json').write_text(json.dumps(results,indent=2)+'\n');print(json.dumps(row),flush=True)
    if run.returncode:raise SystemExit(run.returncode)
