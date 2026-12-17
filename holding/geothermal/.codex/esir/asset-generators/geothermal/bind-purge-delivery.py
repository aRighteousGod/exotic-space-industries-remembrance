"""Bind the measured spray registration and reliable cosmetic landing correction."""
import argparse
import copy
import hashlib
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
ALLOWED={'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
    'scripts/qc/geothermal-presentation/purge-data.lua',
    'scripts/qc/geothermal-presentation/render.py',
    'scripts/qc/geothermal-presentation/visual-purge-directions.lua'}

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--spine-offset',type=float,nargs=2,required=True)
    parser.add_argument('--native-probe',required=True)
    args=parser.parse_args()
    assert all(math.isfinite(v) and abs(v)<=2 for v in args.spine_offset)
    source=args.catalogue.resolve(strict=True);output=args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old=json.loads(source.read_text());new=copy.deepcopy(old);changes=[]
    for row in new['implementation']:
        current=sha(ROOT/row['path'])
        if current!=row['sha256']:
            assert row['path'].replace('\\','/') in ALLOWED,row['path']
            changes.append({'path':row['path'],'before':row['sha256'],'after':current})
            row['sha256']=current
    assert {r['path'].replace('\\','/') for r in changes}==ALLOWED
    for group,key in (('sources','path'),('files','source')):
        for row in old[group]:assert sha(ROOT/row[key])==row['sha256'],row[key]
    spine=new['purge']['foam']['spine']
    spine['shift']=[v+d for v,d in zip(spine['shift'],args.spine_offset)]
    new['sources']+=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in (source,Path(__file__))]
    new['delivery_review']={'native_nozzle_probe':args.native_probe,'spine_offset':args.spine_offset,
        'sustained_probability':1,'sustained_opacity':.06,'status':'pending combined native review',
        'original_media_unchanged':True,'physical_muzzle_unchanged':True}
    restored=copy.deepcopy(new)
    restored['sources']=old['sources'];restored['implementation']=old['implementation']
    restored['purge']['foam']['spine']=old['purge']['foam']['spine'];del restored['delivery_review']
    assert restored==old
    output.mkdir(parents=True)
    (output/'native-catalogue.json').write_text(json.dumps(new,indent=2)+'\n')
    (output/'delivery-binding.json').write_text(json.dumps({'source':str(source),'changes':changes,
        'spine_before':old['purge']['foam']['spine'],'spine_after':spine,
        'review':new['delivery_review']},indent=2)+'\n')
    print(json.dumps({'catalogue':str(output/'native-catalogue.json'),'changes':len(changes)}))

if __name__=='__main__':main()
