"""Actual-size three-style playback on moving vanilla biter sprites (offline composite)."""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import re

from PIL import Image, ImageDraw, ImageFont
import numpy as np
from forms import DURATIONS, PALETTES, RELEASES

REPO=Path(__file__).resolve().parents[3]
GRAPHICS=REPO/"../salvo-projectile-effects/salvo-projectile-effects/graphics"
BASE=(REPO/json.loads((REPO/".codex/esir/factorio-development.json").read_text())["engine_path"]).parents[2]/"data/base"
L=Image.Resampling.LANCZOS

@lru_cache(maxsize=180)
def load(path): return Image.open(path).convert("RGBA")

def cell(path,w,h,cols,i):
    x,y=i%cols*w,i//cols*h
    return load(path).crop((x,y,x+w,y+h))

def scale(im,s): return im.resize((max(1,round(im.width*s)),max(1,round(im.height*s))),L)

def paint(dest,im,x,y): dest.alpha_composite(im,(round(x-im.width/2),round(y-im.height/2)))

@lru_cache(maxsize=16)
def biter(t):
    im=Image.new("RGBA",(116,94))
    for name,color in (("run",(1,1,1,1)),("run-mask1",(.60,.58,.51,1)),("run-mask2",(.62,.55,.20,.70))):
        p=BASE/"graphics/entity/biter"/("biter-"+name)
        meta=p.with_suffix(".lua").read_text()
        w,h=[int(re.search(k+r"\s*=\s*(\d+)",meta)[1]) for k in ("width","height")]
        dx,dy=map(float,re.search(r"by_pixel\(\s*([-.\d]+),\s*([-.\d]+)",meta).groups())
        tile=cell(str(p)+"-1.png",w,h,8,t)
        tile=Image.fromarray((np.asarray(tile)*color).astype("uint8"))
        paint(im,scale(tile,.25),58+dx*.5,47+dy*.5)
    return im

def original_rows():
    p=subprocess.run([str(REPO/".tools/lua-5.4.8/lua54.exe"),"scripts/art/bullet-lingering/check.lua",
                      "--original"],cwd=REPO,capture_output=True,text=True,check=True)
    result={}
    for line in p.stdout.splitlines():
        name,d,path,w,h,cols,count,s,dx,dy,speed,*tail=line.split("\t")
        path=path.replace("__base__",str(BASE)).replace("__exotic-space-industries-remembrance-graphics-3__",
            str(REPO/"exotic-space-industries-remembrance-graphics-3"))
        result[name]=(int(d),path,int(w),int(h),int(cols),int(count),float(s),float(dx),float(dy),float(speed),
                      tuple(map(float,tail[:4])),tail[4])
    return result

def font(size,bold=False):
    return ImageFont.truetype("C:/Windows/Fonts/"+("bahnschrift.ttf" if bold else "segoeui.ttf"),size)

def main(root):
    packed=root/"packed"
    periods={k:json.loads((packed/f"{k}-primary.json").read_text())["frames"] for k in DURATIONS}
    originals=original_rows(); preview=root/"review"; preview.mkdir(exist_ok=True)
    keys=list(DURATIONS); modes=["Original","Custom Lean","Custom Standard"]
    texture={}
    for key,path in (("dark","grass-1.png"),("light","sand-1.png")):
        src=load(BASE/"graphics/terrain"/path).crop((0,320,384,576)).resize((192,128),L)
        texture[key]=Image.blend(src,Image.new("RGBA",src.size,(10,16,20)),.53 if key=="dark" else .07)
    flight=json.loads((REPO/"output/bullet-visuals/nexus-vivid-r1/flight/packed/manifest.json").read_text())
    impact=json.loads((REPO/"output/bullet-impacts/coherence-r1/impact/packed/manifest.json").read_text())
    def sheets(manifest,key): return next(f for f in manifest["families"] if f["key"]==key)["sheets"]
    @lru_cache(maxsize=512)
    def contact(key,t,kind):
        im=Image.new("RGBA",(144,144))
        records=sheets(flight if kind=="flight" else impact,key)
        if kind=="flight":
            records=[s for role in ("flight","body") for s in records if s["kind"]==role]
        else: records=[s for s in records if s["tier"]=="standard" and s["variant"]=="a"]
        for s in records:
            path=GRAPHICS/("bullet-visuals" if kind=="flight" else "bullet-impacts")/s["filename"]
            if kind!="flight" and t>=s["frames"]: continue
            cols=s.get("line_length") or load(path).width//s["width"]
            tile=cell(path,s["width"],s["height"],cols,t%s["frames"])
            paint(im,scale(tile,.375 if s.get("kind")=="body" else .5),72,72)
        return im.rotate(-90) if kind=="flight" else im
    @lru_cache(maxsize=1000)
    def effect(key,mode,role,t):
        name="ei-"+key+"-ammo-"+("accent-" if role=="accent" else "")+"sticker"
        duration,path,w,h,cols,count,s,dx,dy,speed,tint,blend=originals[name]
        if t>=duration or (mode==1 and role=="accent"): return None
        if mode==0:
            frame=cell(path,w,h,cols,int(t*speed)%count)
            frame=Image.fromarray(np.clip(np.asarray(frame)*tint,0,255).astype("uint8"))
            return scale(frame,s),32*dx,32*dy,blend
        count=periods[key] if role=="primary" else DURATIONS[key]
        return scale(cell(packed/f"{key}-{role}.png",128,128,12,t%count),.625),0,-5.76,"normal"
    W,H=956,630; bg=Image.new("RGBA",(W,H),"#10191e")
    draw=ImageDraw.Draw(bg)
    draw.text((22,11),"EXOTIC AMMUNITION",font=font(26,True),fill="#eff5f2")
    draw.text((24,44),"Attached reactions   /   Original · Lean · Standard",font=font(15),fill="#a5b7b7")
    slots=[]; cw,ch=452,131
    for n,key in enumerate(keys):
        left=20+(n%2)*468; top=78+(n//2)*137
        draw.rounded_rectangle((left,top,left+cw,top+ch),5,fill="#223138")
        draw.text((left+10,top+3),key.upper(),font=font(16,True),fill="#"+PALETTES[key][2])
        draw.text((left+cw-58,top+6),f"{originals['ei-'+key+'-ammo-sticker'][0]/60:g} sec",
                  font=font(12),fill="#c7d7ce")
        for mode,label in enumerate(modes):
            x,y=left+5+mode*148,top+24
            terrain=texture["light" if n%4 in (1,2) else "dark"]
            bg.alpha_composite(terrain.crop((0,0,146,84)),(x,y))
            draw.text((x+5,y+86),label,font=font(12),fill="#deebe8")
            slots.append((key,mode,x,y))
    frames=[]
    def position(t,idx):
        return 75+13*math.sin(t/35+idx//3),57+2*math.cos(t/12)
    for tick in range(-12,438,3):
        img=bg.copy()
        for n,(key,mode,x,y) in enumerate(slots):
            window=img.crop((x,y,x+146,y+84))
            bx,by=position(tick,n)
            paint(window,biter((tick//3)%16),bx,by)
            if tick<0:paint(window,contact(key,tick+12,"flight"),bx+tick*5,by-5)
            else:
                if tick<48:paint(window,contact(key,tick,"impact"),bx,by-5)
                for role in ("primary","accent"):
                    e=effect(key,mode,role,tick)
                    if not e: continue
                    tile,dx,dy,blend=e
                    if blend=="additive":
                        layer=Image.new("RGBA",window.size);paint(layer,tile,bx+dx,by+dy)
                        a=np.asarray(layer,dtype=np.float32); b=np.array(window)
                        b[:,:,:3]=np.minimum(255,b[:,:,:3]+a[:,:,:3]*a[:,:,3:]/255)
                        window=Image.fromarray(b)
                    else:paint(window,tile,bx+dx,by+dy)
                if mode:
                    for slot,(first,period,lifetime) in enumerate(RELEASES.get(key,()),start=1):
                        birth=tick-(tick-first)%period
                        age=tick-birth
                        if 0<=birth<originals["ei-"+key+"-ammo-sticker"][0] and age<lifetime:
                            tile=cell(packed/f"{key}-release-{slot}.png",128,128,12,age)
                            sx,sy=position(birth,n)
                            paint(window,scale(tile,.625),sx,sy-5.76)
            img.paste(window,(x,y))
        frames.append(img.convert("RGB"))
    webp=preview/"Lingering-reactions.webp"
    frames[0].save(webp,save_all=True,append_images=frames[1:],duration=50,loop=0,quality=80,method=4)
    frames[12].save(preview/"lingering-reactions.png")
    with Image.open(webp) as verify: assert verify.n_frames>140 and verify.size==(W,H)
    print(webp,webp.stat().st_size)

def native_release_reel(root, source):
    track=np.loadtxt(source/"positions.csv",delimiter=",")
    ticks=list(range(0,364,3))
    assert track.shape==(len(ticks),5) and np.array_equal(track[:,0],ticks)
    base=Image.new("RGB",(704,466),"#141c21")
    d=ImageDraw.Draw(base)
    d.text((14,6),"CRYO",font=font(22,True),fill="#d1effa")
    d.text((112,11),"Released snowflakes",font=font(15),fill="#aec2cc")
    d.text((14,226),"CORROSIVE",font=font(22,True),fill="#d1e7a0")
    d.text((163,231),"Released vapor",font=font(15),fill="#bfc8a9")
    d.text((14,442),"Factorio   /   Native capture",font=font(14),fill="#a8b6b7")
    frames=[]
    for t in ticks:
        frame=base.copy()
        for family,top in (("cryo",34),("corrosive",253)):
            with Image.open(source/family/f"{t:03d}.png") as shot:
                assert shot.size==(704,192)
                frame.paste(shot,(0,top))
        frames.append(frame)
    dest=root/"review/Cryo-and-corrosive-release.webp"
    for quality in (88,76,64):
        frames[0].save(dest,save_all=True,append_images=frames[1:],loop=0,
                       duration=50,method=4,quality=quality)
        if dest.stat().st_size<=10_000_000: break
    with Image.open(dest) as animated:
        assert animated.n_frames>=100 and dest.stat().st_size<=10_000_000
        for i in range(animated.n_frames):
            animated.seek(i)
            animated.load()
    print(dest,dest.stat().st_size)

if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("root",type=Path)
    cli.add_argument("--native-frames",type=Path)
    args=cli.parse_args()
    if args.native_frames: native_release_reel(args.root,args.native_frames)
    else: main(args.root)
