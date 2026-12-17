"""Select a conservative continuous gameplay tail from native rendering statistics.

The CSV has no simulation tick. Never present its rows as tick-aligned samples.
The fixture keeps its warmed scene active after its marker through clean exit.
"""
import csv
import hashlib
import math
from pathlib import Path
import re
import statistics

METRICS = ('update','prepare','cpu-render','cpu-flip','sleep','cpu-frame',
           'gpu-frame','gpu-draw-engine','sprite-count','draw-call-count')


def summarize_cleanup(path, record, run_id, input_hash):
    """Parse native profiler text without changing or subtracting measured costs."""
    path=Path(path)
    if (record['run_id']!=run_id or record['input_hash']!=input_hash
            or record['engine']!='2.1.24' or record['source_unchanged'] is not True):
        raise ValueError('Cleanup profile identity or unchanged-state witness failed')
    with path.open(newline='',encoding='utf-8-sig') as source:
        rows=list(csv.DictReader(source,delimiter='\t'))
    drains={index:[] for index in range(1,record['repetitions']+1)}
    empty=[]
    for row in rows:
        match=re.fullmatch(r'\s*(?:Duration:\s*)?([0-9]+(?:\.[0-9]+)?)\s*ms\s*',row['duration'])
        if not match:
            raise ValueError('Unexpected native profiler duration '+repr(row['duration']))
        value=float(match.group(1))
        repetition,dispatch,retired=(int(row[key]) for key in ('repetition','dispatch','retired'))
        if row['kind']=='empty':
            if repetition!=len(empty)+1 or dispatch!=1 or retired!=0:
                raise ValueError('Incomplete or reordered empty-control profile')
            empty.append(value)
        elif row['kind']=='drain' and repetition in drains:
            samples=drains[repetition]
            if dispatch!=len(samples)+1 or not 0<retired<=record['budget']:
                raise ValueError('Cleanup dispatch ordering or budget violated')
            samples.append((value,retired))
        else:
            raise ValueError('Unknown cleanup profile row')
    if len(empty)!=record['empty_samples'] or sum(map(len,drains.values()))!=record['dispatches']:
        raise ValueError('Incomplete cleanup profile inventory')
    if any(sum(retired for _,retired in samples)!=record['population'] for samples in drains.values()):
        raise ValueError('Measured drain did not retire its complete snapshot population')
    def stats(values):
        values=sorted(values)
        return {'median':statistics.median(values),'p95':values[math.ceil(.95*len(values))-1],
                'maximum':values[-1],'unit':'milliseconds'}
    # Compact evidence retains JSON; preserve the complete original TSV bytes
    # inside it as well as their hash, rather than only aggregate measurements.
    raw=path.read_bytes()
    return {'fixture':record,'tsv_sha256':hashlib.sha256(raw).hexdigest(),
            'source_tsv_utf8':raw.decode('utf-8'),
            'per_dispatch':stats([value for samples in drains.values() for value,_ in samples]),
            'complete_drain':stats([sum(value for value,_ in samples) for samples in drains.values()]),
            'empty_control':stats(empty),
            'boundary':'Copied native-generated state at synthetic expiry. Owner calls only; profiler overhead retained. No expiration-time graphical frame claim.'}


def summarize(path, capture, seconds=10., tail_guard_seconds=1.):
    path = Path(path)
    digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if capture['sha256'] != digest or capture['clean_exit'] != 0:
        raise ValueError('Need unchanged CSV and clean native benchmark exit')
    warm_seconds = capture['terminal_observed_seconds']-capture['warm_observed']['elapsed_seconds']
    if warm_seconds < 20:
        raise ValueError('Insufficient observed warmed time before terminal marker')
    if not 0 < seconds <= 10 or not 1 <= tail_guard_seconds <= 2:
        raise ValueError('Use the reviewed ten-second window and one-to-two-second tail guard')
    with path.open(newline='',encoding='utf-8-sig') as source:
        rows = list(csv.DictReader(source))
    block = []
    found = False
    skipped_tail_seconds = 0.
    for index in range(len(rows)-1,-1,-1):
        try:
            value = {key:float(rows[index][key]) for key in METRICS}
        except (KeyError,TypeError,ValueError):
            raise ValueError('Malformed performance row '+str(index)) from None
        if not all(math.isfinite(v) and v >= 0 for v in value.values()) or value['cpu-frame'] <= 0:
            raise ValueError('Invalid performance counters at row '+str(index))
        if value['sprite-count'] < 32:
            if found: break
            skipped_tail_seconds += value['cpu-frame']/1000
            if skipped_tail_seconds > 1:
                raise ValueError('Ambiguous non-gameplay tail longer than one second')
            continue
        found = True
        block.append((index,value))
    # Walk one contiguous suffix backwards; never concatenate gameplay islands
    # or silently discard costly frames inside the selected interval.
    guard = elapsed = 0.
    chosen = []
    for index,value in block:
        duration = value['cpu-frame']/1000
        if guard < tail_guard_seconds:
            guard += duration
            continue
        if elapsed >= seconds: break
        chosen.append((index,value))
        elapsed += duration
    if elapsed < seconds or len(chosen) < 30:
        raise ValueError('No complete contiguous gameplay tail after the guard')
    if elapsed+guard+skipped_tail_seconds >= warm_seconds-2:
        raise ValueError('Frame/window overshoot exceeds the observed warm margin')
    def measure(key):
        values = sorted(row[key] for _,row in chosen)
        return {'median':statistics.median(values), 'p95':values[math.ceil(.95*len(values))-1],
                'maximum':values[-1], 'unit':'count' if key.endswith('count') else 'milliseconds'}
    return {'csv_sha256':digest,'rows_total':len(rows),'rows_selected':len(chosen),
            'first_row_zero_based':chosen[-1][0],'last_row_zero_based':chosen[0][0],
            'sample_seconds_from_cpu_frame':elapsed,'tail_guard_seconds':guard,
            'trailing_non_gameplay_seconds':skipped_tail_seconds,
            'metrics':{key:measure(key) for key in METRICS},
            'boundary':'Warmed continuous gameplay suffix; not tick-aligned. gpu-frame and cpu-flip include presentation waiting; gpu-draw-engine is reported separately.'}
