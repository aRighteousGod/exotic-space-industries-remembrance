"""Local before/after viewer and offline acceptance for revised ammunition effects."""
from pathlib import Path
import argparse
import base64
import hashlib
import io
import json
import math
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import vivid_revision as revision
import showcase

REPO=revision.REPO
KEYS=revision.KEYS
REVIEW_KEYS=KEYS+['compound']
COLORS={'Sand':(190,165,117),'Concrete':(146,150,152),'Near-white':(239,237,226),'Dark':(28,33,39)}


def rgba_canvas(sprite):
    result=Image.new('RGBA',(128,128))
    if sprite:
        image,offset=sprite
        result.alpha_composite(image,(64+offset[0],64+offset[1]))
    return result


def load(source):
    showcase.SOURCE=source
    showcase.SHIPPING=source/'packed'
    showcase.DETAIL_ZOOM=showcase.FLIGHT_ZOOM=1
    _,sprites,_,_,_=showcase.load_sprites()
    return {key:{kind:[rgba_canvas(im) for im in sprites[key,kind]]
                 for kind in ['flight','residue']} for key in REVIEW_KEYS}


def encoded_sheet(frames):
    columns=8
    image=Image.new('RGBA',(128*columns,128*math.ceil(len(frames)/columns)))
    for i,frame in enumerate(frames):image.paste(frame,(128*(i%columns),128*(i//columns)))
    data=io.BytesIO();image.save(data,format='PNG')
    return {'src':'data:image/png;base64,'+base64.b64encode(data.getvalue()).decode(),
            'count':len(frames),'columns':columns}


def make_review(root):
    before=load(revision.OLD_FLIGHT)
    current=load(root/'flight')
    out=root/'review';out.mkdir(exist_ok=True)
    # Review labels use frame indexing, not arbitrary editor frame-rate defaults.
    data={key:{'before':{kind:encoded_sheet(seq) for kind,seq in before[key].items()},
               'current':{kind:encoded_sheet(seq) for kind,seq in current[key].items()}} for key in REVIEW_KEYS}
    native=revision.read(root/'flight/packed/manifest.json')['presentation_revision']=='nexus-native-r1'
    if native:
        from nexus_impact_viewer import build
        build(root)
    motion='Revised particles come from native NeXus simulations.' if native else 'Revised geometry uses retained particle identifiers.'
    html=HTML.replace('__DATA__',json.dumps(data)).replace('__GROUNDS__',json.dumps(COLORS)).replace('__MOTION__',motion)
    html=html.replace('__CANVAS_HEIGHT__',str(150*len(REVIEW_KEYS)))
    if native:html=html.replace('<p id="status">','<p><a href="../impact/review/index.html">Impact viewer / Original, Lean and Standard</a></p><p id="status">')
    (out/'index.html').write_text(html,encoding='utf-8')
    board=Image.new('RGB',(1480,112+len(REVIEW_KEYS)*180),'#121b20')
    d=ImageDraw.Draw(board)
    font=lambda size:ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',size)
    d.text((24,15),'AMMUNITION / BEFORE + AFTER',font=font(27),fill='#eee9da')
    d.text((24,55),'Default body 0.75 / effects 1.0. Each panel: 1x above, 4x below. Left previous / right revised.',font=font(16),fill='#a9bcbf')
    for row,key in enumerate(REVIEW_KEYS):
        y=112+row*180
        d.text((14,y+64),key.upper(),font=font(16),fill='#e5e8e2')
        for col,(ground,color) in enumerate(COLORS.items()):
            x=150+col*330
            d.rectangle((x,y,x+317,y+166),fill=color)
            ink='#e9f0ef' if ground=='Dark' else '#273239'
            if row==0:d.text((x+8,88),ground.upper(),font=font(13),fill='#abbabc')
            d.line((x+158,y+8,x+158,y+155),fill='#7e8989')
            for side,sequences in enumerate([before,current]):
                center=x+79+side*159
                im=sequences[key]['flight'][0]
                for zoom,cy in [(1,y+31),(4,y+111)]:
                    sprite=im.resize((128*zoom,128*zoom),Image.Resampling.LANCZOS)
                    # A local card keeps long wakes within their comparison half.
                    cell_height=56 if zoom==1 else 110
                    cell=Image.new('RGB',(156,cell_height),color)
                    # Origin shifted forward to fit the rearward trail.
                    cell.paste(sprite,(round(126-sprite.width/2),round(cell_height/2-sprite.height/2)),sprite)
                    board.paste(cell,(center-78,cy-cell_height//2))
    board.save(out/'comparison.png')
    # Retain a poster of several animation phases to expose topology, orbit and
    # particle motion which a single favored frame could conceal.
    contact=Image.new('RGB',(1440,80+len(REVIEW_KEYS)*145),'#182125')
    cd=ImageDraw.Draw(contact);cd.text((20,18),'REVISED EFFECTS / SIX PHASES ACROSS EACH NATIVE LOOP',font=font(24),fill='white')
    for row,key in enumerate(REVIEW_KEYS):
        y=80+row*145;cd.text((10,y+57),key.upper(),font=font(15),fill='#e4e8e2')
        count=len(current[key]['flight'])
        for col,frame in enumerate([round(i*(count-1)/5) for i in range(6)]):
            x=140+col*214
            im=current[key]['flight'][frame].resize((512,512),Image.Resampling.LANCZOS)
            cell=Image.new('RGB',(208,138),COLORS['Near-white'] if row%2 else COLORS['Dark'])
            cell.paste(im,(round(130-im.width/2),round(69-im.height/2)),im)
            contact.paste(cell,(x,y))
            cd.text((x+5,y+120),f'TICK {frame} / {count}',font=font(12),fill='#789090')
    contact.save(out/'phase-sheet.png')
    make_auxiliary_review(root,out)
    (out/'viewer-check.js').write_text(html.split('<script>')[1].split('</script>')[0],encoding='utf-8')
    subprocess.run(['node','--check',str(out/'viewer-check.js')],check=True)
    result=subprocess.run(['node',str(Path(__file__).with_name('check_vivid_viewer.cjs')),str(out/'index.html')],
        check=True,text=True,capture_output=True)
    revision.write(out/'viewer-function-check.json',json.loads(result.stdout))
    print(json.dumps({'viewer':str(out/'index.html'),'comparison':str(out/'comparison.png')}),flush=True)


def atlas_frame(root,sheets,index):
    tiles=[]
    for sheet in sheets:
        width,height=sheet['width'],sheet['height']
        columns=sheet.get('line_length',sheet['frames'])
        x,y=index%columns*width,index//columns*height
        atlas=Image.open(root/sheet['filename']).convert('RGBA')
        tiles.append(atlas.crop((x,y,x+width,y+height)))
    image=tiles[0]
    for tile in tiles[1:]:image=Image.alpha_composite(image,tile)
    return image


def make_auxiliary_review(root,out):
    font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',17)
    impacts=next(f for f in revision.read(root/'impact/packed/manifest.json')['families'] if f['key']=='arc')
    board=Image.new('RGB',(1440,800),'#182125');draw=ImageDraw.Draw(board)
    draw.text((20,15),'ARC IMPACTS / 4x / sampled ticks; last column fully clear',font=font,fill='#eeeeec')
    for row,(tier,variant) in enumerate([('lean','a'),('lean','b'),('standard','a'),('standard','b')]):
        sheets=[s for s in impacts['sheets'] if s['tier']==tier and s['variant']==variant]
        count=sheets[0]['frames'];indices=[round(i*(count-1)/5) for i in range(6)]
        y=55+row*180
        draw.text((15,y+60),tier.upper()+' '+variant.upper(),font=font,fill='#eeeeec')
        for col,index in enumerate(indices):
            tile=atlas_frame(root/'impact/packed',sheets,index)
            tile=tile.resize((tile.width*2,tile.height*2),Image.Resampling.LANCZOS)
            cell=Image.new('RGB',(208,150),COLORS['Near-white'] if row%2 else COLORS['Dark'])
            cell.paste(tile,((208-tile.width)//2,(150-tile.height)//2),tile)
            x=170+col*210;board.paste(cell,(x,y))
            draw.text((x+8,y+154),f'Tick {index}',font=font,fill='#a9bcbf')
    board.save(out/'arc-impact-phases.png')
    flight=revision.read(root/'flight/packed/manifest.json')
    board=Image.new('RGB',(1440,1100),'#182125');draw=ImageDraw.Draw(board)
    draw.text((20,15),'TRACERS + RESIDUE / 4x / ticks 0, 2, 4 | 0, 5, 10',font=font,fill='#eeeeec')
    for row,key in enumerate(KEYS):
        family=next(f for f in flight['families'] if f['key']==key)
        y=55+row*148;draw.text((12,y+56),key.upper(),font=font,fill='#eeeeec')
        for col,(kind,index) in enumerate([('tracer',0),('tracer',2),('tracer',4),('residue',0),('residue',5),('residue',10)]):
            sheets=[s for s in family['sheets'] if s['kind']==kind]
            tile=atlas_frame(root/'flight/packed',sheets,index).rotate(90,expand=True)
            tile=tile.resize((tile.width*2,tile.height*2),Image.Resampling.LANCZOS)
            cell=Image.new('RGB',(208,138),COLORS['Near-white'] if row%2 else COLORS['Dark'])
            cell.paste(tile,((208-tile.width)//2,(138-tile.height)//2),tile)
            board.paste(cell,(170+col*210,y))
    board.save(out/'tracer-residue-phases.png')


def audit(root):
    marker=revision.read(root/'flight/packed/manifest.json')['presentation_revision']
    if marker=='vivid-r1':
        for item in revision.read(root/'baseline.json')['sources']:
            assert revision.sha(REPO/item['path'])==item['sha256']
    recipes={f['key']:f for f in revision.read(root/'flight/catalogue.json')['families']}
    inv=revision.inventory(root,marker)
    for item in inv['retained']:
        assert item['before_sha256']==item['after_sha256']
    metrics=[]
    for kind in ['flight','impact']:
        manifest=revision.read(root/kind/'packed/manifest.json')
        for family in manifest['families']:
            for sheet in family['sheets']:
                if kind=='flight':
                    expected={'body':8,'flight':recipes[family['key']].get('flight_frames',8),'tracer':6,'residue':12}
                    assert sheet['frames']==expected[sheet['kind']]
                else:
                    assert sheet['frames']==(12 if sheet['tier']=='lean' else 24)
                path=root/kind/'packed'/sheet['filename']
                assert revision.sha(path)==sheet['sha256']
                pixels,depth,_=revision.read_frame(path)
                assert depth==16 and sheet['lossless_verified']
                columns=sheet.get('line_length',sheet['frames'])
                assert pixels.shape==(sheet['height']*math.ceil(sheet['frames']/columns),sheet['width']*columns,8)
                if sheet.get('revision')!=marker:continue
                seen=set()
                for i in range(sheet['frames']):
                    x,y=i%columns*sheet['width'],i//columns*sheet['height']
                    frame=pixels[y:y+sheet['height'],x:x+sheet['width']]
                    seen.add(hashlib.sha256(frame.tobytes()).hexdigest())
                    if sheet.get('rigid_body'):assert np.any(frame[:,:,-2:]),'Rigid body frame is empty'
                    if kind=='impact' and i==sheet['frames']-1:assert not np.any(frame[:,:,-2:])
                if sheet.get('rigid_body'):
                    assert kind=='flight' and sheet['kind']=='body' and sheet['frames']==8
                    native=revision.read(root/family['native_sources']['body']['source']/'components.json')
                    assert native.get('rigid_body') and native.get('body_spec')
                    assert np.any(pixels[:,:,-2:]),'Required body role is empty'
                else:assert len(seen)>=min(4,sheet['frames'])
                metrics.append({'file':sheet['filename'],'frames':sheet['frames'],'unique_frames':len(seen)})
    # Execute the existing fixtures against both staged tables without copying a
    # mod or launching Factorio. package.loaded redirects only those two records.
    lua=f'''ei_graphics_6_path="__exotic-space-industries-remembrance-graphics-6__/"
package.loaded["lib/bullet-visual-assets"]=dofile({json.dumps((root/'flight/packed/bullet-visual-assets.lua').as_posix())})
package.loaded["lib/bullet-impact-assets"]=dofile({json.dumps((root/'impact/packed/bullet-impact-assets.lua').as_posix())})
dofile(arg[1])
'''
    checks=[]
    for target in ['scripts/qc/bullet-visuals/test_scale.lua','scripts/qc/bullet-impacts/test_effects.lua']:
        # The impact fixture interprets arg[1] as the finalizer. Clear script
        # arguments before evaluating it through the wrapper.
        fixture=root/('staged-'+Path(target).name)
        configured=lua.replace('dofile(arg[1])','arg={};dofile('+json.dumps(target)+')')
        fixture.write_text(configured)
        result=subprocess.run([str(REPO/'.tools/lua-5.4.8/lua54.exe'),str(fixture)],cwd=REPO,text=True,capture_output=True)
        assert result.returncode==0,result.stdout+result.stderr
        checks.append({'fixture':target,'output':result.stdout.strip()})
    for kind in ['flight','impact']:
        source=(root/kind/'packed'/('bullet-visual-assets.lua' if kind=='flight' else 'bullet-impact-assets.lua')).read_text()
        assert not any(speed!='1' for speed in __import__('re').findall(r'animation_speed=([0-9.]+)',source))
    body_retained=sum('/bullet-visuals/' in item['target'] and '-body-' in item['target'] for item in inv['retained'])
    report={'passed':True,'changed_pngs':len(inv['changes'])-2,'unchanged_pngs':len(inv['retained']),'bodies_unchanged':body_retained,
        'animation_frames_per_game_tick':1,'atlases':metrics,'offline_lua':checks,
        'native_factorio_validation':False,'browser_playback_reviewed':False}
    if marker=='nexus-native-r1':
        from nexus_pack import review_bindings
        report['binding']=review_bindings(root)
    revision.write(root/'offline-audit.json',report)
    print(json.dumps(report),flush=True)


HTML='''<!doctype html><html lang="en"><meta charset="utf-8"><title>Ammunition review</title>
<style>body{margin:28px auto;background:#141d22;color:#e7e9e1;font:16px system-ui;max-width:1460px}h1{font-size:32px}p{color:#a8bbbf}select,button{background:#25353d;color:#eef;border:1px solid #667a82;padding:8px;margin:6px;font:inherit}canvas{width:100%;height:auto;border:1px solid #52656a}label{display:inline-block}a{color:#a8d9e7}</style>
<h1>Ammunition / body and effect comparison</h1><p>One frame per game tick. Default body scale 0.75 / effects 1.0. __MOTION__ Travel and compositing are illustrative; this is not a game capture.</p>
<label>Surface <select id="ground"></select></label><label>Design <select id="design"><option value="current">Revised</option><option value="before">Previous</option></select></label>
<label>View <select id="view"><option value="pose">Stationary detail</option><option value="single">Single shots</option><option value="burst">Sustained fire</option></select></label>
<label>Scale <select id="zoom"><option value="1">Actual size</option><option value="4">4x detail</option></select></label><label>Speed <select id="speed"><option value="1">Normal / 60 fps</option><option value="0.25">Quarter speed</option></select></label>
<button id="pause">Pause</button><button id="step">Next tick</button><canvas id="canvas" width="1440" height="__CANVAS_HEIGHT__"></canvas>
<p id="status">Loading local atlases...</p><p><a href="comparison.png">Four-background comparison</a> / <a href="phase-sheet.png">Animation phase sheet</a></p>
<script>
const data=__DATA__,grounds=__GROUNDS__,keys=Object.keys(data),canvas=document.getElementById('canvas'),ctx=canvas.getContext('2d');
const controls=Object.fromEntries(['ground','design','view','zoom','speed'].map(k=>[k,document.getElementById(k)]));
for(const name of Object.keys(grounds)){let o=document.createElement('option');o.value=o.textContent=name;controls.ground.appendChild(o)}
let ready=false,paused=false,tick=0,previous=0;
const sheets=[];for(const key of keys)for(const design of ['before','current'])for(const part of ['flight','residue'])sheets.push(data[key][design][part]);
Promise.all(sheets.map(s=>new Promise((resolve,reject)=>{s.image=new Image;s.image.onload=resolve;s.image.onerror=reject;s.image.src=s.src}))).then(()=>{ready=true;document.getElementById('status').textContent='Loaded all '+keys.length+' families. Each family wraps at its own sprite duration: '+keys.map(k=>k+' '+data[k].current.flight.count+' ticks').join(' / ');draw()}).catch(e=>{document.getElementById('status').textContent='Atlas load failed: '+e});
function sprite(s,index,x,y,zoom,alpha=1){if(!s.count)return;index=((Math.floor(index)%s.count)+s.count)%s.count;ctx.globalAlpha=alpha;ctx.drawImage(s.image,index%s.columns*128,Math.floor(index/s.columns)*128,128,128,x-64*zoom,y-64*zoom,128*zoom,128*zoom);ctx.globalAlpha=1}
function draw(){if(!ready)return;ctx.fillStyle='rgb('+grounds[controls.ground.value].join(',')+')';ctx.fillRect(0,0,canvas.width,canvas.height);let z=+controls.zoom.value;
keys.forEach((key,row)=>{let y=row*150+82,s=data[key][controls.design.value];ctx.save();ctx.beginPath();ctx.rect(0,row*150,1440,150);ctx.clip();ctx.fillStyle=controls.ground.value==='Dark'?'#e9eeee':'#1c282c';ctx.font='18px system-ui';ctx.fillText(key.toUpperCase(),16,row*150+27);ctx.strokeStyle='#789090';ctx.beginPath();ctx.moveTo(0,row*150+149);ctx.lineTo(1440,row*150+149);ctx.stroke();
if(controls.view.value==='pose')sprite(s.flight,tick,820,y,z);else{let interval=controls.view.value==='burst'?8:80,latest=Math.floor(tick/interval);for(let shot=latest-20;shot<=latest;shot++){let age=tick-shot*interval,x=80+age*12;if(age<0||x>1700)continue;for(let e=0;e<=age;e+=8){let decay=age-e;if(decay<12)sprite(s.residue,decay,80+e*12,y,z,Math.min(1,(12-decay)/10));}sprite(s.flight,age,x,y,z);}}ctx.restore()});}
document.getElementById('pause').onclick=()=>{paused=!paused;document.getElementById('pause').textContent=paused?'Play':'Pause'};
document.getElementById('step').onclick=()=>{paused=true;document.getElementById('pause').textContent='Play';tick=Math.floor(tick)+1;draw()};for(const c of Object.values(controls))c.onchange=draw;
function animate(now){if(previous&&!paused)tick+=Math.min(100,now-previous)*.06*+controls.speed.value;previous=now;draw();requestAnimationFrame(animate)}requestAnimationFrame(animate);
</script></html>'''


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--audit',action='store_true')
    args=parser.parse_args()
    if args.audit:audit(args.root.resolve())
    else:make_review(args.root.resolve())
