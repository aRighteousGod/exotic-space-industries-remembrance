"""Inspect exact native capture times directly, with immutable frame provenance.

Pixel-change flags locate intervals for visual inspection. They cannot establish
smooth playback or distinguish an intended impact from an animation defect.
"""
import argparse
import hashlib
import json
from pathlib import Path
import zipfile
import sys

import numpy as np
from PIL import Image,ImageDraw

ROOT=Path(__file__).resolve().parents[4]
sys.path.insert(0,str(ROOT/'scripts/media-review'))
from geothermal import load_native
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--run',required=True)
parser.add_argument('--kind',default='foam-playback',help='One chronological capture kind from the native receipt')
selection=parser.add_mutually_exclusive_group()
selection.add_argument('--samples',type=int,nargs='+',help='Exact zero-based samples to inspect with neighboring frames')
selection.add_argument('--ticks',type=int,nargs='+',help='Exact captured simulation ticks')
parser.add_argument('--neighbors',type=int,default=2)
parser.add_argument('--crop',type=int,nargs=4,metavar=('LEFT','TOP','RIGHT','BOTTOM'))
parser.add_argument('--zoom',type=int,choices=(1,2),default=1,help='Nearest-neighbor display enlargement only')
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
if len(args.run)!=32 or any(char not in '0123456789abcdef' for char in args.run):
    parser.error('--run must be a native run identifier')
output=args.output.resolve()
if not output.is_relative_to(ROOT/'output') or output.exists() or not 0<=args.neighbors<=8:
    parser.error('Use a fresh repository output directory and 0–8 neighbors')
archive=ROOT/'.factorio-qc/managed'/args.run/'evidence.zip'
folder=ROOT/'output/meshy/geothermal/native-review'/args.run
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()
archive,folder,receipt,result,frames,hashes=load_native(ROOT,args.run,args.kind,verify=False)
ticks=[row['tick'] for row in frames]
rows=[];images=[];previous=None;dimensions=None
for index,row in enumerate(frames):
    path=folder/Path(row['path']).name
    if sha(path)!=hashes[path.name]:raise ValueError('Native capture changed: '+str(path))
    image=Image.open(path).convert('RGB')
    if dimensions is None:dimensions=image.size
    if image.size!=dimensions:raise ValueError('Capture dimensions changed within the sequence')
    if args.crop:
        left,top,right,bottom=args.crop
        if not 0<=left<right<=image.width or not 0<=top<bottom<=image.height:
            raise ValueError('Crop must stay inside every original image')
        image=image.crop(args.crop)
    pixels=np.asarray(image,dtype=np.int16)
    change=None
    if previous is not None:
        difference=np.abs(pixels-previous)
        changed=np.any(difference>8,axis=2)
        ys,xs=np.nonzero(changed)
        change={'ticks':row['tick']-frames[index-1]['tick'],
            'mean_absolute_rgb_0_255':float(difference.mean()),
            'changed_pixels_above_8':int(changed.sum()),
            'changed_bounds_in_view':[int(xs.min()),int(ys.min()),int(xs.max()+1),int(ys.max()+1)] if len(xs) else None,
            'identical_pixels':bool(np.array_equal(previous,pixels))}
    rows.append({'index':index,'source_sample':row.get('sample'),'tick':row['tick'],'elapsed_seconds':(row['tick']-ticks[0])/60,
        'phase':row.get('phase'),'fluid':row.get('fluid'),'damage':row.get('damage'),
        'path':str(path.relative_to(ROOT)),'sha256':hashes[path.name],
        'native_observation':row,'change_from_previous':change})
    images.append(image);previous=pixels
ranked=sorted(range(1,len(rows)),key=lambda index:rows[index]['change_from_previous']['mean_absolute_rgb_0_255'],reverse=True)
if args.ticks:
    if any(tick not in ticks for tick in args.ticks):
        raise ValueError('Requested tick was not captured. Available ticks: '+str(ticks))
    centers=[ticks.index(tick) for tick in args.ticks]
elif args.samples:
    centers=args.samples
else:
    centers=ranked[:4]
if any(index<0 or index>=len(rows) for index in centers):
    raise ValueError('Requested sample is outside the retained sequence')
selected=sorted({index for center in centers for index in range(max(0,center-args.neighbors),min(len(rows),center+args.neighbors+1))})
output.mkdir(parents=True)
width,height=[value*args.zoom for value in images[0].size]
panels=[]
for start in range(0,len(selected),4):
    page=Image.new('RGB',(width*2,(height+42)*2),(38,44,47));draw=ImageDraw.Draw(page)
    for cell,index in enumerate(selected[start:start+4]):
        x,y=cell%2*width,cell//2*(height+42)
        view=images[index].resize((width,height),Image.Resampling.NEAREST)
        page.paste(view,(x,y+42))
        sample_label=f"Source sample {rows[index]['source_sample']}" if rows[index]['source_sample'] is not None else f'Index {index}'
        draw.text((x+8,y+5),f"{sample_label} | tick {rows[index]['tick']} | {rows[index]['elapsed_seconds']:.3f}s",fill='white')
        draw.text((x+8,y+22),str(rows[index]['phase'] or args.kind),fill='white')
    target=output/f'frames-{start//4+1}.png';page.save(target)
    panels.append({'path':str(target.relative_to(ROOT)),'sha256':sha(target),'samples':selected[start:start+4]})
record={'run_id':args.run,'input_hash':receipt['input_hash'],'engine_version':receipt['engine_version'],
    'archive_sha256':sha(archive),'generator_sha256':sha(__file__),'kind':args.kind,
    'ticks_per_second':60,'original_dimensions':dimensions,'crop':args.crop,'display_zoom':args.zoom,
    'catalogue_sha256':result.get('catalogue_sha256'),
    'frames':rows,'largest_pixel_changes':ranked[:8],'selected_samples':selected,'panels':panels,
    'scope':'Exact captured frames at original pixel scale; change flags select inspection intervals',
    'limitations':['Intervals between captured ticks remain unsampled',
        'Identical frames can be intentional holds; large changes can be intended effects',
        'These measurements do not establish continuous playback acceptance'],
    'appearance':'unverified'}
(output/'inspection.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'output':str(output),'frames':len(frames),'selected':selected,'largest_pixel_changes':ranked[:8]}))
