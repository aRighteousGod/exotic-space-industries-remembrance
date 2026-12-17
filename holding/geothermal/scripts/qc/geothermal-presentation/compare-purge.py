"""Compare two completed exact-catalogue finite-supply native witnesses."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import zipfile

ROOT=Path(__file__).resolve().parents[3]


def compare_traces(baseline,candidate):
    """Require preserved combat observations; visual verdicts remain separate."""
    checks=[]
    for key in ('supplied','remaining','consumed','damage','damage_before_refill','last_damage_tick'):
        checks.append({'name':key,'passed':abs(baseline[key]-candidate[key])<1e-5,
                       'baseline':baseline[key],'candidate':candidate[key]})
    for key in ('debits','launches','impacts','effects'):
        checks.append({'name':key,'passed':baseline[key]==candidate[key]})
    return checks


def read_run(run):
    if not re.fullmatch('[0-9a-f]{32}',run):raise ValueError('Expected native run ID')
    path=ROOT/'.factorio-qc/managed'/run/'evidence.zip'
    with zipfile.ZipFile(path) as archive:
        receipt=json.loads(archive.read('reports/geothermal-visual.receipt.json'))
        result=json.loads(archive.read('reports/visual-result.json'))
        catalogue_bytes=archive.read('reports/purge-native-catalogue.json')
    catalogue=json.loads(catalogue_bytes)
    catalogue_hash=hashlib.sha256(catalogue_bytes).hexdigest()
    if (receipt.get('passed') is not True or result.get('passed') is not True
            or receipt['run_id']!=run or result['run_id']!=run
            or receipt['input_hash']!=result['input_hash']
            or receipt['engine_version']!='2.1.24' or result['engine_version']!='2.1.24'
            or result['catalogue_sha256']!=catalogue_hash
            or not receipt.get('parity') or not receipt.get('checks')
            or not all(row['passed'] for row in receipt['checks'])):
        raise ValueError('Need complete matching native finite-supply evidence')
    return {'run_id':run,'archive':str(path.relative_to(ROOT)),
            'archive_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
            'input_hash':receipt['input_hash'],'catalogue_sha256':catalogue_hash,
            'catalogue':catalogue,'parity':receipt['parity']}


def compare_runs(baseline,candidate):
    left,right=baseline['catalogue'],candidate['catalogue']
    if baseline['run_id']==candidate['run_id'] or baseline['catalogue_sha256']==candidate['catalogue_sha256']:
        raise ValueError('Need distinct baseline and candidate runs/catalogues')
    if left['implementation']!=right['implementation']:
        raise ValueError('Comparison implementations differ')
    if ({k:v for k,v in left['purge'].items() if k!='foam'}!=
            {k:v for k,v in right['purge'].items() if k!='foam'}):
        raise ValueError('Comparison changed the turret or gameplay radius')
    fixed_media=lambda catalogue:sorted((r['target'],r['sha256']) for r in catalogue['files']
                                        if '/foam-' not in r['target'])
    if fixed_media(left)!=fixed_media(right):
        raise ValueError('Unchanged turret media differ')
    checks=compare_traces(baseline['parity'],candidate['parity'])
    return {'passed':all(row['passed'] for row in checks),'checks':checks,
            'baseline':baseline,'candidate':candidate,
            'boundary':'Finite native combat, cadence, treatment-effect delivery and cosmetic counts; no owner-ledger treatment, appearance or performance verdict'}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--baseline',required=True)
    parser.add_argument('--candidate',required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    output=args.output.resolve()
    if not output.is_relative_to(ROOT/'output') or output.exists():raise ValueError('Use a fresh repository output receipt')
    result=compare_runs(read_run(args.baseline),read_run(args.candidate))
    result['generator_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({'passed':result['passed'],'output':str(output)}))
    if not result['passed']:raise SystemExit(1)


if __name__=='__main__':main()
