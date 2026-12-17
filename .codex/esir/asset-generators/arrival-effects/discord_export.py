"""Full-resolution 60 FPS WebP previews with a conservative Discord byte ceiling."""
from __future__ import annotations
import argparse
import hashlib
import io
import json
from pathlib import Path
from PIL import Image

VARIANTS=('witness-engine','palimpsest','black-suture')
LAYERS=('ground','rear','front','luminous')
DURATIONS=[round((i+1)*1000/60)-round(i*1000/60) for i in range(288)]
LIMIT=9_750_000  # Below 10 MB under either decimal or binary interpretation.


def verify_webp(path,frames):
    # libwebp merges consecutive identical images (including the empty ending).
    # Validate their combined duration instead of adding artificial pixel changes.
    expected=[];previous=None
    for frame,duration in zip(frames,DURATIONS):
        digest=hashlib.sha256(frame.tobytes()).digest()
        if digest==previous: expected[-1]+=duration
        else: expected.append(duration)
        previous=digest
    with Image.open(path) as check:
        actual=[]
        for n in range(check.n_frames):
            check.seek(n);check.load();actual.append(check.info.get('duration'))
        if actual!=expected or check.size!=(672,672):
            raise ValueError('Encoded WebP changed authored frame timing or dimensions')
    return actual


def encode(frames, *, lossless=False, quality=100, method=6):
    stream=io.BytesIO()
    frames[0].save(stream,format='WEBP',save_all=True,append_images=frames[1:],
                   duration=DURATIONS,loop=0,lossless=lossless,quality=quality,
                   method=method,kmin=1,kmax=1,allow_mixed=False)
    return stream.getvalue()


def select_encoding(frames, ceiling=LIMIT, fast=False):
    attempts=[]
    def attempt(lossless,quality):
        blob=encode(frames,lossless=lossless,quality=quality,method=4 if fast else 6)
        attempts.append({'lossless':lossless,'quality':quality,'bytes':len(blob)})
        print(json.dumps({'encoding_attempt':attempts[-1]}),flush=True)
        return blob
    if not fast:
        blob=attempt(True,100)
        if len(blob)<=ceiling:
            return blob,{'lossless':True,'quality':100,'attempts':attempts}
    blob=attempt(False,100)
    if len(blob)<=ceiling:
        return blob,{'lossless':False,'quality':100,'attempts':attempts}
    for quality in (99,98):
        blob=attempt(False,quality)
        if len(blob)<=ceiling:
            return blob,{'lossless':False,'quality':quality,'attempts':attempts}
    # Seek the highest passing quality, without reducing source resolution/cadence.
    low,high=50,97; winner=None; selected=None
    while low<=high:
        quality=(low+high)//2; blob=attempt(False,quality)
        if len(blob)<=ceiling:
            winner=blob;selected=quality;low=quality+1
        else: high=quality-1
    if winner is None:
        raise RuntimeError('No acceptable full-resolution WebP fits; inspect before reducing quality below 50')
    return winner,{'lossless':False,'quality':selected,'attempts':attempts}


def export(renders,output,variants=VARIANTS,fast=False):
    output.mkdir(parents=True,exist_ok=True)
    records=[]
    for variant in variants:
        path=renders/variant
        manifest=json.loads((path/'render-manifest.json').read_text())
        if manifest['state']!='complete' or [r['frame'] for r in manifest['rendered']]!=list(range(1,289)):
            raise ValueError('Full native 288-frame render required: '+variant)
        frames=[]; source_hashes=[]
        for f in range(1,289):
            # Neutral presentation background exposes both black geometry and fine highlights.
            frame=Image.new('RGBA',(672,672),(48,51,57,255))
            for layer in LAYERS:
                src=path/layer/f'{f:04d}.png'
                source_hashes.append(hashlib.sha256(src.read_bytes()).hexdigest())
                with Image.open(src) as image:
                    if image.size!=frame.size: raise ValueError('Source dimensions changed')
                    frame.alpha_composite(image.convert('RGBA'))
            frames.append(frame.convert('RGB'))
        blob,encoding=select_encoding(frames,fast=fast)
        encoding['method']=4 if fast else 6
        destination=output/f'{variant}-60fps.webp'
        destination.write_bytes(blob)
        durations=verify_webp(destination,frames)
        record={'variant':variant,'file':destination.name,'bytes':len(blob),
                'ceiling_bytes':LIMIT,'fps':60,'frames':288,'duration_ms':sum(durations),
                'encoded_frames':len(durations),'identical_image_merges':288-len(durations),
                'dimensions':[672,672],'sha256':hashlib.sha256(blob).hexdigest(),
                'encoding':encoding,'source_frame_hashes':source_hashes,
                'audio':False,'note':'WebP has no audio; synchronized OGG cues are delivered separately.'}
        (output/f'{variant}.json').write_text(json.dumps(record,indent=2))
        records.append(record)
        print(json.dumps({k:v for k,v in record.items() if k not in ('source_frame_hashes','encoding')}) ,flush=True)
    return records


if __name__=='__main__':
    from host_resources import cpu_policy
    cpu_policy()
    parser=argparse.ArgumentParser()
    parser.add_argument('--renders',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--variant',choices=VARIANTS)
    parser.add_argument('--fast',action='store_true',help='Start at maximum lossy quality with method 4 for immediate review')
    args=parser.parse_args()
    export(args.renders,args.output,(args.variant,) if args.variant else VARIANTS,fast=args.fast)
