"""Summarize 24 matched native trials without inferring appearance acceptance."""
import argparse
import hashlib
import json
from pathlib import Path
import statistics
import zipfile

ROOT=Path(__file__).resolve().parents[3]
METRICS=('update','cpu-render','gpu-draw-engine','cpu-frame','gpu-frame','sprite-count','draw-call-count')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()


def load_trial(folder,name,active,night):
    status=json.loads((folder/(name+'-result.json')).read_text())
    if status['exit_code']!=0:raise ValueError('Failed trial '+name)
    reported=[]
    for line in (folder/(name+'.log')).read_text(encoding='utf8').splitlines():
        try:row=json.loads(line)
        except ValueError:continue
        if isinstance(row,dict) and 'passed' in row and 'run_id' in row:reported.append(row)
    if len(reported)!=1 or reported[0]['passed'] is not True:raise ValueError('Need one successful terminal result '+name)
    run=reported[0]['run_id'];archive=ROOT/'.factorio-qc/managed'/run/'evidence.zip'
    with zipfile.ZipFile(archive) as bundle:
        result=json.loads(bundle.read('reports/visual-result.json'))
        receipt=json.loads(bundle.read('reports/geothermal-visual.receipt.json'))
        catalogue_bytes=bundle.read('reports/purge-native-catalogue.json')
        summary=json.loads(bundle.read('reports/purge-performance-summary.json'))
    catalogue=json.loads(catalogue_bytes)
    cleanup=summary.get('cleanup',{})
    raw=cleanup.get('source_tsv_utf8')
    if not isinstance(raw,str) or hashlib.sha256(raw.encode('utf8')).hexdigest()!=cleanup.get('tsv_sha256'):
        raise ValueError('Missing or changed original cleanup samples '+name)
    if (result.get('passed') is not True or receipt.get('passed') is not True
            or result['run_id']!=run or receipt['run_id']!=run
            or result['input_hash']!=receipt['input_hash']
            or result['engine_version']!='2.1.24' or receipt['engine_version']!='2.1.24'
            or result['catalogue_sha256']!=hashlib.sha256(catalogue_bytes).hexdigest()
            or result['performance']!=summary or summary['fixture']!=receipt['performance']
            or summary['fixture']['active']!=active or summary['fixture']['daytime']!=(.5 if night else 0)
            or summary['fixture']['camera']!={'x':0,'y':-3,'zoom':.4}
            or not receipt.get('checks') or not all(row['passed'] for row in receipt['checks'])):
        raise ValueError('Trial identity or workload mismatch '+name)
    return {'name':name,'run_id':run,'archive_sha256':sha(archive),
            'catalogue_sha256':result['catalogue_sha256'],'catalogue':catalogue,'summary':summary}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--trials',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    folder,output=args.trials.resolve(),args.output.resolve()
    if not folder.is_relative_to(ROOT/'output') or not output.is_relative_to(ROOT/'output') or output.exists():
        raise ValueError('Use retained repository trials and a fresh output directory')
    rows=[];groups=[];catalogues={'baseline':set(),'ultra':set()};implementation=None;seen_runs=set()
    for night,counts in ((False,(1,8,32)),(True,(32,))):
        for active in counts:
            trials=[]
            for repetition in range(1,4):
                pair={}
                for label in ('baseline','ultra'):
                    name=f"{'night' if night else 'day'}-{active}-{repetition}-{label}"
                    row=load_trial(folder,name,active,night)
                    if row['run_id'] in seen_runs:raise ValueError('Reused native trial '+row['run_id'])
                    seen_runs.add(row['run_id'])
                    current=row['catalogue']['implementation']
                    if implementation is None:implementation=current
                    if current!=implementation:raise ValueError('Trials use different implementation inputs')
                    catalogues[label].add(row['catalogue_sha256'])
                    row.update(label=label,repetition=repetition,active=active,night=night)
                    pair[label]=row['summary'];rows.append(row)
                trials.append(pair)
            metrics={}
            for metric in METRICS:
                metrics[metric]={}
                for statistic in ('median','p95','maximum'):
                    base=[p['baseline']['metrics'][metric][statistic] for p in trials]
                    final=[p['ultra']['metrics'][metric][statistic] for p in trials]
                    deltas=[b-a for a,b in zip(base,final)]
                    metrics[metric][statistic]={'baseline_trials':base,'ultra_trials':final,
                        'paired_deltas':deltas,'median_paired_delta':statistics.median(deltas),
                        'unit':trials[0]['baseline']['metrics'][metric]['unit']}
            cleanup={label:[p[label]['cleanup'] for p in trials] for label in ('baseline','ultra')}
            groups.append({'active':active,'night':night,'metrics':metrics,'cleanup':cleanup})
    if any(len(values)!=1 for values in catalogues.values()) or catalogues['baseline']==catalogues['ultra']:
        raise ValueError('Need one distinct fixed catalogue per comparison side')
    fixed=[]
    for label in ('baseline','ultra'):
        catalogue=next(row['catalogue'] for row in rows if row['label']==label)
        fixed.append({'purge':{k:v for k,v in catalogue['purge'].items() if k!='foam'},
                      'files':sorted((r['target'],r['sha256']) for r in catalogue['files']
                                     if '/foam-' not in r['target'])})
    if fixed[0]!=fixed[1]:raise ValueError('Comparison changed fixed turret presentation')
    # Compressed file sizes describe shipping/storage cost, not measured VRAM.
    atlas_bytes={}
    for label in ('baseline','ultra'):
        catalogue=next(row['catalogue'] for row in rows if row['label']==label)
        files=[]
        for entry in catalogue['files']:
            if '/foam-' not in entry['target']:continue
            path=ROOT/entry['source']
            if sha(path)!=entry['sha256']:raise ValueError('Atlas changed '+str(path))
            files.append({'target':entry['target'],'bytes':path.stat().st_size,'sha256':entry['sha256']})
        atlas_bytes[label]={'files':files,'total_compressed_bytes':sum(row['bytes'] for row in files)}
    record={'trials':rows,'comparisons':groups,'atlas_storage':atlas_bytes,
        'generator_sha256':sha(Path(__file__)),'measurements':'24 complete identity-bound trials',
        'performance_verdict':'unreviewed; inspect paired costs and actual sustained-fire behavior',
        'limitations':['Per-trial percentiles are retained; not pooled across trials.',
            'Native CSV is not tick-aligned; presentation waits are distinct from draw cost.',
            'Cleanup profiles use copied native-generated state at synthetic expiry.',
            'Compressed atlas bytes are not a VRAM measurement; sprite counts include the fixed scene.']}
    output.mkdir(parents=True)
    (output/'comparison.json').write_text(json.dumps(record,indent=2)+'\n')
    lines=['# Purge presentation performance comparison','',
        'Three matched repetitions per row. Values are the median of the three per-trial medians; deltas are paired.','',
        '| Scene | GPU draw baseline → ultra (ms) | Paired delta (ms) | CPU render paired delta (ms) |',
        '| --- | ---: | ---: | ---: |']
    for group in groups:
        gpu=group['metrics']['gpu-draw-engine']['median'];cpu=group['metrics']['cpu-render']['median']
        lines.append(f"| {'Night' if group['night'] else 'Day'}, {group['active']} cannons | "
            f"{statistics.median(gpu['baseline_trials']):.3f} → {statistics.median(gpu['ultra_trials']):.3f} | "
            f"{gpu['median_paired_delta']:+.3f} | {cpu['median_paired_delta']:+.3f} |")
    lines+=['','Full individual timings, p95/maxima, sprite/draw counts, cleanup costs and evidence hashes are in comparison.json.',
            'Measured costs require review; this summary does not approve appearance or sustained-motion smoothness.','']
    (output/'comparison.md').write_text('\n'.join(lines),encoding='utf8')
    print(json.dumps({'output':str(output),'trials':len(rows),'performance_verdict':'unreviewed'}))


if __name__=='__main__':main()
