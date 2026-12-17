"""Compare original-bake native witnesses with a completed cache replay.

This reports the known native color-alpha normalization separately. Authoring
materials that consume that channel cannot use the purge's explicit exception.
"""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source',type=Path,required=True)
parser.add_argument('--replay',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--unused-native-color-alpha',action='store_true')
args = parser.parse_args()
if args.output.exists():
    raise FileExistsError('Use a new comparison receipt')
records = [json.loads(p.read_text()) for p in (args.source,args.replay)]
if any(r['state']!='complete' for r in records):
    raise ValueError('Both native runs must be complete')
frames = [{r['frame']:r for r in record['frames']} for record in records]
for record,inventory in zip(records,frames):
    start,end = record['specification']['frames']
    if len(inventory)!=len(record['frames']) or set(inventory)!=set(range(start,end+1)):
        raise ValueError('A completed run has duplicate or missing frame records')
    declared = record['specification'].get('witness',{}).get('frames',[])
    if any(frame not in inventory or not inventory[frame].get('native_witness') for frame in declared):
        raise ValueError('A declared native witness is missing')
replay_reset = set(frames[1])-set(frames[0])
if (set(frames[0])-set(frames[1]) or any(
        frame!=min(frames[0])-1 or frames[1][frame]['particles']!=0 or frames[1][frame].get('native_witness')
        for frame in replay_reset)):
    raise ValueError('Native frame inventories differ')

def differences(left,right,path=''):
    if isinstance(left,dict) and isinstance(right,dict):
        return [item for key in sorted(set(left)|set(right))
                for item in differences(left.get(key),right.get(key),path+'/'+str(key))]
    return [path] if left!=right else []

counts,channels,witness_frames = [],[],[]
for frame,a in frames[0].items():
    b = frames[1][frame]
    if a['particles']!=b['particles']:
        counts.append({'frame':frame,'record':a['particles'],'replay':b['particles']})
    if a.get('native_witness') or b.get('native_witness'):
        witness_frames.append(frame)
        channels.extend(differences(a.get('native_witness'),b.get('native_witness'),str(frame)))
if not witness_frames:
    raise ValueError('No original-bake witnesses to compare')
exceptions = [p for p in channels if args.unused_native_color_alpha
              and p.endswith(('/channels/COLOR/alpha_range','/channels/COLOR/sha256'))]
unexpected = [p for p in channels if p not in exceptions]
result = {'source':str(args.source.resolve()),'replay':str(args.replay.resolve()),
          'input_sha256':[hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.source,args.replay)],
          'frames':len(frames[0]),'witness_frames':witness_frames,'empty_replay_reset_frames':sorted(replay_reset),
          'count_mismatches':counts,'channel_difference_paths':channels,
          'declared_unused_native_color_alpha':exceptions,'unexpected_differences':unexpected,
          'exact_fidelity':not counts and not channels,
          'passed_with_declared_exceptions':not counts and not unexpected,
          'appearance':'unverified'}
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({k:result[k] for k in ('frames','witness_frames','exact_fidelity','passed_with_declared_exceptions')}))
if not result['passed_with_declared_exceptions']:
    raise SystemExit(1)
