"""Record and edit daylight impact and ground-particle comparisons."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import html
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
from uuid import uuid4

import numpy as np
from PIL import Image,ImageDraw,ImageFont,_webp

from ground_benchmark import stage
from night_range import HERE, NAME, ROOT
from night_demo_record import GALLERY
from night_demo_webp import add_daylight_link
from spectral_motion import IMPACTS, TITLES

SIZE=(1080,510)
FONT=Path("C:/Windows/Fonts")
HEADING=ImageFont.truetype(str(FONT/"seguisb.ttf"),24)
LABEL=ImageFont.truetype(str(FONT/"segoeui.ttf"),17)
PATTERNS={
    "captive-sun":"Staggered splash crowns",
    "eclipse-engine":"Twin crescent banks",
    "shear-star":"Three clockwise hooks",
    "fractured-helios":"Three forked jets",
    "cobalt-undertow":"Outward lip and inward wash",
    "viridian-thorn":"Five unequal fan pleats",
}


def capture(work):
    work.mkdir(parents=True,exist_ok=False)
    args=stage(work,ROOT/"ground-mods","")
    mod=work/"mods"/(NAME+"_0.1.0")
    shutil.copyfile(HERE/"daylight_capture.lua",mod/"daylight_capture.lua")
    control=mod/"control.lua"
    source=control.read_text("utf8")
    marker="script.on_event(defines.events.on_tick,function(event)"
    end_tick='    if script.test_arg=="range-acceptance" then check_range(tick) end'
    assert source.count(marker)==source.count(end_tick)==1
    control.write_text(source.replace(marker,
        'local film_day=require("daylight_capture")(families,surface,fire_all,origin,samples,restore,ground)\n'+marker
    ).replace(end_tick,"    film_day(tick)\n"+end_tick),encoding="utf8")
    motion=mod/"ground_shockwave.lua"
    source=motion.read_text("utf8")
    marker="            state.births=state.births+1"
    assert source.count(marker)==1
    motion.write_text(source.replace(marker,marker+'\n            table.insert(storage.day_trace[key],'
        '{px,py,name,role,step,game.tick-state.born,stage,vx,vy})'),encoding="utf8")
    launch=args+["--load-scenario",NAME+"/night-range","--window-size","1100x720"]
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=subprocess.SW_HIDE
    receipt=work/"write/script-output/daylight/take.json"
    with (work/"capture.log").open("wb") as log:
        proc=subprocess.Popen(launch,cwd=work,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup,
                              env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        try:
            until=time.monotonic()+600
            while time.monotonic()<until:
                if receipt.exists():
                    record=json.loads(receipt.read_text())
                    assert len(record["families"])==6 and record["darkness"]<.01
                    return
                current=work/"write/factorio-current.log"
                tail=current.read_text(errors="replace")[-3600:] if current.exists() else ""
                if proc.poll() is not None or any(s in tail for s in
                    ("Failed to load mods","non-recoverable error","Failed to load scenario","Error MainLoop.cpp")):
                    raise RuntimeError(tail)
                time.sleep(1)
            raise TimeoutError(receipt)
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=15)


def frame(directory,key,record,t):
    rows=record["families"][key]
    page=Image.new("RGB",SIZE,"#171b1d")
    with Image.open(directory/f"wide-{record['impact']+t}.png") as wide:
        page.paste(wide,(0,80))
    with Image.open(directory/(f"detail-{t}.png" if t>=0 else "clean.png")) as detail:
        page.paste(detail,(432,80))
    d=ImageDraw.Draw(page)
    d.text((10,5),IMPACTS[key],font=HEADING,fill="#f5f0e4")
    d.text((1070,10),f"{rows['material']}    ·    Daylight    ·    ⅓ speed",anchor="ra",font=LABEL,fill="#ddd8c9")
    d.text((10,51),PATTERNS[key],font=LABEL,fill="#e6e3dc")
    d.text((442,51),"Ground particles only    ·    5× detail",font=LABEL,fill="#e6e3dc")
    at,focus=rows["wide_center"],rows["focus"]
    x=212+(focus["x"]-at["x"])*32*.47
    y=292+(focus["y"]-at["y"])*32*.47
    for sx in (-1,1):
        for sy in (-1,1):
            a,b=round(x+sx*64.8),round(y+sy*42.4)
            d.line([(a-7*sx,b),(a,b),(a,b-7*sy)],fill="#e7e1c9",width=1)
    return page


def encode_family(work,key,record):
    directory=work/"write/script-output/daylight"/key
    dest=work/"verified-daylight"
    dest.mkdir(exist_ok=True)
    name=key+"-daylight-ground.webp"
    result=dest/name
    ticks=[n-record["impact"] for n in record["wide_ticks"] if n-record["impact"]>=-12]
    assert 0 in ticks and ticks[-1]==132
    times=[0 if i==0 else 250+(t-ticks[0])*50 for i,t in enumerate(ticks)]
    duration=times[-1]+450
    frames=[frame(directory,key,record,t) for t in ticks]
    for quality in (93,89,85,80,74,66,56):
        writer=_webp.WebPAnimEncoder(SIZE,0xff171b1d,1,False,0,0,False,False)
        for page,ts in zip(frames,times,strict=True):
            writer.add(page.convert("RGBA").getim(),ts,False,quality,100,3)
        writer.add(None,duration,False,quality,100,0)
        result.write_bytes(writer.assemble(b"",b"",b""))
        if result.stat().st_size<10_000_000:break
    else: raise ValueError("Daylight WebP exceeds size limit: "+key)
    base=np.asarray(frames[ticks.index(0)].crop((432,80,1080,504)),dtype=np.int16)
    samples={}
    for t1,t2 in ((4,44),(45,95)):
        best=0
        for idx,t in enumerate(ticks):
            if not t1<=t<=t2:continue
            delta=np.asarray(frames[idx].crop((432,80,1080,504)),dtype=np.int16)-base
            mask=np.abs(delta).max(axis=2)>12
            if mask.sum()>best:
                best=mask.sum()
                sample=(idx,mask,delta[mask].astype(float))
        if best>=30:
            idx,mask,expected=sample
            samples[times[idx]]=(ticks[idx],mask,expected)
    assert samples,key
    with Image.open(result) as film:
        passed=[]
        assert film.size==SIZE and film.info["loop"]==1 and film.n_frames>80
        elapsed=0
        for i in range(film.n_frames):
            film.seek(i)
            film.load()
            end=elapsed+film.info["duration"]
            if elapsed<=times[ticks.index(0)]<end:
                decoded_base=np.asarray(film.crop((432,80,1080,504)).convert("RGB"),dtype=np.int16)
            for ts,(age,mask,expected) in samples.items():
                if elapsed<=ts<end:
                    decoded=np.asarray(film.crop((432,80,1080,504)).convert("RGB"),dtype=np.int16)
                    change=(decoded-decoded_base)[mask]
                    ratio=float((change*expected).sum()/(expected**2).sum())
                    assert ratio>.60,(key,age,ratio)
                    passed.append(dict(tick=age,changed_pixels=int(mask.sum()),retained_contrast=round(ratio,3)))
            elapsed=end
        assert elapsed==duration and len(passed)==len(samples)
        count=film.n_frames
    row=dict(family=key,title=TITLES[key],impact=IMPACTS[key],pattern=PATTERNS[key],file=name,bytes=result.stat().st_size,
             quality=quality,duration_ms=duration,decoded_frames=count,detail_checks=passed,
             sha256=hashlib.sha256(result.read_bytes()).hexdigest(),**record["families"][key])
    print(key,row["bytes"],passed,flush=True)
    return row


def encode_soil_grid(work,record):
    source=work/"write/script-output/daylight"
    dest=work/"verified-daylight"/"six-soil-shockwaves.webp"
    size=(1152,784)
    ticks=record["soil_ticks"]
    assert ticks==list(range(0,155,2))
    duration=320+ticks[-1]*50+500
    for lossless,quality in ((True,75),(False,94),(False,88),(False,80)):
        writer=_webp.WebPAnimEncoder(size,0xff171b1d,1,False,0,0,False,False)
        for t in ticks:
            page=Image.new("RGBA",size,"#171b1d")
            pen=ImageDraw.Draw(page)
            for i,key in enumerate(TITLES):
                x,y=i%3*384,i//3*392
                pen.text((x+9,y+6),IMPACTS[key],font=HEADING,fill="#f5f0e4")
                with Image.open(source/key/f"soil-{t}.png") as shot:
                    page.paste(shot,(x,y+40))
            writer.add(page.getim(),320+t*50 if t else 0,lossless,quality,100,3)
        writer.add(None,duration,lossless,quality,100,0)
        dest.write_bytes(writer.assemble(b"",b"",b""))
        if dest.stat().st_size<10_000_000:break
    else:raise ValueError("Soil comparison exceeds 10 MB")
    with Image.open(dest) as film:
        assert film.size==size and film.n_frames>45 and film.info["loop"]==1
        elapsed=0
        checked={}
        for i in range(film.n_frames):
            film.seek(i)
            film.load()
            if i==0:base=np.asarray(film.convert("RGB"),dtype=np.int16)
            if elapsed<=320+32*50<elapsed+film.info["duration"]:
                for j,key in enumerate(TITLES):
                    x,y=j%3*384,j//3*392+40
                    with Image.open(source/key/"soil-32.png") as shot, Image.open(source/key/"soil-0.png") as soil:
                        expected=np.asarray(shot.convert("RGB"),dtype=np.int16)
                        decoded=np.asarray(film.crop((x,y,x+384,y+352)).convert("RGB"),dtype=np.int16)
                        if lossless:assert np.array_equal(expected,decoded)
                        delta=expected-np.asarray(soil.convert("RGB"),dtype=np.int16)
                        mask=np.abs(delta).max(axis=2)>12
                        signal=delta[mask].astype(float)
                        changed=(decoded-base[y:y+352,x:x+384])[mask]
                        ratio=float((signal*changed).sum()/(signal**2).sum())
                        assert mask.sum()>30 and ratio>.60,(key,ratio)
                        checked[key]=round(ratio,3)
            elapsed+=film.info["duration"]
        assert elapsed==duration and len(checked)==6
    return dict(file=dest.name,bytes=dest.stat().st_size,lossless=lossless,quality=quality,
                duration_ms=duration,retained_contrast=checked,sha256=hashlib.sha256(dest.read_bytes()).hexdigest())


def export(work):
    record=json.loads((work/"write/script-output/daylight/take.json").read_text())
    assert record["darkness"]==record["daytime"]==0
    with ThreadPoolExecutor(2) as pool:
        rows=list(pool.map(lambda key:encode_family(work,key,record),TITLES))
    out=work/"verified-daylight"
    grid=encode_soil_grid(work,record)
    (out/"index.json").write_text(json.dumps(dict(engine=record["engine"],pack=record["pack"],shockwave="B",
                                                  soil_comparison=grid,films=rows),indent=2))
    options="".join(f'<option value="{r["file"]}">{html.escape(r["impact"])} · {r["material"]}</option>' for r in rows)
    first=rows[0]["file"]
    page=f'''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Daylight plasma impacts</title>
<style>body{{max-width:1080px;margin:4vh auto;padding:0 3vw;background:#171b1d;color:#edece4;font:16px/1.5 system-ui}}h1{{margin:.5em 0 .15em}}p{{margin:0 0 1.2em}}a{{color:#e4d9b6}}label,select,button{{font:inherit}}select,button{{padding:.35em .5em;background:#252c2f;color:#f2eee4;border:1px solid #879091;border-radius:4px}}img{{display:block;width:100%;margin:1em 0}}nav{{display:flex;gap:.75em;align-items:center;flex-wrap:wrap}}</style>
<a href="../index.html">Midnight firing demos</a><h1>Daylight shockwaves · Option B</h1>
<p><a href="{grid['file']}">Compare all six on soil</a> at the same scale and one-third speed.</p>
<p>In each film, the corner marks locate the 5× close-up. It replays the same dust and debris with the blast hidden.</p>
<nav><label for="choice">Impact</label><select id="choice">{options}</select><button id="replay" type="button">Replay</button>
<a id="file" href="{first}" download>Download WebP</a></nav>
<img id="film" src="{first}" width="1080" height="510" style="height:auto" alt="Daylight impact and ground-particle detail">
<script>const choice=document.querySelector('#choice'),film=document.querySelector('#film'),file=document.querySelector('#file');
function play(){{file.href=choice.value;film.src=choice.value+'?play='+Date.now();film.alt=choice.selectedOptions[0].textContent+' in daylight with particle detail';}}
choice.onchange=play;document.querySelector('#replay').onclick=play;</script></html>'''
    (out/"index.html").write_text(page,encoding="utf8")
    gallery=GALLERY/"daylight"
    gallery.mkdir(exist_ok=True)
    for f in sorted(out.iterdir(),key=lambda p:p.suffix!=".webp"):
        tmp=gallery/(f.name+"."+uuid4().hex+".pending")
        try:
            shutil.copyfile(f,tmp)
            assert hashlib.sha256(tmp.read_bytes()).digest()==hashlib.sha256(f.read_bytes()).digest()
            tmp.replace(gallery/f.name)
        finally:tmp.unlink(missing_ok=True)
    home=GALLERY/"index.html"
    prior=home.read_text("utf8")
    linked=add_daylight_link(prior)
    if prior!=linked:
        tmp=home.with_name("index-"+uuid4().hex+".pending")
        tmp.write_text(linked,encoding="utf8")
        tmp.replace(home)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    parser.add_argument("--export",action="store_true",help="Encode, verify and publish the existing native take.")
    args=parser.parse_args()
    if args.export:export(args.work.resolve())
    else:capture(args.work.resolve())
