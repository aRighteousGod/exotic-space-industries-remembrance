"""Encode and verify the six native midnight films before updating their gallery."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
from pathlib import Path
import shutil
import uuid

import numpy as np
from PIL import Image,ImageDraw,ImageFont,_webp

from night_demo_record import GALLERY
from spectral_motion import IMPACTS,TITLES

SIZE=(966,604)
LIMIT=10_000_000
FILM="{}-shot-explosion-scar.webp"
FONTS=Path("C:/Windows/Fonts")
TITLE=ImageFont.truetype(str(FONTS/"seguisb.ttf"),21)
SMALL=ImageFont.truetype(str(FONTS/"segoeui.ttf"),15)
# Slightly lift low mids across both views. True black and maximum emission stay fixed.
LUT=[round(255*(n/255)**.88) for n in range(256)]*3


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def draw_frame(captures,key,row):
    im=Image.new("RGB",SIZE,(18,19,23))
    index=row["i"]
    for suffix,x in (("wide",0),("detail",310)):
        with Image.open(captures/key/f"{index:03}-{suffix}.png") as pane:
            im.paste(pane.convert("RGB").point(LUT),(x,60))
    phase=row["phase"]
    left="Firing lane"
    if row["elapsed"]>=0:
        left="Target hit" if row["elapsed"]<100 else "Scar detail"
    right={"turret":"Turret","flight":"Tracked projectile","impact":IMPACTS[key],"cooling":"Cooling scar","settled":"Settled scar"}[phase]
    d=ImageDraw.Draw(im)
    d.text((13,14),TITLES[key],font=TITLE,fill="#f1eef3")
    d.text((323,5),right,font=TITLE,fill="#f1eef3")
    d.text((324,34),"Filament and shed particles" if phase=="flight" else
           ("Target group" if phase=="impact" else "Midnight range"),font=SMALL,fill="#b4b1c0")
    d.text((290,40),left,font=SMALL,anchor="rm",fill="#b7b5c1")
    d.text((SIZE[0]-14,29),"⅕ speed" if phase=="flight" else "Real time",font=SMALL,anchor="rm",fill="#dbbfdc")
    return im


def timeline(rows,impact):
    ts=0.
    times=[]
    for i,r in enumerate(rows):
        times.append(round(ts))
        step=rows[i+1]["tick"]-r["tick"] if i+1<len(rows) else 0
        slow_ticks=min(step,max(0,impact-r["tick"])) if r["phase"]=="flight" else 0
        ts+=(step+4*slow_ticks)*1000/60
        if i==0:ts+=420
        if i+1==len(rows):ts+=950
    return times,round(ts)


def encode(captures,key,rows,times,total,path,quality):
    enc=_webp.WebPAnimEncoder(SIZE,0xff121317,1,False,0,0,False,False)
    for row,ts in zip(rows,times,strict=True):
        im=draw_frame(captures,key,row).convert("RGBA")
        enc.add(im.getim(),ts,False,quality,100,3)
    enc.add(None,total,False,quality,100,0)
    path.write_bytes(enc.assemble(b"",b"",b""))


def verify(path,captures,key,rows,times,total):
    best={}
    def chroma(a):
        return a.max(axis=2)-a.min(axis=2)
    # Locate native colored pixels in three disjoint portions of a shot that
    # has cleared the muzzle. Compare their chroma after WebP decoding.
    flight=[i for i,r in enumerate(rows) if r["phase"]=="flight"]
    for i in flight[9:-2]:
        ref=np.asarray(draw_frame(captures,key,rows[i]),dtype=np.int16)
        for role,(x0,y0,x1,y1) in {
                "orb":(272,65,385,174),"filament":(314,184,344,319),"detached":(270,370,392,527)}.items():
            box=(310+x0,60+y0,310+x1,60+y1)
            a=ref[box[1]:box[3],box[0]:box[2]]
            ch=chroma(a)
            mask=(ch>40)&(a.max(axis=2)>64)
            count=int(mask.sum())
            if role not in best or best[role][0]<count:
                best[role]=(count,i,box,mask,ch[mask].mean() if count else 0)
    assert min(v[0] for v in best.values())>15,(key,[(k,v[0]) for k,v in best.items()])
    phase_names={r["phase"] for r in rows}
    assert phase_names=={"flight","turret","cooling","settled","impact"}
    samples={role:(times[i],count,box,mask,native) for role,(count,i,box,mask,native) in best.items()}
    extra=[("muzzle",flight[0]-1),("blast",next(i for i,r in enumerate(rows) if r["elapsed"]==40)),
           ("cool",next(i for i,r in enumerate(rows) if r["elapsed"]==320)),("cold",len(rows)-1)]
    verify_other={name:(times[i],np.asarray(draw_frame(captures,key,rows[i]),dtype=np.int16)) for name,i in extra}
    checked={}
    visual_errors={}
    elapsed=0
    with Image.open(path) as film:
        assert film.is_animated and film.size==SIZE and film.info["loop"]==1
        for n in range(film.n_frames):
            film.seek(n)
            film.load()
            stop=elapsed+film.info["duration"]
            for name,(at,count,box,mask,native) in samples.items():
                if elapsed<=at<stop:
                    a=np.asarray(film.crop(box).convert("RGB"),dtype=np.int16)
                    retained=chroma(a)[mask].mean()/native
                    assert retained>.58,(key,name,retained)
                    checked[name]={"native_colored_pixels":count,"decoded_chroma_fraction":round(float(retained),3)}
            for name,(at,ref) in verify_other.items():
                if elapsed<=at<stop:
                    err=float(np.abs(np.asarray(film.convert("RGB"),dtype=np.int16)-ref).mean())
                    assert err<7.0,(key,name,err)
                    visual_errors[name]=round(err,2)
            elapsed=stop
        frames=film.n_frames
    assert elapsed==total and len(checked)==3 and len(visual_errors)==4
    return frames,checked,visual_errors


def family(work,key,record):
    captures=work/"write/script-output/demos"
    stage=work/"verified-gallery"
    stage.mkdir(exist_ok=True)
    target=stage/FILM.format(key)
    receipt=target.with_suffix(".json")
    inputs=json.loads((work/"inputs.json").read_text())
    inputs["edit"]=sha(Path(__file__))
    if record["pack"] in ("0.1.2","0.2.0","0.2.1","0.2.2","1.0.0"):
        controller=work/"mods/esir-plasma-range_0.1.0"
        inputs["ground_runtime"]=sha(controller/"ground_motion.lua")
        if (controller/"ground_shockwave.lua").exists():
            inputs["ground_shockwave"]=sha(controller/"ground_shockwave.lua")
        inputs["ground_prototypes"]=sha(controller/"ground_data.lua")
    if receipt.exists() and target.exists():
        old=json.loads(receipt.read_text())
        if old.get("inputs")==inputs and old["sha256"]==sha(target):return old
    rows=record["rows"]
    times,total=timeline(rows,record["impact"])
    assert record["hits"][key]==[1]*4 and record["pack"] in ("0.1.1","0.1.2","0.2.0","0.2.1","0.2.2","1.0.0") and record["daytime"]==.5
    for quality in (93,90,86,82,75,64,52,42):
        encode(captures,key,rows,times,total,target,quality)
        size=target.stat().st_size
        print(f"{key} Q{quality}: {size:,} bytes",flush=True)
        if size<LIMIT:break
    else:raise ValueError(f"{key} exceeds the WebP budget")
    frames,checks,errors=verify(target,captures,key,rows,times,total)
    flight=[i for i,r in enumerate(rows) if r["phase"]=="flight"]
    result={"family":key,"title":TITLES[key],"impact":IMPACTS[key],"file":target.name,"bytes":size,
            "quality":quality,"sha256":sha(target),"pack":record["pack"],"size":SIZE,"duration_ms":total,"play_count":1,
            "decoded_frames":frames,"native_flight_ticks":len(flight),"flight_start_ms":times[flight[0]],
            "impact_ms":times[next(i for i,r in enumerate(rows) if r["tick"]>=record["impact"])],
            "cold_ms":times[next(i for i,r in enumerate(rows) if r["elapsed"]==480)],
            "flight_speed":.2,"night":record["daytime"],"engine":record["base"],
            "targets":["biter","biter","tank","reinforced chest"],"target_hits":record["hits"][key],
            "native_tracking_checks":checks,"decoded_mean_rgb_error":errors,"inputs":inputs}
    receipt.write_text(json.dumps(result,indent=2),encoding="utf8")
    return result


def add_daylight_link(page):
    link='<p><a href="daylight/index.html">Daylight impact and dust close-ups</a></p>'
    if (GALLERY/"daylight/index.html").exists() and link not in page:
        return page.replace("<main>",link+"<main>",1)
    return page


def publish(work,records):
    stage=work/"verified-gallery"
    cards=[]
    for r in records:
        title=html.escape(r["title"])
        cards.append(f'<article><h2>{title}</h2><p>{r["impact"]} · {r["bytes"]/1e6:.2f} MB</p>'
            f'<a href="{r["file"]}"><img src="{r["file"]}" alt="{title} in flight at night"></a>'
            f'<a href="{r["file"]}" download>Download WebP</a></article>')
    has_ground=all(r.get("pack") in ("0.1.2","0.2.0","0.2.1","0.2.2","1.0.0") for r in records)
    impact_caption="The terrain light, ground kickup and eight-second scar cooldown" if has_ground else "Impact and the eight-second scar cooldown"
    (stage/"index.html").write_text(add_daylight_link('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plasma turret shots at midnight</title>
<style>body{margin:3vw auto;max-width:1440px;padding:0 3vw;background:#16181c;color:#efedf1;font:16px/1.5 "Segoe UI",sans-serif}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(440px,100%),1fr));gap:2em}img{width:100%;height:auto}a{color:#d5bfd9}h2,p{margin:.35em 0}</style>
<h1>Plasma turret shots at midnight</h1><p>The camera follows each orb at one-fifth speed. '''+impact_caption+''' play at game speed. Each film plays once and holds on the settled glass.</p><main>'''+''.join(cards)+'</main></html>'),encoding="utf8")
    (stage/"index.json").write_text(json.dumps(records,indent=2),encoding="utf8")
    # Verify all six local replacements before touching any current gallery file.
    for r in records:
        file=stage/r["file"]
        assert sha(file)==r["sha256"] and file.stat().st_size==r["bytes"]<LIMIT
    token=uuid.uuid4().hex[:12]
    staged=[]
    try:
        for file in sorted(stage.iterdir(),key=lambda p:p.name.startswith("index")):
            if file.suffix not in {".json",".webp",".html"}:continue
            pending=GALLERY/(token+"-"+file.name+".pending")
            shutil.copyfile(file,pending)
            staged.append((pending,GALLERY/file.name))
            assert sha(pending)==sha(file)
        for pending,final in staged:pending.replace(final)
    finally:
        for pending,_ in staged:pending.unlink(missing_ok=True)
    for r in records: assert sha(GALLERY/r["file"])==r["sha256"]


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--jobs",type=int,choices=(1,2,3),default=3)
    parser.add_argument("--publish",action="store_true")
    args=parser.parse_args()
    root=args.work.resolve()
    record=json.loads((root/"write/script-output/demos/frames.json").read_text())
    with ThreadPoolExecutor(args.jobs) as pool:records=list(pool.map(lambda k:family(root,k,record),TITLES))
    if args.publish:publish(root,records)
    print([(r["family"],r["bytes"],r["duration_ms"]) for r in records],flush=True)
