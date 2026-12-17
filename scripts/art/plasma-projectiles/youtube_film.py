"""Edit the seven native HELIOS takes into a chaptered, stereo YouTube master."""
import bisect
from collections import defaultdict
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import sys
import time
import wave

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from spectral_motion import IMPACTS, TITLES
from teaser_record import digest
from youtube_capture import HQ, LINK, MEDIA, OUT, REPO, TAKES, UHD, WORK

FPS, RATE = (60 if UHD else 24), 48000
UI = 2 if UHD else 1
W, H = 1920*UI, 1080*UI
FF = imageio_ffmpeg.get_ffmpeg_exe()
SCRATCH = MEDIA/"edit" if UHD else WORK.parent
MP4 = (MEDIA/"master"/"HELIOS - Plasma Effects for Factorio - 4K60.mp4" if UHD
       else OUT/"HELIOS - Plasma Effects for Factorio.mp4")
SCENES = {
    "captive-sun": ("Sunset on sand", "#ffbc65"),
    "eclipse-engine": ("Midnight on cobblestone", "#df9ce9"),
    "shear-star": ("Morning on concrete", "#ffd687"),
    "fractured-helios": ("Nightfall on steel", "#ff98a8"),
    "cobalt-undertow": ("Dawn on the shoreline", "#86dfff"),
    "viridian-thorn": ("Noon on grass", "#bbf583"),
}
GOLD = "#f6c578"
INK = "#f4f2eb"
SKY = "#8ed7ef"


def take(key, root=None):
    result = json.loads(((root or TAKES) / key / "take.json").read_bytes())
    assert result["family"] == key and result["settled"] and result["pack"] == "1.0.0"
    if UHD:assert result["capture_resolution"]==[W,H]
    by_part = defaultdict(list)
    roots=([MEDIA/"passes"/lane/"script-output/showcase" for lane in TITLES]
           if HQ and key=="volley" and root is None else [root or TAKES])
    for row in result["rows"]:
        assert all((root/row["file"]).is_file() for root in roots)
        by_part[row["part"]].append((row["tick"], row["file"]))
    return result, by_part


def edit(read_take=take):
    frames, chapters, receipts, cues = [], [], {}, []
    sources = {}
    for key in [*TITLES, "volley"]:
        receipts[key], sources[key] = read_take(key)

    def cut(key, part, length, first, last, style="", section_start=None):
        available = sources[key][part]
        times, paths = zip(*available)
        assert times[0] <= first <= last <= times[-1], (key,part,first,last,times[0],times[-1])
        start = len(frames)
        # The UHD cut uses every consecutive native simulation tick exactly once per shot.
        ticks = range(first,last+1) if UHD else np.linspace(first,last,length)
        for i, tick in enumerate(ticks):
            j = min(len(times)-1, bisect.bisect_left(times, tick))
            if j and abs(times[j-1]-tick) <= abs(times[j]-tick):
                j -= 1
            if UHD:assert times[j]==tick,(key,part,tick)
            frames.append((paths[j], key, style, len(frames)-(start if section_start is None else section_start)))
        if UHD:return lambda tick: start+tick-first
        return lambda tick: start + int(np.argmin(abs(ticks - tick)))

    def cue(kind, index, frame, gain=1, pan=0.0):
        cues.append(dict(kind=kind, index=index, frame=frame, gain=gain, pan=pan))

    intro_key = "captive-sun"
    rec = receipts[intro_key]
    cut(intro_key, "blast", 72, rec["impact"]+2, rec["impact"]+(145 if UHD else 64), "intro")
    cue("impact", 1, 0, .62)
    chapters.append((0, "HELIOS / The Captive Sun"))

    for n, key in enumerate(TITLES,1):
        data, parts = receipts[key], sources[key]
        begin, launch, impact = (data[k] for k in ("begin","launch","impact"))
        if n > 1:
            chapters.append((len(frames), TITLES[key]))
        title_start = len(frames)
        muzzle = cut(key, "gun", 53, parts["gun"][0][0], launch+3, "title", title_start)
        cue("fire", n, muzzle(launch))
        entry = parts["arrival"][0][0]
        cut(key, "flight", 57, launch+4, entry-1)
        cut(key, "arrival", 9, entry, impact)
        cue("impact", n, len(frames))
        cut(key, "blast", 48, impact+1, impact+64)
        cut(key, "particles", 45, impact+(65 if UHD else 66), impact+142)
        cut(key, "scar", 136, impact+(143 if UHD else 144), impact+480)
        cut(key, "scar", 18, impact+(481 if UHD else 480), impact+500)
        assert begin < launch < impact

    guide = len(frames)
    chapters.append((guide, "Use HELIOS in your mod"))
    key = "cobalt-undertow"
    r = receipts[key]
    cut(key, "flight", 75, r["launch"]+5, r["impact"]-6, "guide", guide)
    cue("impact", 5, len(frames), .5, .35)
    cut(key, "blast", 80, r["impact"]+1, r["impact"]+(142 if UHD else 80), "guide", guide)
    cut(key, "scar", 93, r["impact"]+(143 if UHD else 145), r["impact"]+478, "guide", guide)

    chapters.append((len(frames), "All six fire"))
    key = "volley"
    r, p = receipts[key], sources[key]
    assert len(set(r["volley_launch"])) == len(set(r["volley_impacts"])) == 1
    launch, impact = r["launch"], r["impact"]
    assert launch == r["volley_launch"][0] and impact == r["volley_impacts"][0]
    fire = cut(key, "formation", 64, p["formation"][0][0], launch+1, "volley")
    cut(key, "formation", 48, launch+2, impact)
    for n in range(1,7):
        position = (n-3.5)*.30
        cue("fire", n, fire(launch), .32, position)
        cue("impact", n, len(frames), .32, position)
    cut(key, "finale", 93, impact+1, impact+166)
    cut(key, "finale", 151, impact+(167 if UHD else 168), impact+492, "end")
    return frames, chapters, cues, receipts


@lru_cache(maxsize=20)
def font(name, size):
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)


def txt(draw, xy, line, size, fill=INK, family="segoeuib.ttf"):
    draw.text(tuple(v*UI for v in xy), line, fill=fill, font=font(family,size*UI), anchor="lt")


@lru_cache(maxsize=24)
def graphic(style,key):
    # Pre-render type and gradients in full resolution, leaving the action unobstructed.
    layer = Image.new("RGBA",(W,H))
    horizontal = style in ("intro","guide")
    if horizontal:
        stop, feather = (685,530) if style=="intro" else (1000,250)
        alpha = np.clip(1-(np.arange(W)/UI-stop)/feather,0,1)
        mask = np.broadcast_to(np.round(alpha*246).astype("uint8")[None,:],(H,W))
    else:
        alpha = np.clip((np.arange(H)/UI-665)/310,0,1)
        mask = np.broadcast_to(np.round(alpha*212).astype("uint8")[:,None],(H,W))
    layer.paste((9,14,21,255),(0,0,W,H), Image.fromarray(mask))
    d = ImageDraw.Draw(layer)
    if style=="intro":
        d.rectangle(tuple(v*UI for v in (104,393,196,398)),fill=GOLD)
        txt(d,(100,436),"HELIOS",145)
        txt(d,(107,620),"Six plasma effects for Factorio",46,GOLD,"bahnschrift.ttf")
    elif style=="guide":
        txt(d,(90,186),"DATA STAGE",28,SKY,"consolab.ttf")
        txt(d,(86,244),"Give a projectile a trail",68)
        code = [
            'local plasma = require(',
            '    "__helios-plasma-effects__.lib.graphics")',
            '',
            'local fx = plasma.register(',
            '    "cobalt-undertow", {"flight"})',
            '',
            'projectile.animation = fx.flight.animation',
            'projectile.smoke = fx.flight.smoke',
        ]
        d.rectangle(tuple(v*UI for v in (90,365,94,724)),fill=SKY)
        for i,line in enumerate(code):
            txt(d,(117,370+i*45),line,29,("#b4e8ff" if i in (1,4) else INK),"consola.ttf")
        txt(d,(90,816),"Scale the orb and impact independently.",35,INK,"bahnschrift.ttf")
        txt(d,(90,876),"Your weapon controls speed, damage and sound.",30,"#b8c1c7","bahnschrift.ttf")
    elif style=="title":
        scene,color=SCENES[key]
        txt(d,(100,825),TITLES[key],78)
        txt(d,(104,931),IMPACTS[key]+"   /   "+scene,36,color,"bahnschrift.ttf")
    elif style=="volley":
        txt(d,(102,867),"All six fire",67)
        txt(d,(106,956),"Twilight on soil",32,GOLD,"bahnschrift.ttf")
    elif style=="end":
        txt(d,(98,782),"HELIOS",86)
        txt(d,(104,888),"High-Energy Library of Impacts, Orbs, and Scars",32,INK,"bahnschrift.ttf")
        txt(d,(104,949),LINK.removeprefix("https://"),48,GOLD,"bahnschrift.ttf")
    return layer


@lru_cache(maxsize=3)
def load_frame(path):
    family=path.split("/")[0]
    if HQ and family=="volley":
        zoom=.654 if "/formation-" in path else .608
        edges=[0,*[round(W/2+n*34*32*zoom) for n in (-2,-1,0,1,2)],W]
        base=Image.new("RGB",(W,H))
        # The 48-pixel blend lies in the ground between the 27.5-tile explosions.
        # Independent engine runs can choose slightly different surface texture variations.
        ramp=Image.frombytes("L",(48,1),bytes(round(i*255/47) for i in range(48))).resize((48,H))
        for i,key in enumerate(TITLES):
            with Image.open(MEDIA/"passes"/key/"script-output/showcase"/path) as im:
                assert im.size==(W,H)
                start=edges[i]+(24 if i else 0)
                base.paste(im.crop((start,0,min(W,edges[i+1]+24),H)),(start,0))
                if i:
                    left=edges[i]-24
                    base.paste(im.crop((left,0,left+48,H)),(left,0),ramp)
    else:
        root=MEDIA/"passes"/family/"script-output/showcase" if HQ else TAKES
        with Image.open(root/path) as im:
            assert im.size==(W,H)
            base=im.convert("RGB")
    # Lift low midtones in the night takes so dark steel and cooled glass survive video encoding.
    gamma={"eclipse-engine":.82,"fractured-helios":.86,"volley":.84}.get(family)
    if gamma:
        lut=[round(255*(i/255)**gamma) for i in range(256)]
        base=base.point(lut*3)
    return base


def picture(frame):
    path,key,style,age=frame
    base=load_frame(path)
    if not style:
        return base
    if style in ("guide","intro"):
        # Reveals the centered source action on the right of a left-aligned title.
        offset=(438 if style=="guide" else 370)*UI
        moved=Image.new("RGB",(W,H))
        moved.paste(base,(offset,0))
        base=moved
    result=base.copy()
    overlay=graphic(style,key)
    result.paste(overlay,(0,0),overlay)
    if UHD:age=age*24/FPS
    if style=="end" and age<18:
        return Image.blend(base,result,(age+1)/18)
    if style=="volley" and age>49:
        return Image.blend(base,result,max(0,(63-age)/14))
    if style=="title" and age>43:
        return Image.blend(base,result,max(0,(52-age)/9))
    return result


def run_ff(args,**kwargs):
    return subprocess.run([FF,"-hide_banner","-nostdin","-y",*map(str,args)],check=True,**kwargs)


def encode(frames,before_scene=None):
    out=SCRATCH/"picture.mp4"
    log=SCRATCH/"encode.log"
    args=[FF,"-hide_banner","-y","-f","rawvideo","-pixel_format","rgb24","-video_size",f"{W}x{H}",
          "-framerate",str(FPS),"-i","pipe:0","-vf","scale=out_color_matrix=bt709:out_range=limited",
          "-c:v","libx264","-profile:v","high","-crf","16","-preset","fast","-threads","8",
          "-g",str(2*FPS),"-pix_fmt","yuv420p","-color_primaries","bt709","-color_trc","bt709",
          "-colorspace","bt709","-an",str(out)]
    with log.open("wb") as handle, subprocess.Popen(args,stdin=subprocess.PIPE,stderr=handle) as encoder:
        previous=None
        for i,frame in enumerate(frames):
            if before_scene and previous!=frame[1]:
                before_scene(frame[1])
                previous=frame[1]
            encoder.stdin.write(picture(frame).tobytes())
            if i%480==0:print(f"Picture {i}/{len(frames)}",flush=True)
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError(log.read_text()[-3000:])
    return out


def decode(path):
    data=run_ff(["-loglevel","error","-i",path,"-ar",RATE,"-ac",2,"-f","f32le","pipe:1"],capture_output=True)
    return np.frombuffer(data.stdout,dtype="<f4").reshape(-1,2)


def ambient_loop(samples,size):
    # Overlap the two ends of each ambience recording to conceal the loop boundary.
    cross=min(RATE,len(samples)//8)
    fade=np.linspace(0,1,cross,dtype="float32")[:,None]
    bed=np.zeros((size,2),dtype="float32")
    for i in range(0,size,len(samples)-cross):
        layer=samples[:min(len(samples),size-i)].copy()
        n=min(cross,len(layer))
        if i:layer[:n]*=fade[:n]
        if len(layer)==len(samples):layer[-cross:]*=1-fade
        bed[i:i+len(layer)]+=layer
    return bed


def audio(frames,chapters,cues):
    world=REPO/".factorio-qc/engine-2.1.25/data/base/sound/world"
    weapon=REPO/"exotic-space-industries-remembrance-graphics-2/sounds/weapons"
    wind,water=world/"world_base_wind.ogg",world/"waterlap.ogg"
    inputs={p.name:digest(p) for p in (wind,water)}
    size=len(frames)*RATE//FPS
    bed=ambient_loop(decode(wind),size)*1.08
    start=chapters[4][0]*RATE//FPS
    end=chapters[5][0]*RATE//FPS
    shore=ambient_loop(decode(water),end-start)*2.5
    fade=np.linspace(0,1,RATE,dtype="float32")[:,None]
    shore[:RATE]*=fade
    shore[-RATE:]*=1-fade
    bed[start:end]+=shore
    for cue in cues:
        fire=cue["kind"]=="fire"
        stem="plasma_turret_firing_" if fire else "plasma_bullet_explosion_"
        path=weapon/(stem+str(cue["index"])+".ogg")
        inputs[path.name]=digest(path)
        signal=decode(path)
        # Maintain the authored stereo image, with a small pan for each gun in the wide volley.
        value=(.70 if fire else .93)*cue["gain"]
        signal=signal*(value/max(.5,np.max(np.abs(signal))))
        pan=cue["pan"]
        start=cue["frame"]*RATE//FPS
        end=min(size,start+len(signal))
        bed[start:end]+=signal[:end-start]*np.array([math.sqrt(1-pan),math.sqrt(1+pan)],dtype="float32")
    bed[-RATE:]*=1-fade
    bed*=.93/np.max(abs(bed))
    wav=SCRATCH/"game-mix.wav"
    with wave.open(str(wav),"wb") as handle:
        handle.setparams((2,2,RATE,0,"NONE","not compressed"))
        handle.writeframes((bed*32767).round().astype("<i2").tobytes())
    return wav,inputs


def loudness(path):
    info=run_ff(["-i",path,"-vn","-af","loudnorm=I=-17:TP=-1.5:LRA=12:print_format=json","-f","null","-"],capture_output=True)
    log=info.stderr.decode("utf8",errors="replace")
    return json.loads(log[log.rindex("{"):log.rindex("}")+1])


def finish(precut=None):
    OUT.mkdir(parents=True,exist_ok=True)
    SCRATCH.mkdir(parents=True,exist_ok=True)
    MP4.parent.mkdir(parents=True,exist_ok=True)
    frames,chapters,cues,takes=edit()
    assert 90*FPS<=len(frames)<=180*FPS
    audiofile,inputs=audio(frames,chapters,cues)
    stats=loudness(audiofile)
    # Only reuse a concurrent encode when every cut and title matches the actual completed takes.
    picturefile=precut[1] if precut and precut[0]==frames else encode(frames)
    meta=SCRATCH/"chapters.txt"
    entries=[";FFMETADATA1","title=HELIOS | Six plasma effects for Factorio"]
    for (start,title),stop in zip(chapters,[v[0] for v in chapters[1:]]+[len(frames)]):
        entries.extend(["[CHAPTER]",f"TIMEBASE=1/{FPS}",f"START={start}",f"END={stop}",f"title={title}"])
    meta.write_text("\n".join(entries)+"\n",encoding="utf8")
    adjust="loudnorm=I=-17:TP=-1.5:LRA=12:linear=true"+''.join(
        ':'+key+'='+stats[field] for key,field in
        [("measured_I","input_i"),("measured_TP","input_tp"),("measured_LRA","input_lra"),
         ("measured_thresh","input_thresh"),("offset","target_offset")])
    adjust+=f",aresample={RATE},apad,atrim=end_sample={len(frames)*RATE//FPS},asetpts=N/SR/TB"
    run_ff(["-loglevel","warning","-i",picturefile,"-i",audiofile,"-f","ffmetadata","-i",meta,
            "-map","0:v:0","-map","1:a:0","-map_metadata","2","-map_chapters","2","-c:v","copy",
            "-af",adjust,"-ar",RATE,"-c:a","aac","-b:a","320k","-movflags","+faststart",MP4])
    actual=loudness(MP4)
    def clock(frame):
        secs=frame//FPS
        return f"{secs//60:02d}:{secs%60:02d}"
    desc=["HELIOS | Six plasma effects for Factorio","",
          "Follow six plasma orbs from muzzle flash through flight, impact and the last glow of the scar. "
          "The closing volley fires all six together in Factorio.",
          "","HELIOS on the Factorio Mod Portal",LINK,"",
          "For modders, HELIOS supplies the flight, explosion, target hit, terrain shockwave and cooling scar. "
          "Register the components you need and set flight and impact scale in your own mod.","",
          *[clock(f)+" "+title for f,title in chapters],"",
          "Captured in Factorio with the ESIR plasma turret. Sound uses the ESIR firing and impact recordings "
          "and Factorio terrain ambience."]
    (OUT/"youtube-description.txt").write_text("\n".join(desc)+"\n",encoding="utf8")
    report=dict(file=MP4.name,bytes=MP4.stat().st_size,sha256=digest(MP4),frames=len(frames),fps=FPS,
                duration_seconds=len(frames)/FPS,size=[W,H],audio_hz=RATE,audio_channels=2,loudness=actual,
                game_sound_files=inputs,audio_method="Original stereo game recordings edited to native event frames",
                link=LINK,link_status="Planned Mod Portal address supplied by author; returned 404 before release",
                chapters=[dict(frame=f,seconds=f/FPS,title=t) for f,t in chapters],cues=cues,
                native={k:{key:value for key,value in r.items() if key!="rows"}|{"source_frames":len(r["rows"])}
                        for k,r in takes.items()},source_fingerprints=json.loads((MEDIA/"inputs.json").read_bytes()))
    if UHD:
        report.update(master_path=str(MP4),camera_sampling="One native simulation tick per output frame in each cut",
                      private_projectile_acceleration=.0098)
        (MP4.parent/"youtube-description.txt").write_bytes((OUT/"youtube-description.txt").read_bytes())
    if HQ:
        report.update(source_px_per_tile=64,volley_method="Six synchronized native 4K passes, one full-resolution effect lane from each",
                      temporal_sources="Original one-tick orb, filament, accent and explosion poses. Hits and cooling scars use alpha-weighted inbetweens between original poses.")
    (OUT/"production.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf8")
    print(MP4,len(frames),actual,flush=True)


def record_and_edit():
    """Start the edit while the subsequent native takes are still being photographed."""
    assert HQ
    reference=MEDIA.parent/"helios-youtube-4k60-r1/script-output/showcase"
    frames,_,_,_=edit(lambda key:take(key,reference))
    SCRATCH.mkdir(parents=True,exist_ok=True)
    def ready(key):
        receipt=(MEDIA/"inputs.json" if key=="volley" else
                 MEDIA/"passes"/key/"script-output/showcase"/key/"take.json")
        deadline=time.monotonic()+7200
        while not receipt.exists():
            if time.monotonic()>deadline:raise TimeoutError(f"Waiting for {receipt}")
            time.sleep(2)
    picturefile=encode(frames,ready)
    finish((frames,picturefile))


if __name__=="__main__":
    if "--during-capture" in sys.argv:record_and_edit()
    else:finish()
