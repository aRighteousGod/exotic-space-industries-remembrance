"""Bind a native-reviewed spine scale without changing media or the physical nozzle."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    source=args.catalogue.resolve(strict=True);output=args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old=json.loads(source.read_text());new=copy.deepcopy(old)
    for group,key in (('implementation','path'),('sources','path'),('files','source')):
        for row in old[group]:assert sha(ROOT/row[key])==row['sha256'],row[key]
    spine=new['purge']['foam']['spine']
    assert spine['scale']==.5 and spine['shift']==[.75,.078125]
    spine['scale']*=.5
    spine['shift']=[v*.5 for v in spine['shift']]
    new['sources']+=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in (source,Path(__file__))]
    new['aperture_review']={'probe':'8e9758db23c148c19687b77d601b08d3','selected_variant':4,
        'spine_factor':.5,'media_unchanged':True,'physical_muzzle_unchanged':True,
        'status':'pending eight-direction native verification',
        'probe_boundary':'190 images and 200 native checks; managed storage contention failed closeout'}
    restored=copy.deepcopy(new)
    restored['sources']=old['sources'];restored['purge']['foam']['spine']=old['purge']['foam']['spine']
    del restored['aperture_review']
    assert restored==old
    output.mkdir(parents=True)
    (output/'native-catalogue.json').write_text(json.dumps(new,indent=2)+'\n')
    (output/'aperture-binding.json').write_text(json.dumps({'source':str(source),
        'before':old['purge']['foam']['spine'],'after':spine,'review':new['aperture_review']},indent=2)+'\n')
    print(json.dumps({'catalogue':str(output/'native-catalogue.json'),'spine':spine}))

if __name__=='__main__':main()
