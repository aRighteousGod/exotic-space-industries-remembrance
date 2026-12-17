"""Audit retained endpoint diagnostic evidence, without rerunning captures."""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile

ROOT=Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--expected-images',type=int,default=60)
parser.add_argument('--expected-failed',action='store_true',help='Audit and preserve an unsuccessful diagnostic without relabeling it')
args=parser.parse_args()
assert len(args.run)==32 and all(c in '0123456789abcdef' for c in args.run)
output=args.output.resolve()
assert output.is_relative_to(ROOT/'output')
record=json.loads((ROOT/'.factorio-qc/housekeeping'/f'{args.run}.json').read_text(encoding='utf-8-sig'))
with zipfile.ZipFile(ROOT/'.factorio-qc/managed'/args.run/'evidence.zip') as bundle:
    assert bundle.testzip() is None
    def read(name):
        paths=[p for p in bundle.namelist() if p==name or p.endswith('/'+name)]
        assert len(paths)==1,(name,paths)
        return json.loads(bundle.read(paths[0]))
    result=read('visual-result.json')
    receipt=read('geothermal-visual.json' if args.expected_failed else 'geothermal-visual.receipt.json')
assert bool(result['passed'])==(not args.expected_failed)
assert all(c['passed'] for c in receipt['checks'])==(not args.expected_failed)
assert record['status']==('failed' if args.expected_failed else 'success') and not record['task_open']
assert args.expected_images>0 and len(result['retained_captures'])==args.expected_images
for row in result['retained_captures']:
    assert hashlib.sha256(Path(row['path']).read_bytes()).hexdigest()==row['sha256']
report={'run':args.run,'archive_crc':'passed','status':record['status'],'task_open':record['task_open'],
    'images_verified':len(result['retained_captures']),'checks':len(receipt['checks']),
    'failed_checks':[c['name'] for c in receipt['checks'] if not c['passed']],
    'scope':receipt['scope'],'target_checks':[c for c in receipt['checks'] if
        'native-target' in c['name'] or 'cosmetic-offset' in c['name'] or c['name'].endswith('-landings')],
    'appearance':'Separate exact-frame review; these sparse diagnostics do not prove continuous-motion acceptance'}
output.write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:v for k,v in report.items() if k!='target_checks'}))
