"""Bind the accepted 0.75-tile contact placement to a current controller candidate."""
import argparse
import copy
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[4]
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    source=ROOT/'output/geothermal-foam-delivery-final-review/endpoint-probe-r4/turret/native-catalogue.json'
    old=json.loads(source.read_text());new=copy.deepcopy(old)
    allowed={'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
        'scripts/qc/geothermal-presentation/render.py',
        'scripts/qc/geothermal-presentation/visual-purge-directions.lua',
        'exotic-space-industries-remembrance/lib/geothermal-config.lua'}
    changes=[]
    for group,key in (('implementation','path'),('sources','path'),('files','source')):
        for row in new[group]:
            path=ROOT/row[key];current=sha(path)
            if current!=row['sha256']:
                assert group!='files' and path.relative_to(ROOT).as_posix() in allowed,path
                changes.append({'path':row[key],'before':row['sha256'],'after':current})
                row['sha256']=current
    for name in ('exotic-space-industries-remembrance/control.lua',
                 'exotic-space-industries-remembrance/scripts/control/geothermal-purge-foam.lua'):
        new['implementation'].append({'path':name,'sha256':sha(ROOT/name)})
    new['sources'] += [{'path':str(p.relative_to(ROOT)),'sha256':sha(p)} for p in (source,Path(__file__))]
    new['purge']['foam']['target_pullback']=.75
    new['pullback_review']={'placement':'User accepted LEFT 0.75 tile toward turret',
        'motion':'candidate; native lifecycle and full motion review required',
        'media_unchanged':True,'gameplay_target_unchanged':True,'changes':changes}
    out=args.output.resolve()
    assert out.is_relative_to(ROOT/'output') and not out.exists()
    out.mkdir(parents=True)
    (out/'native-catalogue.json').write_text(json.dumps(new,indent=2)+'\n')
    print(out/'native-catalogue.json')

if __name__=='__main__':main()
