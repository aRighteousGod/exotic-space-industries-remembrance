"""Make a single-play WebP of each complete turret shot from its final sheets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import math
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

import numpy as np
from PIL import Image,ImageEnhance,ImageFilter

from batch import REPO
from scar_maps import FAMILIES
from scar_publish import Atlas,FFMPEG,SIZE,checksum,dump
from shot_layers import L,TARGETS,Targets,centered,composite,element,inset,native_window,night
from spectral_motion import IMPACTS,TITLES
from spectral_preview import frames

HITS=Path("D:/ESIR/plasma-target-hits")
WIDTH,HEIGHT=1120,624
WORLD_SIZE=(1750,780)
PITCH=22.5
TURRET=(115,415)
CENTRE=(1042,390)
APPROACH=24
LAUNCH=9
IMPACT=LAUNCH+APPROACH
FPS=30
TOTAL=IMPACT+270
LIMIT=10_000_000


def camera_parameters(frame):
    progress=min(1,max(0,(frame-LAUNCH)/APPROACH))
    pan=progress*progress*(3-2*progress)
    scale=(1+.20*pan)/1.25
    initial_x=CENTRE[0]/1.25
    target_x=initial_x+(605-initial_x)*pan
    return scale,CENTRE[0]-target_x/scale,CENTRE[1]-(HEIGHT/2)/scale


def camera(image,frame):
    scale,x,y=camera_parameters(frame)
    return image.transform((WIDTH,HEIGHT),Image.Transform.AFFINE,
                           (1/scale,0,x,0,1/scale,y),Image.Resampling.BICUBIC)


def ground():
    config=json.loads((REPO/".codex/esir/factorio-development.json").read_text())
    terrain=(REPO/config["engine_path"]).resolve().parents[2]/"data/base/graphics/terrain"
    rng=np.random.default_rng(820)
    fields=[]
    for name in ("dirt-5","dirt-7"):
        layer=Image.new("RGB",WORLD_SIZE)
        with Image.open(terrain/(name+".png")) as atlas:
            patch=256
            tile_size=round(PITCH*4)
            tiles=[atlas.crop((i*patch,320,(i+1)*patch,320+patch)).convert("RGB").resize(
                (tile_size,tile_size),Image.Resampling.LANCZOS) for i in range(atlas.width//patch)]
        for y in range(0,WORLD_SIZE[1],tile_size):
            for x in range(0,WORLD_SIZE[0],tile_size):
                layer.paste(tiles[rng.integers(len(tiles))],(x,y))
        fields.append(layer)
    blend=Image.fromarray(rng.integers(40,215,(5,9),dtype=np.uint8)).resize(WORLD_SIZE,Image.Resampling.BICUBIC)
    plate=ImageEnhance.Brightness(Image.composite(*fields,blend)).enhance(.83).convert("RGBA")
    sprite=REPO/"exotic-space-industries-remembrance-graphics-1/graphics/entities/plasma-turret_animation.png"
    with Image.open(sprite) as sheet:
        # The prototype has 64 clockwise directions in eight columns. Index 16 fires east.
        cell=sheet.crop((0,2*512,512,3*512))
    side=round(512*.7*PITCH/32)
    turret=cell.resize((side,side),Image.Resampling.LANCZOS)
    plate.alpha_composite(turret,(TURRET[0]-side//2,TURRET[1]-side//2))
    muzzle=(round(TURRET[0]+side*.395),round(TURRET[1]-side*.10))
    return plate,muzzle


def shot_position(muzzle,i):
    age=(i-LAUNCH)/APPROACH
    distance=math.dist(muzzle,CENTRE)/PITCH
    travel=(math.sqrt(.165**2+4*.065*distance)-.165)/.13
    tick=age*travel
    u=(.165*tick+.065*tick*tick)/distance
    return (round(muzzle[0]+(CENTRE[0]-muzzle[0])*u),round(muzzle[1]+(CENTRE[1]-muzzle[1])*u)),round(tick)


def action(root,assets,family,qa,maps,evidence,poses=range(TOTAL)):
    field,muzzle=ground()
    base=night(field.convert("RGB"),(.63,.72,.87))
    folder=root/"final"/family
    art=assets/family
    sources=json.loads((art/"emission.json").read_text())
    hit=json.loads((art/"hit.json").read_text())
    targets=Targets(art,hit,PITCH,CENTRE,IMPACT)
    flight=sources["flight"]
    small=(round(2*PITCH),)*2
    def projectile_sheet(key):
        return [cell.resize(small,L) for cell in frames(art/flight[key],128,flight["frames"],flight["columns"])]
    ball,ball_light=projectile_sheet("source"),projectile_sheet("file")
    px=PITCH/64
    burst=Atlas(art,[v["source"] for v in sources["explosion"]],(SIZE,SIZE),px)
    burst_light=Atlas(art,[v["file"] for v in sources["explosion"]],(SIZE,SIZE),px)
    glass=Atlas(folder,qa["pages"]["glass"],qa["frame_size"],px)
    glow=Atlas(folder,qa["pages"]["glow"],qa["frame_size"],px)
    full=tuple(round(v-round(SIZE*px)/2) for v in CENTRE)
    corner=tuple(round(v+p*px) for v,p in zip(full,qa["bounds"][:2]))
    cold_original=Image.open(folder/qa["cold_file"]).convert("RGBA")
    cold=element("glass",cold_original.resize(burst.output_size,L),None,full,ambient=(.68,.74,.84))
    hero=maps["frames"][120]["hero_xy"]
    center=(round(SIZE/2+64*hero[0]),round(SIZE/2-64*hero[1]))
    window=(164,96)
    tl=(center[0]-window[0]//2,center[1]-window[1]//2)
    terrain_box=tuple(round(v) for v in (full[0]+tl[0]*px,full[1]+tl[1]*px,
                       full[0]+(tl[0]+window[0])*px,full[1]+(tl[1]+window[1])*px))
    detail_ground=base.crop(terrain_box).resize(window,L)
    cold_detail=element("glass",cold_original.crop((*tl,tl[0]+window[0],tl[1]+window[1])),None,(0,0),
                        ambient=(.68,.74,.84))
    def track_box(at,i,half):
        scale,cx,cy=camera_parameters(i)
        x,y=(at[0]-cx)*scale,(at[1]-cy)*scale
        return (round(x-half),round(y-half),round(x+half),round(y+half))
    pose=-1
    try:
        for i in poses:
            age=(i-IMPACT)*2
            hosts,hits=targets.draw(i)
            layers=[]
            if 0<=age<480:
                if pose!=age//4:
                    pose=age//4
                    scar=element("glass",glass.get(pose),glow.get(pose),corner,strength=1.14,ambient=(.68,.74,.84))
                    if age>=200:
                        detail=element("glass",native_window(glass,pose,center,window,qa["bounds"]),
                            native_window(glow,pose,center,window,qa["bounds"]),(0,0),strength=1.14,ambient=(.68,.74,.84))
                layers.append(scar)
            elif age>=480:
                layers.append(cold)
                detail=cold_detail
            layers.extend(hosts)
            if LAUNCH<=i<=IMPACT:
                xy,idx=shot_position(muzzle,i)
                idx%=len(ball)
                layers.append(centered("projectile",ball[idx],ball_light[idx],xy,strength=1.18))
            if LAUNCH<=i<LAUNCH+5:
                # A pulse cast on the barrel by this family's own flight emission.
                side=(78,88,72,56,40)[i-LAUNCH]
                pulse=ball_light[0].resize((side,side),L).filter(ImageFilter.GaussianBlur(4))
                layers.append(centered("muzzle",None,pulse,muzzle,strength=(1.6,1.4,1,.55,.22)[i-LAUNCH]))
            if 0<=age<192:
                layers.append(element("blast",burst.get(age),burst_light.get(age),full,strength=1.12))
            layers.extend(hits)
            def draw(skip=""):
                world=composite(base,layers,skip)
                image=camera(world,i)
                if 0<=age<106:
                    x,y=targets.anchor(0,i)
                    crop=world.crop((round(x-48),round(y-28),round(x+48),round(y+28)))
                    inset(image,crop,"Target detail",min(1,(age+2)/8,(106-age)/10))
                if age>=200:
                    close=composite(detail_ground,[detail],skip)
                    inset(image,close,"Glass detail",min(1,(age-198)/12))
                return image
            image=draw()
            def compare(name,skip,box):
                evidence[name]=(i,box,np.asarray(image.crop(box)).astype(np.int16),
                                np.asarray(draw(skip).crop(box)).astype(np.int16))
            if i==LAUNCH+1:compare("barrel discharge","muzzle glow",track_box(muzzle,i,40))
            if i==LAUNCH+16:compare("projectile glow","projectile glow",track_box(xy,i,28))
            if age==30:
                for j,(name,*_) in enumerate(TARGETS):
                    compare(name+" attached glow",name+" surface glow",track_box(targets.anchor(j,i),i,38))
                compare("detached spark glow","lead biter sparks glow",(22,HEIGHT-166,231,HEIGHT-46))
            if age==42:compare("explosion glow","blast glow",track_box(CENTRE,i,255))
            if age in (300,440):
                compare("scar glow "+str(age),"glass glow",(22,HEIGHT-166,231,HEIGHT-46))
            if age==490:compare("settled glass","glass",track_box(CENTRE,i,190))
            yield image
    finally:
        for sheet in (glass,glow,burst,burst_light):sheet.close()
        cold_original.close()


def encode(raw,path,quality):
    cmd=[FFMPEG,"-nostdin","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
         "-s",f"{WIDTH}x{HEIGHT}","-r",str(FPS),"-i",str(raw),"-an","-c:v","libwebp_anim",
         "-quality",str(quality),"-compression_level","5","-loop","1","-f","webp",str(path)]
    subprocess.run(cmd,check=True)


def verify(path,evidence):
    # Compare decoded pixels to the same composed frame with a single light
    # map disabled. Restrict the projection to pixels the map actually changes.
    spans={}
    for name,(frame,*_) in evidence.items():
        spans.setdefault(round((frame+.5)*1000/FPS),[]).append(name)
    scores={}
    elapsed=0
    hold=None
    hold_delta=0.
    with Image.open(path) as film:
        assert film.is_animated and film.size==(WIDTH,HEIGHT) and film.info.get("loop")==1
        for i in range(film.n_frames):
            film.seek(i);film.load()
            end=elapsed+film.info["duration"]
            for stamp,names in spans.items():
                if elapsed<=stamp<end:
                    for name in names:
                        _,box,reference,off=evidence[name]
                        actual=np.asarray(film.crop(box).convert("RGB")).astype(np.float32)
                        delta=(reference-off).astype(np.float32)
                        strength=np.abs(delta).max(2)
                        mask=strength>=max(3,float(strength.max())*.19)
                        assert np.count_nonzero(mask)>=3,(name,strength.max(),np.count_nonzero(mask))
                        a=delta[mask]
                        projection=float(((actual-off)[mask]*a).sum()/(a*a).sum())
                        rms=float(np.mean((actual[mask]-reference[mask])**2)**.5)
                        assert .46<projection<1.65,(name,projection,rms)
                        scores[name]={"pixels":int(mask.sum()),"decoded_fraction":round(projection,3),"rms_255":round(rms,2)}
            if end>9250:
                still=np.asarray(film.convert("RGB"),dtype=np.int16)
                if hold is None:hold=still
                else:hold_delta=max(hold_delta,float(np.abs(still-hold).mean()))
            elapsed=end
        assert len(scores)==len(evidence)==11 and abs(elapsed-1000*TOTAL/FPS)<3 and hold is not None and hold_delta<.5
        return {"size":[WIDTH,HEIGHT],"decoded_frames":film.n_frames,"duration_ms":elapsed,"play_count":1,
                "input_fps":FPS,"decoded_layer_checks":scores,"cold_hold_mean_rgb_delta_255":hold_delta}


def demo(root,family,assets):
    folder=root/"final"/family
    qa=json.loads((folder/"qa.json").read_text())
    assert "verified_motion" in qa
    mapping=root/"maps"/family/"maps.json"
    maps=json.loads(mapping.read_text())
    assert maps["registered_to_blast"]
    dest=root/"final"/"webp"
    dest.mkdir(parents=True,exist_ok=True)
    filename=family+"-shot-explosion-scar.webp"
    path=dest/filename
    receipt=path.with_suffix(".json")
    inputs={k:checksum(v) for k,v in {"scene":Path(__file__),"layers":Path(__file__).with_name("shot_layers.py"),
        "scar qa":folder/"qa.json","registration":mapping,"hit":assets/family/"hit.json",
        "emission":assets/family/"emission.json"}.items()}
    if path.is_file() and receipt.is_file():
        old=json.loads(receipt.read_text())
        if old.get("inputs")==inputs and old["sha256"]==checksum(path):return old
    with tempfile.TemporaryDirectory(prefix=family+"-",dir=dest) as working:
        work=Path(working)
        raw=work/"frames.rgb"
        evidence={}
        with raw.open("wb") as stream:
            for image in action(root,assets,family,qa,maps,evidence):stream.write(image.tobytes())
        assert raw.stat().st_size==WIDTH*HEIGHT*3*TOTAL
        for quality in (86,82,78,74,68,60,50,40):
            pending=work/"shot.webp"
            encode(raw,pending,quality)
            if pending.stat().st_size<LIMIT:break
        else:raise RuntimeError(f"{family} exceeds {LIMIT} bytes")
        verified=verify(pending,evidence)
        result=dict(verified,family=family,title=TITLES[family],impact=IMPACTS[family],file=filename,
                    bytes=pending.stat().st_size,quality=quality,sha256=checksum(pending),inputs=inputs,
                    targets=[t[0] for t in TARGETS],impact_ms=IMPACT*1000//FPS,cold_ms=(IMPACT*1000//FPS)+8000)
        dump(work/"receipt.json",result)
        # Windows carries a private scratch directory's ACL on rename.
        # Create each publishable file in the public gallery before replacing it.
        for source,target in ((pending,path),(work/"receipt.json",receipt)):
            public=dest/(work.name+"-"+target.name+".tmp")
            try:
                shutil.copyfile(source,public)
                if checksum(public)!=checksum(source):
                    raise IOError(f"Incomplete gallery copy: {target}")
                public.replace(target)
            finally:
                public.unlink(missing_ok=True)
    print(family,result["bytes"],"bytes; decoded all eleven checks",flush=True)
    return result


def gallery(root,records):
    dest=root/"final"/"webp"
    cards=[]
    for r in records:
        cards.append(f'<article><h2>{r["title"]}</h2><p>{r["impact"]} · {r["bytes"]/1e6:.2f} MB</p>'
            f'<a href="{r["file"]}"><img src="{r["file"]}" alt="{r["title"]} fired into {r["impact"]}"></a>'
            f'<p><a href="{r["file"]}" download>Download WebP</a></p></article>')
    (dest/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plasma turret shots</title>
<style>body{margin:3vw auto;max-width:1440px;padding:0 3vw;background:#171a1b;color:#f0ede5;font:16px/1.5 "Segoe UI",sans-serif}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(440px,100%),1fr));gap:2em}img{width:100%;height:auto}a{color:#b8dfe8}
h2{margin-bottom:0}article p{margin:3px 0 10px}</style><h1>Plasma turret shots</h1>
<p>Each turret fires into two biters, a tank and a reinforced chest at dusk. The projectile, blast, target hits and cooling glass use their own light maps.
The approach plays at half speed. The blast and eight-second cooldown play at game speed. Each WebP plays once and holds on the settled scar.</p><main>'''+''.join(cards)+'</main></html>',encoding="utf8")
    dump(dest/"index.json",records)


if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("root",type=Path);p.add_argument("--family",action="append",choices=FAMILIES)
    p.add_argument("--assets",type=Path,default=HITS)
    p.add_argument("--jobs",type=int,choices=(1,2,3),default=1)
    p.add_argument("--follow",action="store_true")
    a=p.parse_args();root=a.root.resolve()
    folders=a.family or FAMILIES
    def build(f):
        if a.follow:
            q=root/"final"/f/"qa.json"
            while not q.is_file() or "verified_motion" not in json.loads(q.read_text()):
                time.sleep(10)
        return demo(root,f,a.assets.resolve())
    with ThreadPoolExecutor(a.jobs) as workers:
        records=list(workers.map(build,folders))
    if len(records)==len(FAMILIES):gallery(root,records)
