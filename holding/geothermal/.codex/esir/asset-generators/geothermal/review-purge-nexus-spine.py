"""Compare a complete spine loop with its natural next-frame reference.

Alpha-aware image differences flag loop seams; they are evidence for visual review,
not automatic native/appearance acceptance. Raw source and render bindings remain
authoritative and are never rewritten by this report.
"""
import argparse
import hashlib
import json
from pathlib import Path
import html

import numpy as np
from PIL import Image,ImageDraw

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--render',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
parser.add_argument('--nozzle-width',type=float,help='Measured opening in source/world units; report local core thickness, not swept atlas extent')
args=parser.parse_args()
repo=Path(__file__).resolve().parents[4]
args.render,args.output=args.render.resolve(),args.output.resolve()
if not args.output.is_relative_to(repo/'output') or args.output.exists():
    raise ValueError('Use a fresh task-owned review directory')
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
completion=json.loads((args.render/'render-completion.json').read_text())
manifest_path=args.render/'Render/factorio-preset-render-manifest.json'
manifest=json.loads(manifest_path.read_text())
if completion['render_manifest_sha256']!=sha(manifest_path) or manifest['frames']!=33 or manifest['directions']!=1:
    raise ValueError('Expected a completed33-pose spine/reference render')
for item in completion['raw']:
    if sha(args.render/item['path'])!=item['sha256']:
        raise ValueError('Raw render changed after completion')
images=[Image.open(args.render/f'Render/Object/{i:04d}.png').convert('RGBA') for i in range(1,34)]
pixels=[np.asarray(im,dtype=np.float32)/255 for im in images]
if args.nozzle_width is not None and (not np.isfinite(args.nozzle_width) or args.nozzle_width<=0):
    raise ValueError('Nozzle width must be finite and positive')
if any(im.width!=im.height or im.size!=images[0].size for im in images):
    raise ValueError('Width diagnostics require the common square orthographic frame')
pixels_per_unit=images[0].width/manifest['ortho_scale']

def local_width(alpha):
    """Sample the middle axial half; centerline excursion is not core width."""
    occupied=np.flatnonzero((alpha>.1).any(axis=0))
    if not len(occupied): return []
    start,end=occupied[0],occupied[-1]
    left,right=int(start+.25*(end-start)),int(start+.75*(end-start))
    return [int((alpha[:,x]>.5).sum()) for x in range(left,right+1)]

widths=[width for frame in pixels[:32] for width in local_width(frame[:,:,3])]
width_quantiles=np.quantile(widths,[.1,.5,.9]).tolist() if widths else []
width_diagnostics={'measure':'local half-alpha occupied rows in middle axial half, 8-bit display diagnostic',
    'sample_columns':len(widths),'source_pixels_per_unit':pixels_per_unit,
    'raw_pixel_p10_p50_p90':width_quantiles,
    'native_pixel_p10_p50_p90':[v*32/pixels_per_unit for v in width_quantiles],
    'nozzle_width_units':args.nozzle_width,
    'opening_ratio_p10_p50_p90':[v/pixels_per_unit/args.nozzle_width for v in width_quantiles] if args.nozzle_width else None,
    'required_opening_ratio':[2,3],
    'boundary':'Frame-local projected core; does not prove muzzle contact, stretched native links or appearance'}
def delta(left,right):
    a,b=left[:,:,3],right[:,:,3]
    weight=max(float(np.maximum(a,b).sum()),1e-8)
    def centroid(alpha):
        y,x=np.indices(alpha.shape)
        total=max(float(alpha.sum()),1e-8)
        return np.asarray([(x*alpha).sum(),(y*alpha).sum()])/total
    mask_a,mask_b=a>.1,b>.1
    return {'alpha_l1':float(np.abs(a-b).sum()/weight),
        'premultiplied_rgb_l1':float(np.abs(left[:,:,:3]*a[:,:,None]-right[:,:,:3]*b[:,:,None]).sum()/(3*weight)),
        'silhouette_iou':float((mask_a&mask_b).sum()/max(int((mask_a|mask_b).sum()),1)),
        'centroid_delta_pixels':float(np.linalg.norm(centroid(a)-centroid(b)))}
ordinary=[delta(pixels[i],pixels[i+1]) for i in range(31)]
wrap=delta(pixels[31],pixels[0])
natural=delta(pixels[31],pixels[32])
result={'render_completion_sha256':sha(args.render/'render-completion.json'),
    'generator_sha256':sha(Path(__file__)),'production_poses':list(range(1,33)),
    'natural_next_reference_pose':33,'ordinary':ordinary,'wrap':wrap,'natural':natural,
    'width_diagnostics':width_diagnostics,
    'comparison_summary':{k:{'ordinary_median':float(np.median([d[k] for d in ordinary])),
        'ordinary_p95':float(np.quantile([d[k] for d in ordinary],.95)),
        'wrap':wrap[k],'natural':natural[k]} for k in wrap},
    'appearance':'unverified; inspect full playback and native accumulation',
    'files':[{'pose':i,'sha256':sha(args.render/f'Render/Object/{i:04d}.png')} for i in range(1,34)]}
args.output.mkdir()
for page in range(3):
    grid=Image.new('RGB',(4*320,3*240),(42,45,48));draw=ImageDraw.Draw(grid)
    for cell in range(12):
        index=page*12+cell
        if index>=33: break
        im=images[index].copy();im.thumbnail((320,216))
        x,y=cell%4*320,cell//4*240
        grid.paste(im,(x+(320-im.width)//2,y),im)
        draw.text((x+8,y+220),f'{index+1:02d}'+(' natural reference' if index==32 else ''),fill='white')
    grid.save(args.output/f'contact-{page+1}.png')
result['contact_pages']=[f'contact-{i}.png' for i in range(1,4)]
(args.output/'review.json').write_text(json.dumps(result,indent=2)+'\n')
paths=[(args.render/f'Render/Object/{i:04d}.png').as_uri() for i in range(1,33)]
page='<!doctype html><meta charset="utf-8"><title>Spine pilot playback</title><style>body{background:#292d30;color:white;font:16px sans-serif}img{image-rendering:pixelated;width:768px}</style><p>32 production poses, native speed1; reference excluded. Native appearance unverified.</p><img id="view"><p id="frame"></p><script>const paths='+json.dumps(paths)+';let n=0;setInterval(()=>{document.getElementById("view").src=paths[n];document.getElementById("frame").textContent=++n;n%=paths.length},1000/60)</script>'
(args.output/'playback.html').write_text(page)
print(json.dumps(result['comparison_summary']))
