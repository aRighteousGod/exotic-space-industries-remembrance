"""Edit the native takes, spend each film's WebP budget across its six camera cuts, and verify the decode."""
import argparse
import base64
from concurrent.futures import ProcessPoolExecutor
from io import BytesIO
import json
from pathlib import Path
import struct

import numpy as np
from PIL import Image,ImageDraw,ImageFont,_webp
from spectral_motion import TITLES,IMPACTS
from teaser_record import WORK,TAKE,OUTPUT,NATIVE,digest

SIZE=(1280,720)
LIMIT=10_000_000
PARTS=("muzzle","flight","impact","hit","detail","scar")
SCENES={"captive-sun":"Sunset · Sand","eclipse-engine":"Midnight · Cobblestone",
        "shear-star":"Morning · Refined concrete","fractured-helios":"Nightfall · Metal plate",
        "cobalt-undertow":"Dawn · Shoreline","viridian-thorn":"Noon · Grassland"}
HITS=TAKE/"isolated/ground-player/script-output/teaser-hits"
FONTS=Path("C:/Windows/Fonts")
TITLE=ImageFont.truetype(str(FONTS/"seguisb.ttf"),40)
LABEL=ImageFont.truetype(str(FONTS/"segoeui.ttf"),23)
CACHE=WORK/"encoded"/digest(Path(__file__))[:12]


def shots(key,part):
    take=json.loads(((HITS if part=="hit" else NATIVE)/key/"take.json").read_bytes())
    rows=[r.copy() for r in take["frames"] if r["part"]==part]
    if part=="muzzle":rows=[r for r in rows if r["tick"]<take["launch"]+5]
    if part=="flight":rows=[r for r in rows if r["t"]>=5 and r["tick"]<take["impact"]]
    if part=="impact":rows=[r for r in rows if r["t"]<=54]
    if part=="hit":rows=[r for r in rows if r["t"]<=78]
    if part=="detail":rows=[r for r in rows if 54<=r["t"]<=132]
    if part=="scar":rows=[r for r in rows if r["t"]>=136 and (r["t"]%8==0 or r["t"] in (479,494))]
    speed={"muzzle":1,"flight":.34,"impact":.72,"hit":.65,"detail":.85,"scar":1}[part]
    def stamp(i):return round((rows[i]["tick"]-rows[0]["tick"])*1000/(60*speed))
    for i,r in enumerate(rows):
        r["duration"]=(stamp(i+1)-stamp(i)) if i+1<len(rows) else round(1000/(30*speed))
        if part=="muzzle" and i==0:r["duration"]+=520
        if part=="scar" and i==len(rows)-1:r["duration"]+=950
    return rows


def frame(key,part,row):
    folder=HITS if part=="hit" else NATIVE
    with Image.open(folder/key/Path(row["path"]).name) as src:
        im=src.convert("RGB")
    if part=="impact":
        # Remove the neighboring firing lanes while keeping all four victims visible.
        im=im.crop((80,45,1200,675)).resize(SIZE,Image.Resampling.LANCZOS)
    if part=="hit":
        im=im.crop((144,42,1168,618)).resize(SIZE,Image.Resampling.LANCZOS)
    # Open the shadows in night footage while retaining black and the original emission peaks.
    gamma={"eclipse-engine":.77,"fractured-helios":.77,"cobalt-undertow":.9}.get(key,1)
    if gamma<1:
        im=im.point([round(255*(v/255)**gamma) for v in range(256)]*3)
    if part in ("muzzle","hit"):
        title=TITLES[key] if part=="muzzle" else "Target hit"
        subtitle=SCENES[key] if part=="muzzle" else "Isolated replay"
        d=ImageDraw.Draw(im)
        d.text((44,594),title,font=TITLE,fill="white",stroke_width=2,stroke_fill="#17191b")
        d.text((46,652),subtitle,font=LABEL,fill="#eeeeeb",stroke_width=1,stroke_fill="#17191b")
    return im


def segment(job):
    key,part,q=job
    rows=shots(key,part)
    file=CACHE/key/f"{part}-{q}.webp"
    if not file.exists():
        file.parent.mkdir(parents=True,exist_ok=True)
        enc=_webp.WebPAnimEncoder(SIZE,0xff000000,1,False,0,0,False,False)
        ms=0
        for row in rows:
            im=frame(key,part,row).convert("RGBA")
            enc.add(im.getim(),ms,False,q,100,6)
            ms+=row["duration"]
        enc.add(None,ms,False,q,100,0)
        tmp=file.with_suffix(".pending")
        tmp.write_bytes(enc.assemble(b"",b"",b""))
        tmp.replace(file)
    return (key,part,q,file.stat().st_size)


def chunk(tag,payload):
    return tag+struct.pack("<I",len(payload))+payload+(b"\0" if len(payload)%2 else b"")


def read_chunks(raw):
    assert raw[:4]==b"RIFF" and raw[8:12]==b"WEBP" and int.from_bytes(raw[4:8],"little")==len(raw)-8
    i=12
    while i<len(raw):
        n=int.from_bytes(raw[i+4:i+8],"little")
        yield raw[i:i+4],raw[i+8:i+8+n]
        i+=8+n+(n%2)
    assert i==len(raw)


def assemble(key,qualities):
    # Each cut was encoded as a standalone animation starting with an opaque full canvas.
    frames=[]
    for part in PARTS:
        file=CACHE/key/f"{part}-{qualities[part]}.webp"
        pieces=[p for tag,p in read_chunks(file.read_bytes()) if tag==b"ANMF"]
        assert pieces and pieces[0][:6]==bytes(6)
        assert [int.from_bytes(pieces[0][j:j+3],"little")+1 for j in (6,9)]==list(SIZE)
        frames.extend(chunk(b"ANMF",p) for p in pieces)
    head=bytes([0x12,0,0,0])+b"".join((s-1).to_bytes(3,"little") for s in SIZE)
    data=b"WEBP"+chunk(b"VP8X",head)+chunk(b"ANIM",b"\0\0\0\xff\1\0")+b"".join(frames)
    return b"RIFF"+struct.pack("<I",len(data))+data


def deliver(key,qualities):
    raw=assemble(key,qualities)
    assert len(raw)<LIMIT
    OUTPUT.mkdir(parents=True,exist_ok=True)
    file=OUTPUT/(key+".webp")
    playhead=0
    marks={}
    references={}
    for part in PARTS:
        rows=shots(key,part)
        marks[part]=playhead
        for i,row in enumerate(rows):
            if i in (len(rows)//2,len(rows)-1):
                references[playhead]=(part,row)
            playhead+=row["duration"]
    actual=0
    checks=[]
    with Image.open(BytesIO(raw)) as film:
        assert film.size==SIZE and film.info["loop"]==1 and film.is_animated
        for i in range(film.n_frames):
            film.seek(i)
            film.load()
            end=actual+film.info["duration"]
            for ts,(part,row) in references.items():
                if actual<=ts<end:
                    a=np.asarray(frame(key,part,row),dtype=np.int16)
                    b=np.asarray(film.convert("RGB"),dtype=np.int16)
                    delta=a-b
                    mae=float(np.abs(delta).mean())
                    assert mae<8,(key,part,mae)
                    test={"part":part,"source_tick":row["tick"],"mae":round(mae,3)}
                    if part=="flight":
                        # Sample emitted, saturated pixels around the tracked orb and filament.
                        roi=a[:390,480:800]
                        chroma=roi.max(2)-roi.min(2)
                        mask=(chroma>54)&(roi.max(2)>78)
                        decoded=b[:390,480:800]
                        assert mask.sum()>40,(key,"orb outside flight framing")
                        retained=float((decoded.max(2)-decoded.min(2))[mask].mean()/chroma[mask].mean())
                        assert retained>.70,(key,"flight chroma",retained)
                        test["orb_chroma_fraction"]=round(retained,3)
                    checks.append(test)
            actual=end
        count=film.n_frames
    assert actual==playhead and len(checks)==12
    tmp=file.with_suffix(".pending")
    tmp.write_bytes(raw)
    tmp.replace(file)
    native=json.loads((NATIVE/key/"take.json").read_bytes())
    replay=json.loads((HITS/key/"take.json").read_bytes())
    assert len(replay["layers"])==16
    return {"family":key,"title":TITLES[key],"impact":IMPACTS[key],"scene":SCENES[key],"daytime":native["daytime"],
            "file":file.name,"bytes":len(raw),"size":SIZE,"duration_ms":actual,"frames":count,"sha256":digest(file),
            "quality":qualities,"cut_ms":marks,"hits":native["hits"],"replay_render_objects":len(replay["layers"]),
            "checked_frames":checks,"pack":native["pack"],"engine":native["engine"]}


def run(warm=False):
    keys=list(TITLES)
    parts=[p for p in PARTS if not warm or p!="hit"]
    sizes={}
    with ProcessPoolExecutor(max_workers=9) as pool:
        def measure(jobs):
            for k,p,q,n in pool.map(segment,jobs):
                sizes[k,p,q]=n
        seeds=dict(zip(keys,(92,84,80,94,82,75),strict=True))
        measure([(k,p,seeds[k]) for k in keys for p in parts])
        if warm:return
        # Find the highest whole-number quality shared by all six camera cuts of each film.
        # Overestimate each segment's container overhead until the final assembly.
        lows={k:0 for k in keys}
        highs={k:101 for k in keys}
        nextq=dict(seeds)
        while nextq:
            measure([(k,p,q) for k,q in nextq.items() for p in PARTS if (k,p,q) not in sizes])
            for k,q in nextq.items():
                n=sum(sizes[k,p,q] for p in PARTS)-44*(len(PARTS)-1)
                print(k,"Q",q,n,flush=True)
                if n<LIMIT:lows[k]=q
                else:highs[k]=q
            nextq={}
            for k in keys:
                lo,hi=lows[k],highs[k]
                if hi-lo<=1:continue
                if lo==0 and hi>8:nextq[k]=hi-6
                elif hi==101 and lo<94:nextq[k]=lo+6
                else:nextq[k]=(lo+hi)//2
        assert min(lows.values())>0
        results=[]
        for k in keys:
            chosen={p:lows[k] for p in PARTS}
            # Use residual space on higher-quality cuts already encoded during the search.
            for p in ("flight","hit","detail","impact","scar","muzzle"):
                for q in sorted((q for kk,pp,q in sizes if kk==k and pp==p and q>chosen[p]),reverse=True):
                    choice={**chosen,p:q}
                    if sum(sizes[k,pp,choice[pp]] for pp in PARTS)-44*(len(PARTS)-1)<LIMIT:
                        chosen=choice
                        break
            results.append(deliver(k,chosen))
    report={"capture":json.loads((TAKE/"inputs.json").read_bytes()),"hit_capture":json.loads((TAKE/"isolated/inputs.json").read_bytes()),
            "films":results}
    (OUTPUT/"index.json").write_text(json.dumps(report,indent=2),encoding="utf8")
    gallery(results)
    print([(r["file"],r["bytes"]) for r in results],flush=True)


def gallery(records):
    cards=[]
    for r in records:
        t=0
        with Image.open(OUTPUT/r["file"]) as film:
            for i in range(film.n_frames):
                film.seek(i)
                film.load()
                t+=film.info["duration"]
                if t>r["cut_ms"]["impact"]+540:break
            poster=film.convert("RGB")
            poster.thumbnail((592,333),Image.Resampling.LANCZOS)
            buf=BytesIO()
            poster.save(buf,"JPEG",quality=88)
        img=base64.b64encode(buf.getvalue()).decode("ascii")
        cards.append(f'<article><a href="{r["file"]}"><img src="data:image/jpeg;base64,{img}" alt="Play {r["impact"]}"></a>'
            f'<h2><a href="{r["file"]}">{r["title"]}</a></h2><p>{r["impact"]} · {r["scene"]}</p>'
            f'<p>{r["duration_ms"]/1000:.1f} s · {r["bytes"]/1e6:.3f} MB · <a href="{r["file"]}" download>Download WebP</a></p></article>')
    (OUTPUT/"index.html").write_text('''<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1"><title>HELIOS — Six plasma shots</title>
<style>body{background:#161619;color:#edebe8;font:16px/1.45 system-ui;margin:3vw auto;padding:0 3vw;max-width:1440px}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(330px,100%),1fr));gap:2rem 1.5rem}a{color:#f3d2a0}img{width:100%;height:auto}
h2{font-size:1.2rem;margin:.5rem 0 .15rem}p{margin:.15rem 0;color:#bab7b4}header{margin-bottom:1.5rem}</style>
<header><h1>HELIOS</h1><p>Six plasma shots in Factorio. Select a film to play it.</p></header><main>'''+''.join(cards)+'</main></html>',encoding="utf8")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--warm",action="store_true")
    run(parser.parse_args().warm)
