"""Sprite-scale concept comparisons and an interactive, illustrative firing view.

Display composites only. Production pixels are packed losslessly by pack.py;
this viewer does not emulate Factorio lighting, projectile physics or native beams.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
from PIL import Image, ImageDraw, ImageEnhance, ImageFont, ImageOps

ROOT = Path(__file__).resolve().parents[4]
COLORS = {'sand': (185, 154, 101), 'concrete': (164, 164, 164),
          'near-white': (240, 243, 244), 'dark': (22, 31, 25)}


def font(size):
    return ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)


def frames(root, key, kind):
    folder = root/'renders-r2'/key
    mapping = json.loads((folder/'presentation.json').read_text())['mapping']
    render = json.loads((folder/'factorio-preset-render-manifest.json').read_text())
    size = tuple(render['scene']['resolution'])
    packed = json.loads((root/'packed/manifest.json').read_text())
    scale = packed['scale']
    display_size = tuple(round(n*scale) for n in size)
    family = next(f for f in packed['families'] if f['key'] == key)
    def layer(part, index, multiplier=1, offset_y=0):
        picture = Image.new('RGBA', size)
        for row in mapping:
            if row['kind'] == part and row['index'] == index:
                picture = Image.alpha_composite(picture, Image.open(folder/'Object'/f"{row['frame']:04d}.png").convert('RGBA'))
        if multiplier != 1 or offset_y:
            cx, cy = size[0]/2, size[1]/2
            picture = picture.transform(size, Image.Transform.AFFINE,
                (1/multiplier, 0, cx-cx/multiplier, 0, 1/multiplier, cy-(cy+offset_y)/multiplier),
                resample=Image.Resampling.BICUBIC)
        return picture
    result = []
    for index in sorted({row['index'] for row in mapping if row['kind'] == kind}):
        if packed.get('separate_body'):
            body_scale = packed['default_body_scale']
            effect_scale = packed['default_effect_scale']
            offset = family.get('flight_body_anchor', 0)*32/scale*(body_scale-effect_scale) if kind == 'flight' else 0
            frame = layer(kind, index, effect_scale, offset)
            if kind == 'flight':
                frame = Image.alpha_composite(frame, layer('body', index, body_scale))
        else:
            frame = layer(kind, index)
        if frame.size != display_size:
            frame = frame.resize(display_size, Image.Resampling.LANCZOS)
        result.append(frame)
    return result


def backgrounds(out):
    profile = json.loads((ROOT/'.codex/esir/factorio-development.json').read_text())
    data = (ROOT/profile['engine_path']).parents[2]/'data/base/graphics/terrain'
    names = {'sand': 'sand-1.png', 'concrete': 'concrete/concrete.png', 'dark': 'grass-1.png'}
    images, provenance = {}, []
    for key, name in names.items():
        source = data/name
        # Natural-ground atlases have transparent separator rows near the top.
        crop = (0, 0, 512, 256) if key == 'concrete' else (0, 320, 512, 576)
        tex = Image.open(source).convert('RGBA').crop(crop)
        if tex.getchannel('A').getextrema()[0] != 255:
            raise ValueError('Background crop includes a transparent atlas separator: '+key)
        tile = Image.new('RGBA', tex.size, COLORS[key])
        tile = Image.alpha_composite(tile, tex).convert('RGB').resize((256, 128), Image.Resampling.LANCZOS)
        if key == 'dark':
            tile = ImageEnhance.Brightness(tile).enhance(.30)
        images[key] = tile
        provenance.append({'path': str(source), 'sha256': hashlib.sha256(source.read_bytes()).hexdigest(), 'crop': crop})
    images['near-white'] = ImageOps.colorize(ImageOps.grayscale(images['concrete']), '#e9edf0', '#fcfdfd')
    for key, tile in images.items():
        tile.save(out/f'ground-{key}.png')
    return images, {'engine_version': profile['engine_version'], 'sources': provenance,
                    'derived_backgrounds': {'near-white': 'concrete luminance mapped to pale gray',
                                            'dark': 'grass brightness multiplied by 0.30'}}


def paint_ground(canvas, tile, box):
    x, y, width, height = box
    fill = Image.new('RGB', (width, height))
    for row in range(0, height, tile.height):
        for col in range(0, width, tile.width):
            fill.paste(tile, (col, row))
    canvas.paste(fill, (x, y))


def place(canvas, sprite, center, scale=1, angle=90):
    sprite = sprite.rotate(angle, resample=Image.Resampling.BICUBIC)
    if scale != 1:
        sprite = sprite.resize((round(sprite.width*scale), round(sprite.height*scale)), Image.Resampling.NEAREST)
    canvas.paste(sprite, (round(center[0]-sprite.width/2), round(center[1]-sprite.height/2)), sprite)


def run(root, before):
    out = root/'review'
    out.mkdir(exist_ok=True)
    display = out/'display'
    display.mkdir(exist_ok=True)
    packed = json.loads((root/'packed/manifest.json').read_text())
    authored = json.loads((root/'catalogue.json').read_text())
    resolution = authored.get('render_resolution', 128)
    if round(resolution*packed['scale']) != 128:
        raise ValueError('Viewer requires a 128-pixel equivalent canvas at the default display scale')
    keys = [f['key'] for f in packed['families']]
    textures, provenance = backgrounds(out)
    catalogue = {'fps': 60, 'speed_pixels_per_tick': 12, 'families': [], 'grounds': list(COLORS)}
    assertions = []
    for key in keys:
        folder = root/'renders-r2'/key
        render = json.loads((folder/'factorio-preset-render-manifest.json').read_text())
        presentation = json.loads((folder/'presentation.json').read_text())
        body = presentation['rigid_body_audit']
        rigid = len(body) == 8 and all(row['vertices'] == body[0]['vertices'] for row in body)
        device = render['scene']['cycles_device']
        checks = {'family': key, 'rigid_body': rigid, 'opaque_bodies': all(row['opaque_body'] for row in body),
                  'no_outline_geometry': presentation['outline_geometry'] is False,
                  'framing_passed': render['preflight']['passed'], 'quality': render['quality'],
                  'gpu_only': device['scene_device'] == 'GPU' and device['include_cpu'] is False,
                  'frame_size': render['scene']['resolution'],
                  'lossless_sheets': all(s['lossless_verified'] for f in packed['families'] if f['key'] == key for s in f['sheets'])}
        if not all(checks[name] for name in ('rigid_body', 'opaque_bodies', 'no_outline_geometry', 'framing_passed', 'gpu_only', 'lossless_sheets')):
            raise ValueError('Concept checks failed: '+str(checks))
        if checks['quality'] != 'ultra' or checks['frame_size'] != [resolution, resolution]:
            raise ValueError('Unexpected concept output settings')
        assertions.append(checks)
        family = {'key': key, 'current': {}, 'previous': {}}
        for label, source in [('current', root), ('previous', before)]:
            for kind in ('flight', 'tracer', 'residue'):
                pictures = frames(source, key, kind)
                paths = []
                for index, picture in enumerate(pictures):
                    name = f'{label}-{key}-{kind}-{index}.png'
                    picture.save(display/name)
                    paths.append('display/'+name)
                family[label][kind] = paths
        catalogue['families'].append(family)

    sheet = Image.new('RGB', (1160, 116+144*len(keys)), '#20272b')
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 12), 'FACETED ROUNDS / ULTRA', font=font(24), fill='white')
    draw.text((20, 46), 'Default sprite scale | previous revision / current revision | terrain composites, not game captures', font=font(15), fill='#c2cbd0')
    for col, key in enumerate(COLORS):
        draw.text((136+col*256+10, 78), key.upper(), font=font(15), fill='white')
    for row, key in enumerate(keys):
        y = 106+row*144
        draw.text((12, y+51), key.upper(), font=font(17), fill='white')
        old, new = frames(before, key, 'flight')[0], frames(root, key, 'flight')[0]
        for col, ground in enumerate(COLORS):
            x = 136+col*256
            paint_ground(sheet, textures[ground], (x, y, 256, 128))
            place(sheet, old, (x+64, y+69))
            place(sheet, new, (x+192, y+69))
            draw.line((x+128, y+10, x+128, y+118), fill='#828985')
            label_color = '#f3f6f8' if ground == 'dark' else '#242829'
            draw.text((x+12, y+8), 'PREVIOUS', font=font(12), fill=label_color)
            draw.text((x+140, y+8), 'CURRENT', font=font(12), fill=label_color)
    sheet.save(out/'comparison.png')

    detail = Image.new('RGB', (1080, 64+250*math.ceil(len(keys)/3)), '#20272b')
    d = ImageDraw.Draw(detail)
    d.text((20, 12), 'BODY AND PARTICLE DETAIL / 4x nearest-pixel enlargement', font=font(21), fill='white')
    for i, key in enumerate(keys):
        x, y = (i%3)*360, 64+(i//3)*250
        paint_ground(detail, textures['near-white'], (x+8, y, 344, 192))
        place(detail, frames(root, key, 'flight')[0], (x+214, y+94), scale=4)
        d.text((x+16, y+209), key.upper(), font=font(20), fill='white')
    detail.save(out/'detail.png')
    record = {'status': 'passed', 'scope': 'render, geometry and packing only',
              'native_game_validation': False, 'continuous_motion_review': False,
              'assertions': assertions, 'backgrounds': provenance, 'viewer': catalogue}
    (out/'review-checks.json').write_text(json.dumps(record, indent=2)+'\n')
    html = HTML.replace('__CATALOGUE__', json.dumps(catalogue)).replace('__HEIGHT__', str(144*len(keys)))
    (out/'index.html').write_text(html, encoding='utf-8')
    print(json.dumps({'review': str(out/'index.html'), 'families': keys, 'checks': 'passed'}))


HTML = '''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Faceted rounds - Ultra sprite review</title>
<style>
body{background:#151b20;color:#edf1f2;font:16px system-ui;margin:32px auto;max-width:1200px;padding:0 20px}
h1{font-size:32px;margin-bottom:8px}p{color:#b8c4cc;line-height:1.55;max-width:1000px}
button,select{font:inherit;background:#26343e;color:#edf1f2;border:1px solid #587182;border-radius:4px;padding:8px 12px}
.controls{display:flex;gap:14px;flex-wrap:wrap;align-items:center;margin:18px 0}
label{display:flex;align-items:center;gap:8px}canvas{display:block;width:1152px;max-width:100%;border:1px solid #587182}
img{max-width:100%;display:block;margin:24px 0}a{color:#81ccea}.note{font-size:14px}
</style>
<h1>Faceted rounds</h1><p>Ultra ammunition sprites with rigid material faces, conventional tracers for the first three
magazines, and distinct angular particles for exotic rounds. Broad shaded faces provide contrast without a perimeter outline.</p>
<div class="controls">
<label>Family <select id="family"><option value="all">All families</option></select></label>
<label>Ground <select id="ground"><option>sand</option><option>concrete</option><option>near-white</option><option>dark</option></select></label>
<label>Design <select id="design"><option value="current">Current revision</option><option value="previous">Previous revision</option></select></label>
<label>View <select id="mode"><option value="single">Single shots</option><option value="burst">Sustained fire</option><option value="pose">Stationary detail</option><option value="tracer">Instant-hit strip detail</option></select></label>
<label>Speed <select id="speed"><option value="1">1x / 60 fps</option><option value="0.25">Quarter speed</option></select></label>
<label>Zoom <select id="zoom"><option value="1">1x sprites</option><option value="4">4x detail</option></select></label>
<button id="pause">Pause</button><button id="step">Step frame</button>
</div><canvas id="motion" width="1152" height="__HEIGHT__"></canvas>
<p class="note">Illustrative compositing at 720 pixels/second, with sustained shots eight ticks apart.
This is not a game capture and does not emulate native lighting, projectile speed, beam stretching or collisions.
Residue uses twelve display ticks and eight-tick emission spacing. A narrow browser can shrink the 1x view;
the still images retain exact pixel dimensions.</p>
<h2>At delivered sprite scale</h2><img src="comparison.png" alt="Earlier and faceted sprites on four textured backgrounds">
<h2>Enlarged construction</h2><img src="detail.png" alt="Faceted bodies and angular particles enlarged four times">
<p><a href="review-checks.json">Render and packing checks</a> / <a href="comparison.png">Full-resolution comparison</a></p>
<script>
const spec=__CATALOGUE__, canvas=document.querySelector('canvas'), ctx=canvas.getContext('2d');
const controls=Object.fromEntries(['family','ground','design','mode','speed','zoom'].map(id=>[id,document.getElementById(id)]));
for(const f of spec.families){const option=document.createElement('option');option.value=f.key;option.textContent=f.key;controls.family.appendChild(option);}
const images={}, paths=[...spec.grounds.map(g=>'ground-'+g+'.png'),...spec.families.flatMap(f=>Object.values(f.current).flat().concat(Object.values(f.previous).flat()))];
let tick=0,previous=0,paused=false,ready=false;
Promise.all(paths.map(path=>new Promise((resolve,reject)=>{let im=new Image(); im.onload=()=>{images[path]=im;resolve()};im.onerror=reject;im.src=path;}))).then(()=>{ready=true;draw()}).catch(e=>{document.querySelector('p').textContent='Could not load review images: '+e});
function sprite(paths,frame,x,y,zoom){if(!paths.length)return; const im=images[paths[((frame%paths.length)+paths.length)%paths.length]];
 ctx.save();ctx.translate(x,y);ctx.rotate(Math.PI/2);ctx.imageSmoothingEnabled=false;ctx.drawImage(im,-64*zoom,-64*zoom,128*zoom,128*zoom);ctx.restore();}
function draw(){if(!ready)return;const ground=images['ground-'+controls.ground.value+'.png'],design=controls.design.value,mode=controls.mode.value,zoom=+controls.zoom.value;
 const visible=spec.families.filter(f=>controls.family.value==='all'||controls.family.value===f.key);
 if(canvas.height!==visible.length*144)canvas.height=visible.length*144;
 ctx.fillStyle=ctx.createPattern(ground,'repeat');ctx.fillRect(0,0,canvas.width,canvas.height);
 for(let row=0;row<visible.length;row++){const f=visible[row],y=row*144+79,assets=f[design];
  ctx.fillStyle=controls.ground.value==='dark'?'#edf5fa':'#192127';ctx.font='16px system-ui';ctx.fillText(f.key.toUpperCase(),14,row*144+24);
  ctx.strokeStyle='#75818366';ctx.beginPath();ctx.moveTo(0,(row+1)*144);ctx.lineTo(canvas.width,(row+1)*144);ctx.stroke();
  if(mode==='pose'||mode==='tracer'){sprite(assets[mode==='pose'?'flight':'tracer'],Math.floor(tick),canvas.width*.57,y,zoom);continue;}
  const interval=mode==='burst'?8:100,latest=Math.floor(tick/interval);
  for(let n=Math.max(0,latest-14);n<=latest;n++){const age=tick-n*interval,x=96+age*spec.speed_pixels_per_tick;
   if(x>canvas.width+80)continue;
   for(let emission=0;emission<=age;emission+=8){const decay=Math.floor(age-emission);if(decay>=12||!assets.residue.length)continue;
    sprite(assets.residue,decay,96+emission*spec.speed_pixels_per_tick,y,zoom);}
   sprite(assets.flight,Math.floor(age),x,y,zoom);
  }
 }
}
document.getElementById('pause').onclick=()=>{paused=!paused;document.getElementById('pause').textContent=paused?'Play':'Pause';};
document.getElementById('step').onclick=()=>{paused=true;document.getElementById('pause').textContent='Play';tick=Math.floor(tick)+1;draw();};
Object.values(controls).forEach(c=>c.onchange=draw);
function animate(now){if(previous&&!paused)tick+=Math.min(now-previous,100)*.06*(+controls.speed.value);previous=now;draw();requestAnimationFrame(animate);}
requestAnimationFrame(animate);
</script></html>'''


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, required=True)
    parser.add_argument('--before', type=Path, required=True)
    args = parser.parse_args()
    run(args.root.resolve(), args.before.resolve())
