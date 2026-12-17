"""Prepare sparse original-image placement comparisons, never motion acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
output=args.output.resolve()
assert output.is_relative_to(ROOT/'output') and output.is_dir()
audit=json.loads((output/'audit.json').read_text())
assert audit['run']==args.run and audit['status']=='success' and not audit['failed_checks']
captures=ROOT/'output/meshy/geothermal/native-review'/args.run
sources=[]
for variant,offset in ((4,'0.75'),(5,'1.5')):
    frames=[]
    for context in (1,2):
        for age in (24,32,40,48,64,96):
            path=captures/f'onset-{context}-{variant}-{age:03d}.png'
            frames.append({'path':str(path),'sample':len(frames),'duration':'1',
                'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
    path=output/f'offset-{offset}-tiles-sparse-placement.json'
    path.write_text(json.dumps({'fps':1,'frames':frames,'scope':
        'Sparse placement samples: E ages24/32/40/48/64/96 then SE; one-second inspection holds are NOT native motion timing'},indent=2)+'\n')
    sources.append({'kind':'sequence','path':str(path)})
request={'action':'prepare','name':'PLACEMENT ONLY: 0.75 tile LEFT | 1.5 tiles RIGHT; sparse E then SE samples',
    'sources':sources,'offsets':[0,0]}
(output/'openrv-prepare.json').write_text(json.dumps(request,indent=2)+'\n')
print(json.dumps({'request':str(output/'openrv-prepare.json'),'samples_per_source':12,
    'seek_index':11,'scope':'Placement only; no continuous-motion acceptance'}))
