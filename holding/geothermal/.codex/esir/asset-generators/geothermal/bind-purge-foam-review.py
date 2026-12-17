"""Bind a bounded foam diagnostic or delivery correction without changing media."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--catalogue',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--change',choices=('nozzle-probe','delivery'),required=True)
    args=parser.parse_args()
    allowed={
        'nozzle-probe':{'scripts/qc/geothermal-presentation/render.py',
            'scripts/qc/geothermal-presentation/purge-onset-data.lua',
            'scripts/qc/geothermal-presentation/visual-purge-onset.lua'},
        'delivery':{'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
            'scripts/qc/geothermal-presentation/purge-data.lua'},
    }[args.change]
    source=args.catalogue.resolve(strict=True)
    output=args.output.resolve()
    assert output.is_relative_to(ROOT/'output') and not output.exists()
    old=json.loads(source.read_text())
    new=copy.deepcopy(old)
    changes=[]
    for row in new['implementation']:
        current=sha(ROOT/row['path'])
        if current!=row['sha256']:
            assert row['path'].replace('\\','/') in allowed,row['path']
            changes.append({'path':row['path'],'before':row['sha256'],'after':current})
            row['sha256']=current
    assert {r['path'].replace('\\','/') for r in changes}==allowed
    for group,key in (('sources','path'),('files','source')):
        for row in old[group]:assert sha(ROOT/row[key])==row['sha256'],row[key]
    new['sources']+=[{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in (source,Path(__file__))]
    restored=copy.deepcopy(new)
    restored['sources']=old['sources'];restored['implementation']=old['implementation']
    assert restored==old
    output.mkdir(parents=True)
    (output/'native-catalogue.json').write_text(json.dumps(new,indent=2)+'\n')
    (output/'foam-review-binding.json').write_text(json.dumps({'change':args.change,
        'changes':changes,'all_media_unchanged':True,'catalogue_values_unchanged':True},indent=2)+'\n')
    print(json.dumps({'catalogue':str(output/'native-catalogue.json'),'changes':len(changes)}))

if __name__=='__main__':main()
