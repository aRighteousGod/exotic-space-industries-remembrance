"""Render and verify one fixed-camera field study with both shipping sprite sets."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from collections import deque
import hashlib
import io
import json
import math
from pathlib import Path
import struct

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[4]
STAGE = ROOT / "output/meshy/steam-bots"
SIZE = (1920, 720)
CAMERA = {"x": -10, "y": -2.5, "zoom": 1.5, "width": 920, "height": 480}
LIMIT = 10_000_000
DURATIONS = [round((i+1)*1000/12)-round(i*1000/12) for i in range(144)]
CREAM, BRASS, MUTED = (240,235,221), (222,173,98), (176,184,177)
PANELS = (982, 1442)


def font(name, size):
    return ImageFont.truetype(str(Path("C:/Windows/Fonts") / name), size)


def base_card():
    yy, xx = np.indices((SIZE[1], SIZE[0]))
    shade = 6*np.exp(-((xx-380)**2/750000 + (yy-140)**2/180000))
    grain = np.random.default_rng(172).normal(0,0.65,SIZE[::-1])
    card = Image.fromarray(np.uint8(np.stack([shade+grain+v for v in (22,27,28)],axis=2)))
    d = ImageDraw.Draw(card)
    d.text((39,19),"EXOTIC SPACE INDUSTRIES  /  REMEMBRANCE",fill=BRASS,font=font("bahnschrift.ttf",20))
    d.text((1880,20),"STEAM AGE   /   ROBOTICS",fill=MUTED,anchor="ra",font=font("consola.ttf",19))
    d.text((37,40),"Steam bots",fill=CREAM,font=font("georgia.ttf",54))
    d.line((40,114,1880,114),fill=(110,97,76)); d.line((40,114,182,114),fill=BRASS,width=3)
    for x,title in zip((40,*PANELS),("FLIGHT YARD","LOGISTIC BOT","CONSTRUCTION BOT")):
        d.text((x,130),title,fill=MUTED,font=font("consola.ttf",21))
    d.rectangle((39,166,960,647),outline=(134,114,80))
    for x in PANELS:
        d.rectangle((x,166,x+438,647),fill=(30,37,37),outline=(78,83,74))
        cx,cy = x+219,392
        for radius in (115,148):
            d.ellipse((cx-radius,cy-radius,cx+radius,cy+radius),outline=(58,65,60))
        for j in range(64):
            a=math.tau*j/64
            d.line([(cx+math.sin(a)*r,cy-math.cos(a)*r) for r in (150 if j%4==0 else 155,160)],
                   fill=(121,111,85) if j%4==0 else (72,78,67))
        d.line((x+25,570,x+413,570),fill=(74,80,72))
    d.text((40,665),"Steam bots carry supplies and repair the flight yard.",fill=CREAM,font=font("segoeui.ttf",24))
    return card


def pose_at(i, role):
    # Hold the basket at a three-quarter angle and the claw in side profile;
    # the second hold shows the reverse sides of both mechanisms.
    first = 3 if role == "logistic" else 4
    second = first + 8
    if i < 12:
        heading = i * (first+1) // 12
        phase = "Travel"
    elif i < 60:
        heading, t = first, i-12
        phase = (("Hover","Travel","Loaded hover","Loaded travel")[t//12] if role == "logistic"
                 else ("Reach","Contact","Recoil","Reopen")[(t//3)%4])
    elif i < 84:
        heading = first + (i-60)*8//24
        phase = "Loaded travel" if role == "logistic" else "Travel"
    elif i < 132:
        heading, t = second, i-84
        if role == "logistic":
            phase = ("Loaded hover","Loaded travel","Hover","Travel")[t//12]
        elif t < 16:
            phase = "Hover" if t < 8 else "Travel"
        else:
            phase = ("Reach","Contact","Recoil","Reopen")[((t-16)//4)%4]
    else:
        heading = second + (i-132)*(16-second)//12
        phase = "Travel"
    return heading%16, phase


def sprite_tiles():
    tiles = {}
    for role in ("logistic","construction"):
        flight = "steam-"+role+"-bot"
        sources = [(flight, ("Hover","Travel","Loaded hover","Loaded travel") if role=="logistic" else ("Hover","Travel"))]
        if role=="construction":
            sources.append((flight+"-working",("Reach","Contact","Recoil","Reopen")))
        for name, phases in sources:
            with Image.open(STAGE/"factorio-export"/name/(name+".png")) as source:
                for h in range(16):
                    for n,phase in enumerate(phases):
                        x,y=(n,h) if name.endswith("-working") else (h,n)
                        tile=source.crop((x*96,y*96,(x+1)*96,(y+1)*96)).convert("RGBA")
                        tiles[role,h,phase]=tile.resize((288,288),Image.Resampling.NEAREST)
    return tiles


def chunk(tag, payload):
    return tag + struct.pack("<I",len(payload)) + payload + (b"\0" if len(payload)%2 else b"")


def u24(n):
    return n.to_bytes(3,"little")


def webp_patch(patch, xy, duration, first, method):
    # VP8L compresses these binary-alpha difference rectangles without changing
    # colors. Alpha-zero keeps the already decoded pixel in its exact position.
    memory=io.BytesIO()
    patch.save(memory,"WEBP",lossless=True,quality=100 if method==6 else 80,method=method)
    data=memory.getvalue()
    pos=12
    inner=b""
    while pos<len(data):
        size=int.from_bytes(data[pos+4:pos+8],"little")
        end=pos+8+size+size%2
        if data[pos:pos+4]==b"VP8L":
            inner=data[pos:end]
            break
        pos=end
    if not inner:
        raise ValueError("Missing lossless VP8L image")
    header=(u24(xy[0]//2)+u24(xy[1]//2)+u24(patch.width-1)+u24(patch.height-1)+u24(duration)
            + bytes([2 if first else 0]))
    return chunk(b"ANMF",header+inner)


def render(footage, out, method):
    base, tiles = base_card(), sprite_tiles()
    label_font, degree_font = font("bahnschrift.ttf",28), font("consola.ttf",21)
    source_hashes, patches, background_fraction = [], [], []
    previous, reference = None, None
    with ThreadPoolExecutor(max_workers=4) as pool:
        pending=deque()
        for i,duration in enumerate(DURATIONS):
            with Image.open(footage/f"{i+1:03}.png") as raw:
                if raw.size!=(920,480):
                    raise ValueError("Unexpected native aperture")
                shot=raw.convert("RGB")
            rgb=np.asarray(shot)
            if reference is None:
                reference=rgb.copy()
            background_fraction.append(float(np.all(rgb==reference,axis=2).mean()))
            frame=base.copy()
            frame.paste(shot,(40,167))
            d=ImageDraw.Draw(frame)
            for x,role in zip(PANELS,("logistic","construction")):
                h,phase=pose_at(i,role)
                tile=tiles[role,h,phase]
                frame.paste(tile,(x+75,248),tile)
                a=math.tau*h/16
                px,py=x+219+math.sin(a)*158,392-math.cos(a)*158
                d.ellipse((px-3,py-3,px+3,py+3),fill=BRASS)
                d.text((x+25,590),phase,font=label_font,fill=CREAM)
                d.text((x+413,594),f"{h*22.5:05.1f}°",anchor="ra",font=degree_font,fill=BRASS)
            if i==38:
                frame.save(out/"steam-bots-poster.png")
            source_hashes.append(hashlib.sha256(frame.tobytes()).hexdigest())
            if previous is None:
                patch, xy=frame,(0,0)
            else:
                difference=ImageChops.difference(frame,previous)
                box=difference.getbbox()
                if not box:
                    patch,xy=Image.new("RGBA",(1,1)),(0,0)
                else:
                    xy=(box[0]//2*2,box[1]//2*2)
                    box=(*xy,box[2],box[3])
                    r,g,b=difference.crop(box).split()
                    mask=ImageChops.lighter(r,ImageChops.lighter(g,b)).point([0]+[255]*255)
                    patch=Image.new("RGBA",mask.size)
                    patch.paste(frame.crop(box),(0,0),mask)
            pending.append(pool.submit(webp_patch,patch,xy,duration,i==0,method))
            if len(pending)>=8:
                patches.append(pending.popleft().result())
            previous=frame
        patches.extend(f.result() for f in pending)
    if min(background_fraction)<0.4:
        raise ValueError(f"Static terrain failed pixel registration: {min(background_fraction):.1%}")
    head=chunk(b"VP8X",b"\x12\0\0\0"+u24(SIZE[0]-1)+u24(SIZE[1]-1))
    anim=chunk(b"ANIM",b"\0\0\0\xff\0\0")
    payload=b"WEBP"+head+anim+b"".join(patches)
    return b"RIFF"+struct.pack("<I",len(payload))+payload,source_hashes,min(background_fraction)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("footage",type=Path)
    footage=parser.parse_args().footage
    timing=json.loads((footage.parent/"steam-bot-fixed.json").read_text())
    if timing["camera"]!=CAMERA or timing["frames"]!=144 or len(timing["ticks"])!=144 or not (
            timing["loaded_frames"] and timing["builder_frames"] and all(b-a==5 for a,b in zip(timing["ticks"],timing["ticks"][1:]))):
        raise ValueError("Expected one fixed 12-second native shot with both bot roles")
    out=STAGE/"showcase"
    out.mkdir(exist_ok=True)
    for method in (4,6):
        data,hashes,fraction=render(footage,out,method)
        print("Lossless method",method,"bytes",len(data),flush=True)
        if len(data)<LIMIT:
            break
    if len(data)>=LIMIT:
        raise ValueError("Lossless encoding exceeds the delivery limit")
    with Image.open(io.BytesIO(data)) as movie:
        assert movie.size==SIZE and movie.n_frames==144 and movie.info["loop"]==0
        for i,duration in enumerate(DURATIONS):
            movie.seek(i)
            rgb=movie.convert("RGB")
            if movie.info["duration"]!=duration or hashlib.sha256(rgb.tobytes()).hexdigest()!=hashes[i]:
                raise ValueError(f"Decoded pixels or timing differ at frame {i+1}")
    target=out/"steam-bots.webp"
    target.write_bytes(data)
    receipt=dict(file=target.name,bytes=len(data),lossless=True,width=SIZE[0],height=SIZE[1],frames=144,
                 duration_ms=sum(DURATIONS),loop=0,exact_decodes=len(hashes),camera=CAMERA,
                 minimum_identical_native_pixels=fraction,capture=timing,sha256=hashlib.sha256(data).hexdigest())
    (out/"verification.json").write_text(json.dumps(receipt,indent=2))
    print("Verified",target,flush=True)


if __name__=="__main__":
    main()
