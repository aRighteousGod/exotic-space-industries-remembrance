"""Finish the 27-tile NeXus impacts as full-resolution sheets and one-shot films."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import math
import os
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

from batch import HERE, REPO, blender_job
from spectral_motion import IMPACTS, PERIOD, TITLES
from stage import font, png_frames, write_video

PPT, SIZE, COLS, ROWS = 64, 1760, 4, 2
SLOTS = COLS*ROWS
Y, X = np.mgrid[1:SIZE:3,1:SIZE:3]
R = np.hypot(X+.5-SIZE/2, Y+.5-SIZE/2)/PPT
ANGLE = ((np.arctan2(Y+.5-SIZE/2,X+.5-SIZE/2)+math.pi)*16/(2*math.pi)).astype(int)%16


def dump(path, data):
    path.write_text(json.dumps(data,indent=2),encoding="utf-8")


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def optics(root, blender):
    out=root/"optics"
    out.mkdir(exist_ok=True)
    if not (out/"cycles.json").is_file():
        blender_job([str(blender),"--background","--factory-startup","--disable-autoexec",
            str(REPO/"factorioRenderingPreset_v4.blend"),"--threads","8","--python-exit-code","1",
            "--python",str(HERE/"blast_optics.py"),"--","--out",str(out),"--quality","final"],
            out/"cycles.log",dict(os.environ,OPTIX_CACHE_PATH=str(out/"optix-cache")))
    receipt=json.loads((out/"cycles.json").read_text())
    assert receipt["quality"]["profile"]=="final" and receipt["resource"]["cycles_device"]["scene_device"]=="GPU"
    raw,depth,_=png_frames.read_frame(out/"grain.png")
    assert depth==16
    image=raw.copy().view(">u2").reshape(256,256,4).astype(np.float32)/65535
    c=image[:,:,0]
    linear=np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)*image[:,:,3]
    y,x=np.indices(c.shape)
    distance=((x-127.5)**2+(y-127.5)**2)/receipt["radius_px"]**2
    keep=distance<=1
    bins=(distance[keep]*1023).astype(int)
    count=np.bincount(bins,minlength=1024)
    values=np.bincount(bins,weights=linear[keep],minlength=1024)
    used=np.flatnonzero(count)
    radial=np.interp(np.arange(1024),used,values[used]/count[used])
    assert radial[0]>.85 and radial[900]<.55 and radial[300]>.65,(radial[0],radial[300],radial[900])
    (radial/radial.max()).astype("<f4").tofile(out/"grain.f32")


def measure(pixel):
    alpha=pixel[:,:,3]
    yr=np.flatnonzero(np.any(alpha>131,axis=1))
    xr=np.flatnonzero(np.any(alpha>131,axis=0))
    if not len(xr):
        return {"box":None,"reach":[0.]*16,"area":0.}
    mask=(alpha[1::3,1::3]>3277)&(R>10)
    reach=np.zeros(16)
    np.maximum.at(reach,ANGLE[mask],R[mask])
    return {"box":[int(xr[0]),int(yr[0]),int(xr[-1]),int(yr[-1])],
            "reach":np.round(reach,3).tolist(),
            "area":round(float(np.sum(alpha,dtype=np.float64))/(65535*PPT**2),4)}


def page_sheet(root, family, page, target):
    target.mkdir(parents=True,exist_ok=True)
    asset=family+"-impact"
    first=page*SLOTS
    name=f"{family}-impact-{page+1:02d}.png"
    path=target/name
    receipts=root/"work"/family
    receipts.mkdir(parents=True,exist_ok=True)
    receipt=receipts/f"page-{page+1:02d}.json"
    if receipt.exists():
        existing=json.loads(receipt.read_text())
        if path.exists() and digest(path)==existing["sha256"]:
            return existing
    args=["dotnet",str(root/"tools/GrainRender.dll"),str(root/"native"/asset),str(receipts),
          str(first),str(first+SLOTS),str(root/"optics/grain.f32")]
    subprocess.run(args,check=True)
    sheet=np.empty((SIZE*ROWS,SIZE*COLS,8),dtype=np.uint8)
    poses=[]
    for slot in range(SLOTS):
        raw=receipts/f"{first+slot:03d}.rgba"
        pixels=np.fromfile(raw,dtype="<u2").reshape(SIZE,SIZE,4)
        qa=measure(pixels)
        qa["rgba8"]=hashlib.sha256((pixels>>8).astype(np.uint8).tobytes()).hexdigest()
        poses.append(qa)
        row,col=divmod(slot,COLS)
        sheet[row*SIZE:(row+1)*SIZE,col*SIZE:(col+1)*SIZE]=pixels.astype(">u2").view(np.uint8).reshape(SIZE,SIZE,8)
        raw.unlink()
    temp=path.with_suffix(".writing.png")
    png_frames.write_frame(temp,sheet,16,[(b"sRGB",b"\x00")])
    del sheet
    with Image.open(temp) as im:
        assert im.size==(SIZE*COLS,SIZE*ROWS)
        im.verify()
    temp.replace(path)
    data={"filename":name,"first":first,"length":SLOTS,"sha256":digest(path),"poses":poses}
    dump(receipt,data)
    print(f"{family}: {page+1:02d}/{PERIOD//SLOTS} sheets",flush=True)
    return data


def terrain():
    profile=json.loads((REPO/".codex/esir/factorio-development.json").read_text())
    base=(REPO/profile["engine_path"]).resolve().parents[2]/"data/base/graphics/terrain"
    board=Image.new("RGBA",(960,960))
    rng=np.random.default_rng(135)
    # Vanilla's 4-tile dirt variants begin at y=320. Refined concrete uses
    # eight 512 px material patches. Both textures have scale 0.5.
    for side,(file,y0,size,count,brightness) in enumerate((
            ("dirt-7.png",320,256,16,.82),("concrete/refined-concrete.png",0,512,8,1.07))):
        half=Image.new("RGBA",(480,960))
        with Image.open(base/file) as atlas:
            patches=[ImageEnhance.Brightness(atlas.crop((i*size,y0,(i+1)*size,y0+size)).convert("RGB"))
                     .enhance(brightness).resize((size//2,size//2),Image.Resampling.LANCZOS).convert("RGBA")
                     for i in range(count)]
        for y in range(0,960,size//2):
            for x in range(0,480,size//2):
                half.alpha_composite(patches[rng.integers(count)],(x,y))
        board.alpha_composite(half,(side*480,0))
    return board


def footprint_frame(poses):
    reach = [min(pose["reach"]) for pose in poses]
    return next((t for t,r in enumerate(reach) if r >= 13.22), int(np.argmax(reach)))


def preview(root, family, target, pages):
    bg=terrain()
    path=target/(family+"-impact-27t.mp4")
    tmp=path.with_suffix(".writing.mp4")
    peak=max(range(PERIOD),key=lambda t:pages[t//SLOTS]["poses"][t%SLOTS]["area"])
    poster_tick=min(peak,115)
    footprint_tick=footprint_frame(q for page in pages for q in page["poses"])
    def pictures():
        for page in pages:
            with Image.open(target/page["filename"]) as atlas:
                assert atlas.mode=="RGBA"
                for slot,pose in enumerate(page["poses"]):
                    row,col=divmod(slot,COLS)
                    effect=atlas.crop((col*SIZE,row*SIZE,(col+1)*SIZE,(row+1)*SIZE))
                    assert hashlib.sha256(effect.tobytes()).hexdigest()==pose["rgba8"]
                    frame=bg.copy()
                    frame.alpha_composite(effect.resize((SIZE//2,SIZE//2),Image.Resampling.LANCZOS),(40,40))
                    if page["first"]+slot==poster_tick:
                        frame.convert("RGB").save(target/"poster.jpg",quality=94)
                    if page["first"]+slot==footprint_tick:
                        overlay=Image.new("RGBA",frame.size)
                        draw=ImageDraw.Draw(overlay)
                        for angle in range(0,360,8):
                            draw.arc((48,48,912,912),angle,angle+4,fill=(250,250,240,180),width=2)
                        draw.rectangle((17,916,365,954),fill=(14,18,22,217))
                        draw.text((26,920),f"13.5-tile splash radius   ·   frame {footprint_tick+1}",
                                  font=font(19),fill="white")
                        Image.alpha_composite(frame,overlay).convert("RGB").save(target/"footprint.jpg",quality=94)
                    yield frame
        for _ in range(48):
            yield bg
    write_video(tmp,pictures())
    # Average 8x8 pixels to suppress H.264 block noise on the stationary dirt.
    # Compare against both clear endpoints and check the whole hold separately.
    decoded=imageio_ffmpeg.read_frames(str(tmp),pix_fmt="rgb24",output_params=["-vf","scale=120:120:flags=area"])
    meta=next(decoded)
    assert meta["fps"]==60 and meta["source_size"]==(960,960)
    small=np.stack([np.frombuffer(buf,np.uint8).reshape(120,120,3) for buf in decoded]).astype(np.int16)
    assert len(small)==PERIOD+48
    from_start=np.abs(small-small[0]).mean(axis=(1,2,3))
    from_end=np.abs(small-small[-1]).mean(axis=(1,2,3))
    hold_delta=float(from_end[PERIOD:].max())
    assert from_start[-1]<.65 and hold_delta<.12,(family,from_start[-1],hold_delta)
    intensities=np.minimum(from_start,from_end)
    peak=intensities.max()
    visible=np.flatnonzero(intensities>max(.16,.035*peak))
    assert len(visible)>75 and visible[-1]<PERIOD
    # An ember can cross the bright threshold on adjacent fade frames. A
    # second ignition requires an intervening return to the quiet state.
    assert np.min(intensities[visible[0]:visible[-1]+1])>max(.09,.02*peak),family
    tmp.replace(path)
    return {"filename":path.name,"fps":60,"frames":240,"one_shot":True,"end_hold":48,
            "visible_span":[int(visible[0]),int(visible[-1])],"hold_max_mean_rgb_delta_255":hold_delta,
            "sha256":digest(path)}


def finish_family(root,family):
    folder=root/"final"/family
    folder.mkdir(parents=True,exist_ok=True)
    pages=[page_sheet(root,family,i,folder) for i in range(PERIOD//SLOTS)]
    poses=[pose for page in pages for pose in page["poses"]]
    assert poses[0]["box"] is None and poses[-1]["box"] is None
    boxes=np.array([pose["box"] for pose in poses if pose["box"] is not None])
    margin=int(min(boxes[:,:2].min(),SIZE-1-boxes[:,2:].max()))
    sector_reach=np.array([pose["reach"] for pose in poses])
    spans=np.max(boxes[:,2:]-boxes[:,:2]+1,axis=0)/PPT
    assert margin>=3 and min(spans)>26.4,(family,margin,spans)
    assert sector_reach.max(0).min()>13.10,(family,sector_reach.max(0))
    clip=preview(root,family,folder,pages)
    from hit_glow import export_page, standalone_blast
    for page in pages:
        color=folder/page["filename"]
        export_page(color,folder/(color.stem+"-glow.png"),SIZE,COLS,page["sha256"])
    standalone_blast(folder/"explosion.lua",family)
    qa={"family":family,"impact":IMPACTS[family],"source_px_per_tile":PPT,"sprite_scale":.5,
        "damage_radius_tiles":13.5,"nominal_blast_diameter_px":1728,"frame_px":SIZE,
        "frames":PERIOD,"fps":60,"native_cohort":393216,"sheet_grid":[COLS,ROWS],"clear_margin_px":margin,
        "visible_span_tiles":spans.tolist(),"peak_reach_16_sectors_tiles":sector_reach.max(0).tolist(),
        "simultaneous_min_sector_reach_tiles":float(sector_reach.min(1).max()),
        "peak_alpha_weighted_area_tiles2":max(q["area"] for q in poses),
        "first_and_last_clear":True,"bytes_in_sheets":sum((folder/p["filename"]).stat().st_size for p in pages),
        "sheets":[{k:v for k,v in p.items() if k!="poses"} for p in pages],"preview":clip}
    dump(folder/"qa.json",qa)
    return qa


def comparison_video(out, results):
    movie = out / "six-plasma-impacts.mp4"
    pending = movie.with_suffix(".writing.mp4")
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(), "-nostdin", "-hide_banner", "-loglevel", "error", "-y"]
    filters = []
    layout = []
    for i, result in enumerate(results):
        family = result["family"]
        cmd.extend(["-threads", "2", "-i", str(out / family / result["preview"]["filename"])])
        filters.append(
            f"[{i}:v]scale=384:384:flags=lanczos,pad=384:424:0:40:color=0x10151a,"
            f"drawtext=fontfile='C\\:/Windows/Fonts/segoeui.ttf':text='{IMPACTS[family]}':"
            f"fontcolor=white:fontsize=22:x=(w-tw)/2:y=7[v{i}]")
        layout.append(f"{384*(i%3)}_{424*(i//3)}")
    inputs = "".join(f"[v{i}]" for i in range(len(results)))
    filters.append(f"{inputs}xstack=inputs={len(results)}:layout={'|'.join(layout)}:shortest=1[grid]")
    cmd.extend(["-filter_complex_threads", "2", "-filter_complex", ";".join(filters), "-map", "[grid]",
                "-an", "-c:v", "libx264", "-threads", "4", "-preset", "fast", "-crf", "15",
                "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(pending)])
    subprocess.run(cmd, check=True)
    frames, seconds = imageio_ffmpeg.count_frames_and_secs(str(pending))
    assert (frames, seconds) == (PERIOD+48, 4.0), (frames, seconds)
    pending.replace(movie)
    return {"filename": movie.name, "frames": frames, "fps": 60, "sha256": digest(movie)}


def outer_band_density(root, result):
    family = result["family"]
    poses = [pose for p in sorted((root/"work"/family).glob("page-*.json"))
             for pose in json.loads(p.read_text())["poses"]]
    tick = footprint_frame(poses)
    row, col = divmod(tick % SLOTS, COLS)
    with Image.open(root/"final"/family/result["sheets"][tick//SLOTS]["filename"]) as page:
        cell = page.crop((col*SIZE, row*SIZE, (col+1)*SIZE, (row+1)*SIZE))
        alpha = np.asarray(cell.getchannel("A"))
    # Each 32 px square represents half a tile per side. Count one as occupied
    # when at least 1% of its pixels have 5% opacity. Ignore the central body.
    block = PPT//2
    blocks = SIZE//block
    y,x = np.indices((blocks, blocks))
    radius = np.hypot(x+.5-blocks/2, y+.5-blocks/2)*.5
    band = (radius >= 11) & (radius <= 13)
    visible = (alpha >= 13).reshape(blocks, block, blocks, block).sum(axis=(1,3))
    return {"frame":tick+1, "radial_band_tiles":[11,13], "cell_side_tiles":.5,
            "minimum_alpha":.05, "minimum_cell_fraction":.01, "cells":int(band.sum()),
            "occupied":int(np.sum(visible[band] >= math.ceil(.01*block*block))),
            "median_visible_fraction":round(float(np.median(visible[band])/(block*block)),4)}


def gallery(root,results):
    out=root/"final"
    overview=comparison_video(out,results)
    cards=[]
    for q in results:
        family=q["family"]
        q["outer_band_density"] = outer_band_density(root, q)
        dump(out/family/"qa.json", q)
        movie=family+"/"+q["preview"]["filename"]
        cards.append(f'<article><h2>{IMPACTS[family]}</h2><p>{TITLES[family]}</p>'
                     f'<video controls muted playsinline preload="metadata" poster="{family}/poster.jpg" src="{movie}"></video>'
                     f'<p><a href="{movie}">Preview MP4</a> · <a href="{family}/footprint.jpg">Blast footprint</a>'
                     f' · <a href="{family}/">Sprite sheets</a> · <a href="{family}/explosion.lua">Factorio settings</a></p></article>')
    (out/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plasma turret impacts</title>
<style>*{box-sizing:border-box}body{margin:0 auto;max-width:1400px;background:#10151a;color:#edf1ed;padding:4vw;
font:16px/1.5 "Segoe UI",sans-serif}h1{margin:0;font-size:clamp(28px,4vw,54px)}main{display:grid;gap:2rem;
grid-template-columns:repeat(auto-fit,minmax(min(370px,100%),1fr))}video{width:100%;display:block}h2{margin:1rem 0 0}
p{margin:.15rem 0 .8rem;color:#bccacc}a{color:#c1e6eb}</style>
<h1>Plasma turret impacts</h1><p>27-tile blast diameter · 64 source pixels per tile · One impact per film</p>
<p><a href="six-plasma-impacts.mp4">Watch all six impacts together</a></p>
<main>'''+"\n".join(cards)+"</main></html>",encoding="utf-8")
    dump(out/"dossier.json",{"native":json.loads((root/"native/complete.json").read_text()),
         "optics":"Regular Final Cycles emissive grain projected at native NeXus positions. Linear-light optical-depth accumulation.",
         "comparison":overview,"families":results})


def await_capture(root, frame=None):
    while True:
        if (root/"native/error.json").exists():
            raise RuntimeError((root/"native/error.json").read_text())
        if (root/"native/complete.json").exists():
            return
        if frame is not None:
            try:
                job=json.loads((root/"native/simulation/job.json").read_text())
                if job["state"] in ("cancelled","failed"):
                    raise RuntimeError(str(job.get("error") or job["state"]))
                if job.get("current_frame",0)>=frame:
                    return
            except (FileNotFoundError,json.JSONDecodeError):
                pass
        time.sleep(2)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--root",type=Path,required=True)
    ap.add_argument("--blender",default="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")
    ap.add_argument("--family",action="append",choices=TITLES)
    ap.add_argument("--workers",type=int,default=3)
    ap.add_argument("--stream",action="store_true",
                    help="Composite completed witness poses while the GPU simulates the next poses.")
    args=ap.parse_args()
    root=args.root.resolve()
    families=args.family or list(TITLES)
    if args.stream:
        # Render the optical reference before starting the native job. During
        # simulation only the host compositor runs against committed witnesses.
        assert (root/"optics/grain.f32").is_file()
        with ThreadPoolExecutor(max_workers=args.workers) as pool:
            for page in range(PERIOD//SLOTS):
                await_capture(root,2+(page+1)*SLOTS-1)
                list(pool.map(lambda f:page_sheet(root,f,page,root/"final"/f),families))
    await_capture(root)
    optics(root,args.blender)
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        list(pool.map(lambda f:finish_family(root,f),families))
    if all((root/"final"/f/"qa.json").exists() for f in TITLES):
        gallery(root,[json.loads((root/"final"/f/"qa.json").read_text()) for f in TITLES])
