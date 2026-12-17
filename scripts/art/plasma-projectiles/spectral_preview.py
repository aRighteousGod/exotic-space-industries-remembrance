"""Build paired flight/impact review films from the final, decoded sprite sheets."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from uuid import uuid4

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw

from spectral_motion import IMPACTS, NEW, PERIOD, TITLES
from stage import backgrounds, font, write_video

APPROACH = 20
END_HOLD = 28
FILM_FRAMES = APPROACH + PERIOD + END_HOLD


def frames(path, cell, count, cols):
    with Image.open(path) as source:
        assert source.size == (cell * cols, cell * (count // cols))
        atlas = source.convert("RGBA")
    return [atlas.crop((i%cols*cell, i//cols*cell, (i%cols+1)*cell, (i//cols+1)*cell))
            for i in range(count)]


def path_for_flight(root, family):
    if family in NEW:
        return root / "final" / family / (family+"-flight.png")
    return root.parent / "candidates" / family / (family+".png")


def standalone(root, family, kind):
    atlas = root / "final" / family / f"{family}-{kind}.png"
    cell = 128 if kind=="flight" else 256
    poses = frames(atlas, cell, PERIOD, 16)
    backdrop = Image.new("RGBA",(512,512),"#10141a")
    # Keep one color reference per pose for checking the decoded H.264 frames.
    references = []
    timeline = list(range(PERIOD))
    if kind=="flight":
        timeline *= 2
    else:
        assert poses[-1].getchannel("A").getbbox() is None
        timeline.extend([PERIOD-1]*48)
    def pictures():
        for frame_number, pose in enumerate(timeline):
            picture = backdrop.copy()
            picture.alpha_composite(poses[pose].resize(picture.size,Image.Resampling.LANCZOS))
            if frame_number < PERIOD:
                references.append(np.asarray(picture.convert("RGB").resize((64,64),Image.Resampling.BOX),
                                             dtype=np.int16))
            yield picture

    output = root.parent / "previews"
    output.mkdir(parents=True,exist_ok=True)
    destination = output / f"{family}-{kind}.mp4"
    encoded = output / f".{destination.stem}-{uuid4().hex}.mp4"
    try:
        write_video(encoded,pictures())
        stream = imageio_ffmpeg.read_frames(str(encoded),pix_fmt="rgb24")
        meta = next(stream)
        assert meta["size"]==backdrop.size and meta["fps"]==60
        decoded = 0
        for i,raw in enumerate(stream):
            thumbnail = Image.frombytes("RGB",meta["size"],raw).resize((64,64),Image.Resampling.BOX)
            error = abs(np.asarray(thumbnail,dtype=np.int16) - references[timeline[i]])
            assert error.mean() < 2 and np.percentile(error,99)<12,(destination,i,error.mean())
            decoded += 1
        assert decoded==len(timeline)
        encoded.replace(destination)
    finally:
        encoded.unlink(missing_ok=True)
    print(f"{destination.name}: verified {decoded} frames against {atlas.name}",flush=True)


def movie(root, family):
    folder = root / "final" / family
    flight_path = path_for_flight(root, family)
    count, cols = (192,16) if family in NEW else (96,12)
    flights = frames(flight_path, 128, count, cols)
    impact_path = folder / (family+"-impact.png")
    impacts = frames(impact_path, 256, PERIOD, 16)
    # Only preview copies are resized. The 0.5 sprite scale at standard zoom
    # yields 64 and 128 pixels respectively on the terrain plates.
    def resized(sequence, width):
        return [im.resize((width,width),Image.Resampling.LANCZOS) for im in sequence]
    lf, li = resized(flights,244), resized(impacts,320)
    sf, si = resized(flights,64), resized(impacts,128)
    base = Image.new("RGBA",(800,562),"#10141a")
    draw = ImageDraw.Draw(base)
    draw.text((24,12),TITLES[family],font=font(25),fill="#f1f0e9")
    draw.text((25,55),"Flight",font=font(16),fill="#b8c4cc")
    draw.text((338,14),IMPACTS[family],font=font(22),fill="#f1f0e9")
    draw.line((303,59,303,337),fill="#37424a")
    draw.line((24,345,776,345),fill="#37424a")
    draw.text((24,354),"Impact on dirt and refined concrete",font=font(17),fill="#d9dfe3")
    ground = backgrounds()
    for i, bg in enumerate(ground):
        tile = Image.new("RGBA",(372,136))
        tile.alpha_composite(bg,(0,0))
        tile.alpha_composite(bg,(0,96))
        base.alpha_composite(tile,(24+i*380,389))
    draw.text((24,528),"Terrain composite at gameplay scale",font=font(14),fill="#9dabb4")
    def plates():
        for tick in range(FILM_FRAMES):
            impact_age = tick - APPROACH
            frame = base.copy()
            frame.alpha_composite(lf[tick%count],(40,88))
            if 0 <= impact_age < PERIOD:
                frame.alpha_composite(li[impact_age],(374,30))
            for x0 in (24,404):
                if impact_age < 0:
                    x = int(21 + 165*(tick/APPROACH)**1.6)
                    frame.alpha_composite(sf[tick%count],(x0+x-32,425))
                elif impact_age < PERIOD:
                    frame.alpha_composite(si[impact_age],(x0+186-64,393))
            yield frame
    path = folder / (family+".mp4")
    write_video(path,plates())
    decoded = imageio_ffmpeg.read_frames(str(path), pix_fmt="rgb24")
    metadata = next(decoded)
    poster_tick = APPROACH + (71 if family=="fractured-helios" else 64)
    brightness = []
    for index, raw in enumerate(decoded):
        rect = np.frombuffer(raw,np.uint8).reshape(562,800,3)[45:340,374:694].astype(np.int16)
        if index==0:
            background = rect
        brightness.append(float(np.abs(rect-background).mean()))
        if index==poster_tick:
            Image.frombytes("RGB",metadata["size"],raw).save(folder/"poster.jpg",quality=92)
    assert metadata["size"] == (800,562) and metadata["fps"] == 60 and len(brightness) == FILM_FRAMES
    # Measure the burst in the decoded movie, excluding the spinning flight panel.
    visible = np.flatnonzero(np.array(brightness) > max(.12, max(brightness)*.02))
    assert len(visible)>60 and np.all(np.diff(visible)==1)
    assert visible[0] >= APPROACH and visible[-1] < APPROACH+PERIOD
    info = {"movie":path.name, "frames":len(brightness), "fps":60, "seconds":FILM_FRAMES/60,
            "impact_plays":1, "impact_start_frame":APPROACH, "impact_frame_count":PERIOD,
            "clear_end_frames":END_HOLD, "decoded_visible_span":[int(visible[0]),int(visible[-1])],
            "flight_atlas_sha256":hashlib.sha256(flight_path.read_bytes()).hexdigest(),
            "impact_atlas_sha256":hashlib.sha256(impact_path.read_bytes()).hexdigest(),
            "mp4_sha256":hashlib.sha256(path.read_bytes()).hexdigest()}
    (folder / "preview.json").write_text(json.dumps(info,indent=2))
    print("Verified video",family,flush=True)


def gallery(root):
    folder = root / "final"
    native = json.loads((root / "native/complete.json").read_text())
    cards, archive = [], {}
    for family in (*NEW, *(f for f in TITLES if f not in NEW)):
        p = folder / family
        def href(path):
            return Path(os.path.relpath(path, folder)).as_posix()
        flight = href(path_for_flight(root, family))
        impact = href(p / (family+"-impact.png"))
        video = href(p / (family+".mp4"))
        singles = root.parent / "previews"
        flight_clip = href(singles / (family+"-flight.mp4") if family in NEW else
                           root.parent / "candidates" / family / "loop.mp4")
        impact_clip = href(singles / (family+"-impact.mp4"))
        assert all((folder/q).is_file() for q in (flight,impact,video,flight_clip,impact_clip))
        flight_qa = p/(family+"-flight.qa.json") if family in NEW else root.parent/"candidates"/family/"qa.json"
        impact_qa = p/(family+"-impact.qa.json")
        archive[family] = {"name":TITLES[family],"impact":IMPACTS[family],"flight_atlas":flight,
                           "impact_atlas":impact,"video":video,"flight_video":flight_clip,"impact_video":impact_clip,
                           "flight_qa":json.loads(flight_qa.read_text()),
                           "impact_qa":json.loads(impact_qa.read_text()),"video_qa":json.loads((p/"preview.json").read_text())}
        cards.append(f'<article><h2>{TITLES[family]}</h2><p>{IMPACTS[family]}</p>'
                     f'<video width="800" height="562" controls muted playsinline preload="metadata" poster="{family}/poster.jpg" src="{video}"></video>'
                     f'<footer><a href="{flight_clip}">Flight MP4</a><a href="{impact_clip}">Explosion MP4</a>'
                     f'<a href="{video}">Paired MP4</a><a href="{flight}">Flight sheet</a>'
                     f'<a href="{impact}">Impact sheet</a></footer></article>')
    quill = {p.stem.replace(".status",""):json.loads(p.read_text()) for p in root.glob("quill-*.status.json")}
    assert len(quill)==4 and all(v["usable"] and v["clean"] and v["turn"]==2 for v in quill.values())
    (folder/"dossier.json").write_text(json.dumps({"native":native,"quill":quill,"families":archive},indent=2))
    (folder/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>Plasma flights and impacts · ESIR</title>
<style>*{box-sizing:border-box}body{margin:0 auto;max-width:1480px;padding:3vw;color:#e8eae6;background:#0c1015;
font:16px/1.4 "Segoe UI",sans-serif}h1{font-size:clamp(28px,4vw,55px);letter-spacing:-.04em;margin:0 0 1.2rem}
nav{display:flex;gap:.7rem;margin:0 0 1.4rem}button{background:#172128;color:inherit;border:1px solid #52656a;border-radius:4px;padding:.4rem .85rem;font:inherit}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(420px,100%),1fr));gap:2rem}article{border-top:1px solid #3e4b50}
h2{margin:.7rem 0 0;font-weight:600}p{margin:.2rem 0 .7rem;color:#b4c4c8}video{width:100%;height:auto;display:block}
footer{display:flex;flex-wrap:wrap;gap:.5rem 1.25rem;padding-top:.5rem}a{color:#b6dfe8}a:hover{color:white}</style>
<h1>Plasma flights and impacts</h1><nav aria-label="Playback">
<button type="button" id="together">Play all</button><button type="button" id="restart">Restart together</button>
</nav><main>'''+"\n".join(cards)+'''</main><script>
const films=[...document.querySelectorAll('video')], together=document.getElementById('together');
function update(){together.textContent=films.every(v=>!v.paused)?'Pause all':'Play all';}
function playAll(restart){films.forEach(v=>{if(restart)v.currentTime=0;v.play().catch(update)});}
together.onclick=()=>{if(films.every(v=>!v.paused)){films.forEach(v=>v.pause())}else{playAll(false)}};
document.getElementById('restart').onclick=()=>playAll(true);
films.forEach(v=>{v.onplay=update;v.onpause=update});
</script></html>''',encoding="utf-8")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root",type=Path,required=True)
    parser.add_argument("--family",choices=TITLES,action="append")
    parser.add_argument("--wait",action="store_true")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--gallery-only",action="store_true")
    mode.add_argument("--standalone-only",action="store_true")
    args = parser.parse_args()
    if not args.gallery_only:
        for name in args.family or TITLES:
            if args.wait:
                while not (args.root/"final"/name/(name+"-impact.lua")).is_file():
                    time.sleep(4)
            if not args.standalone_only:
                movie(args.root,name)
            if name in NEW:
                standalone(args.root,name,"flight")
            standalone(args.root,name,"impact")
    if all((args.root/"final"/name/"preview.json").is_file() and
           (args.root.parent/"previews"/(name+"-impact.mp4")).is_file() for name in TITLES) and all(
           (args.root.parent/"previews"/(name+"-flight.mp4")).is_file() for name in NEW):
        gallery(args.root)
