"""Bind NeXus landing preview frames to their preparation and expose real playback.

This stages a review page, full-resolution contact pages and alpha diagnostics.
It never approves art, changes source pixels, packs shipping art or promotes it.
"""
import argparse
import hashlib
import html
import json
import os
from pathlib import Path
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--render', type=Path, required=True)
parser.add_argument('--preparation', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args()
args.render, args.preparation, args.output = (p.resolve() for p in (args.render, args.preparation, args.output))
if not args.output.is_relative_to(ROOT/'output') or args.output.exists():
    raise ValueError('Use a fresh review directory under repository output')
sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
preparation = json.loads(args.preparation.read_text())
render_path = args.render/'Render/factorio-preset-render-manifest.json'
render = json.loads(render_path.read_text())
verification_path = args.render/'source-verification.json'
verification = json.loads(verification_path.read_text())
result = json.loads((args.render/'render-result.json').read_text())
if (not verification['passed'] or result['exit_code'] != 0
        or verification['manifest_sha256'] != sha(args.preparation)
        or verification['input_sha256'] != sha(args.preparation.with_suffix('.blend'))
        or preparation['blend_sha256'] != verification['input_sha256']
        or Path(render['source']).resolve() != args.preparation.with_suffix('.blend')):
    raise ValueError('Render, preparation and clean verification do not agree')
poses = preparation['poses']
native = preparation['presentation_preparation']['native_landing']
if len(poses) != 32 or native['frame_count'] != 32 or render['frames'] != 32:
    raise ValueError('This review requires the complete 32-frame landing family')
files = sorted((args.render/'Render/Object').glob('*.png'))
if [p.name for p in files] != [f'{i:04d}.png' for i in range(1,33)]:
    raise ValueError('Unexpected or incomplete raw-frame inventory')
empty = set(preparation['presentation_preparation']['declared_transparent_poses'])
rows, images = [], []
for pose, path in zip(poses, files):
    with Image.open(path) as raw:
        image = raw.convert('RGBA')
    alpha = image.getchannel('A')
    bbox = alpha.getbbox()
    if pose['pose'] in empty and bbox is not None:
        raise ValueError('Declared transparent endpoint has visible pixels: '+str(path))
    if pose['pose'] not in empty and bbox is None:
        raise ValueError('Undeclared empty rendered pose: '+str(path))
    hist = alpha.histogram()
    rows.append({'pose':pose['pose'], 'source_frame':pose['source_frame'],
                 'file':os.path.relpath(path,args.output).replace('\\','/'), 'sha256':sha(path),
                 'size':list(image.size), 'alpha_bounds':bbox,
                 'alpha_area':sum(i*count/255 for i,count in enumerate(hist)),
                 'opaque_pixels':sum(hist[230:]), 'visible_pixels':sum(hist[1:]),
                 'touches_edge':bool(bbox and (bbox[0]==0 or bbox[1]==0 or bbox[2]==image.width or bbox[3]==image.height))})
    images.append(image)
if len({im.size for im in images})!=1:
    raise ValueError('Frames require one common framing envelope')
args.output.mkdir(parents=True)
w,h = images[0].size
for start in range(0,32,8):
    page = Image.new('RGB',(w*4,(h+24)*2),(34,40,44))
    draw = ImageDraw.Draw(page)
    for offset,im in enumerate(images[start:start+8]):
        x,y = (offset%4)*w,(offset//4)*(h+24)
        page.paste(im,(x,y+24),im)
        draw.text((x+6,y+6),f"Pose {start+offset+1}; source {rows[start+offset]['source_frame']}",fill='white')
    page.save(args.output/f'contact-{start//8+1}.png')
record = {'preparation':str(args.preparation),'preparation_sha256':sha(args.preparation),
          'render_manifest_sha256':sha(render_path),'verification_sha256':sha(verification_path),
          'generator_sha256':sha(Path(__file__)), 'native_animation_speed':native['animation_speed'],
          'frame_duration_ms':1000/(60*native['animation_speed']), 'rows':rows,
          'verdict':'Unreviewed. Standalone preset playback is not native whole-effect acceptance.'}
(args.output/'review.json').write_text(json.dumps(record,indent=2)+'\n')
page = '''<!doctype html><html lang="en"><meta charset="utf-8"><title>Dense landing review</title>
<style>body{background:#22282c;color:#eee;font:16px system-ui;margin:24px}main{max-width:1100px;margin:auto}
button,input,select{font:inherit;margin:8px}canvas{background:#303a3c;image-rendering:pixelated;vertical-align:top}
.views{display:flex;align-items:start;gap:20px}p{max-width:900px}input{width:360px}</style><main>
<h1>Dense landing: complete 32-frame preview</h1><p>Source: SOURCE. These are unchanged preset frames.
Normal playback uses the native animation speed, followed by a short empty hold for inspection.
The reduced view tests readability; it does not certify a native world size.</p>
<div class="views"><canvas id="small" width="256" height="256"></canvas><canvas id="full"></canvas></div>
<button id="play">Pause</button><select id="speed"><option value="1">Normal speed</option><option value=".25">Quarter speed</option></select>
<input id="frame" type="range" min="0" max="31" value="0"><p id="detail"></p>
<p>Review spreading, held-body trail, collapse cadence, silhouette holes and complete disappearance.
Full-resolution contact pages: <a href="contact-1.png">1–8</a>, <a href="contact-2.png">9–16</a>,
<a href="contact-3.png">17–24</a>, <a href="contact-4.png">25–32</a>.</p>
<script>const record=RECORD,frames=record.rows,images=frames.map(f=>{const im=new Image;im.src=f.file;return im});
const full=document.querySelector('#full'),small=document.querySelector('#small'),slider=document.querySelector('#frame'),button=document.querySelector('#play');
full.width=frames[0].size[0];full.height=frames[0].size[1];full.style.width='512px';
let index=0,playing=true,elapsed=0,last=performance.now();
function show(){for(const c of [full,small]){const ctx=c.getContext('2d');ctx.clearRect(0,0,c.width,c.height);ctx.imageSmoothingEnabled=false;ctx.drawImage(images[index],0,0,c.width,c.height)}
slider.value=index;document.querySelector('#detail').textContent=`Pose ${index+1}/32 · source frame ${frames[index].source_frame} · alpha area ${frames[index].alpha_area.toFixed(1)} px`;}
button.onclick=()=>{playing=!playing;button.textContent=playing?'Pause':'Play';last=performance.now()};
slider.oninput=()=>{index=Number(slider.value);elapsed=index*record.frame_duration_ms;playing=false;button.textContent='Play';show()};
function update(now){if(playing){elapsed=(elapsed+(now-last)*Number(document.querySelector('#speed').value))%(32*record.frame_duration_ms+350);
const next=Math.min(31,Math.floor(elapsed/record.frame_duration_ms));if(next!==index){index=next;show()}}last=now;requestAnimationFrame(update)}
Promise.all(images.map(im=>im.decode())).then(()=>{show();last=performance.now();requestAnimationFrame(update)});
</script></main></html>'''
(args.output/'playback.html').write_text(page.replace('SOURCE',html.escape(args.preparation.stem)).replace('RECORD',json.dumps(record)),encoding='utf8')
print(json.dumps({'output':str(args.output),'frames':len(rows),'edge_frames':[r['pose'] for r in rows if r['touches_edge']],
                  'empty_frames':[r['pose'] for r in rows if r['alpha_bounds'] is None]}))
