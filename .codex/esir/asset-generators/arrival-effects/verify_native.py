"""Decode the native rendered frame clock and make compact artwork review sheets."""
from __future__ import annotations
import argparse
import io
import json
from pathlib import Path
import zipfile
from PIL import Image, ImageDraw

VARIANTS=('witness-engine','palimpsest','black-suture')
CONTEXTS=('grass-day','sand-day','factory-day','factory-night')
PHASES=(18,60,132,198,270,288)


def verify(source, output, duration=288, capture_frames=None):
    capture_frames=duration if capture_frames is None else capture_frames
    output.mkdir(parents=True,exist_ok=True)
    archive=zipfile.ZipFile(source) if source.is_file() else None
    try:
        if archive:
            paths={p.split('rendered/',1)[1]:p for p in archive.namelist() if 'rendered/' in p and p.endswith('.png')}
            def load(name): return Image.open(io.BytesIO(archive.read(paths[name]))).convert('RGB')
        else:
            paths={p.relative_to(source).as_posix():p for p in source.rglob('*.png')}
            def load(name): return Image.open(paths[name]).convert('RGB')
        clocks=[]
        for name in sorted(p for p in paths if p.startswith('clock/')):
            expected=int(Path(name).stem);image=load(name)
            if image.size!=(96,96): raise ValueError('Unexpected native clock capture size')
            value=0;levels=[]
            # The fixture draws a 16-pixel sprite centered in 96 pixels at zoom 4.
            # Read the interior of each four-pixel source bit, away from filtering.
            for bit in range(9):
                x=32+(bit%3)*16;y=32+(bit//3)*16
                samples=[sum(image.getpixel((x+dx,y+dy)))/3 for dx in (-1,0,1) for dy in (-1,0,1)]
                level=sum(samples)/len(samples);levels.append(round(level,2))
                if level>127:value|=1<<bit
            clocks.append({'context':Path(name).parent.name,'expected':expected,'decoded':value,'passed':value==expected,'levels':levels})
        expected_clocks=[0,1,2,35,36,89,90,120,143,144,145,167,168,227,228,254,255,256,287]
        if duration>288:
            expected_clocks=sorted(set(expected_clocks)|{192,241,252,288,304,duration-1})
        phases=(18,132,192,241,304,duration) if duration>288 else PHASES
        inventory=sorted(int(Path(p).stem) for p in paths if p.startswith('animation/'))
        for context in CONTEXTS:
            sheet=Image.new('RGB',(6*320,3*352),(22,24,27));draw=ImageDraw.Draw(sheet)
            for row,variant in enumerate(VARIANTS):
                for col,frame in enumerate(phases):
                    name=f'{context}/{variant}/z1-{frame:03d}.png'
                    image=load(name).resize((320,320),Image.Resampling.LANCZOS)
                    sheet.paste(image,(col*320,row*352))
                    draw.text((col*320+5,row*352+322),f'{variant} / tick {frame}',fill='white')
            sheet.save(output/(context+'.png'))
        result={'passed':bool(clocks) and all(r['passed'] for r in clocks)
                and all([r['expected'] for r in clocks if r['context']==str(c)]==expected_clocks for c in range(1,5))
                and inventory==list(range(1,capture_frames+1)),
            'clock_checks':clocks,'animation_frames':len(inventory),'total_captures':len(paths),
            'scope':f'Native rendered frame number, segment handoff, complete {capture_frames}-frame inventory; artwork requires visual inspection.'}
        (output/'native-verification.json').write_text(json.dumps(result,indent=2))
        return result
    finally:
        if archive:archive.close()


if __name__=='__main__':
    from host_resources import cpu_policy
    cpu_policy()
    parser=argparse.ArgumentParser();parser.add_argument('--source',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args();result=verify(args.source,args.output)
    print(json.dumps(result,indent=2));raise SystemExit(0 if result['passed'] else 1)
