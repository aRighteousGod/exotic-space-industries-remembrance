"""Export the six HELIOS shots directly from the verified scored master."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, ProcessPoolExecutor
import hashlib
import itertools
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess

import numpy as np
from PIL import Image, ImageDraw, _webp

from spectral_motion import TITLES, IMPACTS
from teaser_films import chunk, read_chunks

REPO = Path(__file__).resolve().parents[3]
SHOW = REPO/"output/plasma-projectiles/helios-showcase/4k60"
OUT = SHOW/"webp"
REPORT = json.loads((SHOW/"production.json").read_bytes())
SOURCE = Path(REPORT["master_path"])
WORK = SOURCE.parents[1]/"webp-edit-v1"
FF = next((REPO/"output/media-review-tools").rglob("ffmpeg.exe"))
LIMIT = 10_000_000
PARTS = ("flight","arrival","blast","particles","scar")
BASE = (1500,1200)


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def times(key):
    index=list(TITLES).index(key)+1
    fire=next(c["frame"] for c in REPORT["cues"] if c["kind"]=="fire" and c["index"]==index)
    hit=next(c["frame"] for c in REPORT["cues"] if c["kind"]=="impact" and c["frame"]>fire)
    end=REPORT["chapters"][index]["frame"]
    native=REPORT["native"][key]
    take=json.loads((SOURCE.parents[1]/"passes"/key/"script-output/showcase"/key/"take.json").read_bytes())
    arrival=hit-(native["impact"]-min(r["tick"] for r in take["rows"] if r["part"]=="arrival")+1)
    assert hit+500==end
    return (fire+4,arrival,hit,hit+64,hit+142,end)


def schedule(key):
    edges=times(key)
    starts={}
    for i,part in enumerate(PARTS):
        a,b=edges[i:i+2]
        if part=="scar":
            # Sample the fast early cooling more often, and retain the exact settled-glass handoff.
            hit=edges[2]
            ticks=[*range(a,hit+260,3),*range(hit+260,hit+476,4),*range(hit+476,hit+484,2),*range(hit+484,b,4)]
        else:
            ticks=list(range(a,b,1 if part=="arrival" else 2))
        starts[part]=ticks
    return starts


def folder(key):
    return WORK/key


def extract(key):
    root=folder(key)
    root.mkdir(parents=True,exist_ok=True)
    points=sum(schedule(key).values(),[])
    signature=dict(source=REPORT["sha256"],frames=points,size=BASE,crop=[2700,2160,570,0])
    meta=root/"frames.json"
    raw=root/"frames.rgb"
    expected=BASE[0]*BASE[1]*3*len(points)
    if meta.exists() and raw.exists() and json.loads(meta.read_bytes())==json.loads(json.dumps(signature)) and raw.stat().st_size==expected:
        return
    start=points[0]
    # Seek exactly to the first frame, then select the original master frame numbers relative to it.
    runs=[]
    i=0
    while i<len(points):
        step=points[i+1]-points[i] if i+1<len(points) else 1
        j=i+1
        while j<len(points) and points[j]-points[j-1]==step:
            j+=1
        first,last=points[i]-start,points[j-1]-start
        runs.append(f"between(n,{first},{last})*not(mod(n-{first},{step}))")
        i=j
    select=("+".join(runs)).replace(",","\\,")
    filters=f"select={select},crop=2700:2160:570:0,scale={BASE[0]}:{BASE[1]}:flags=lanczos+accurate_rnd,format=rgb24"
    tmp=raw.with_suffix(".pending")
    subprocess.run([str(FF),"-v","error","-nostdin","-y","-threads","3","-ss",f"{start/60-.001:.9f}",
        "-i",str(SOURCE),"-map","0:v:0","-an","-sn","-dn","-vf",filters,"-filter_threads","2",
        "-frames:v",str(len(points)),"-fps_mode","passthrough","-f","rawvideo","-threads","1",str(tmp)],check=True)
    assert tmp.stat().st_size==expected
    tmp.replace(raw)
    meta.write_text(json.dumps(signature))
    print("Extracted",key,len(points),flush=True)


def source_frames(key):
    info=json.loads((folder(key)/"frames.json").read_bytes())
    return (np.memmap(folder(key)/"frames.rgb",dtype=np.uint8,mode="r",shape=(len(info["frames"]),BASE[1],BASE[0],3)),
            {n:i for i,n in enumerate(info["frames"])})


def picture(bank,index,tick,width):
    im=Image.fromarray(bank[index[tick]])
    if width!=BASE[0]:
        im=im.resize((width,width*4//5),Image.Resampling.LANCZOS)
    return im


def encode(key,part,ticks,width,q,method,end):
    bank,index=source_frames(key)
    enc=_webp.WebPAnimEncoder((width,width*4//5),0xff000000,0,False,0,0,False,False)
    stamp=lambda t:round(t*1000/60)-round(ticks[0]*1000/60)
    for t in ticks:
        im=picture(bank,index,t,width).convert("RGBA")
        enc.add(im.getim(),stamp(t),False,q,100,method)
    enc.add(None,stamp(end),False,q,100,method)
    return enc.assemble(b"",b"",b"")


def pilot(key):
    samples={}
    for part,ticks in schedule(key).items():
        # Consecutive windows sample native motion as well as the cost of an independent first frame.
        picks=np.linspace(0,len(ticks)-5,min(3,len(ticks)//5),dtype=int)
        sizes=[]
        for n in picks:
            group=ticks[n:n+5]
            raw=encode(key,part,group,1200,83,3,group[-1]+2)
            frames=[len(d)+8 for tag,d in read_chunks(raw) if tag==b"ANMF"]
            sizes.append((frames[0],sum(frames[1:])/4))
        samples[part]=round(float(np.mean([a for a,_ in sizes])+(len(ticks)-1)*np.mean([b for _,b in sizes])))
    (folder(key)/"pilot.json").write_text(json.dumps(samples))
    print("Pilot Q83",key,samples,sum(samples.values()),flush=True)


def u24(n):
    return int(n).to_bytes(3,"little")


def mux(parts, size, plays=0):
    header=bytes((0x12,0,0,0))+u24(size[0]-1)+u24(size[1]-1)
    data=b"WEBP"+chunk(b"VP8X",header)+chunk(b"ANIM",b"\0\0\0\xff"+plays.to_bytes(2,"little"))+b"".join(parts)
    return b"RIFF"+struct.pack("<I",len(data))+data


def smart_segment(key,part,ticks,width,q,end):
    """Keep still terrain. Refresh a tile as soon as its accumulated source change becomes visible."""
    size=(width,width*4//5)
    bank,index=source_frames(key)
    packets=[]
    previous=None
    for n,t in enumerate(ticks):
        rgb=np.asarray(picture(bank,index,t,width))
        duration=round((ticks[n+1] if n+1<len(ticks) else end)*1000/60)-round(t*1000/60)
        flags=2
        x=y=0
        if previous is None or (part=="scar" and t==ticks[-1]):
            previous=rgb.copy()
            im=Image.fromarray(rgb)
        else:
            delta=np.max(abs(rgb.astype(np.int16)-previous),axis=2).astype(np.uint8)
            delta=np.pad(delta,((0,(-size[1])%8),(0,(-size[0])%8))).reshape(
                (size[1]+7)//8,8,(size[0]+7)//8,8)
            # Large changes retain individual sparks. Small coherent changes retain gradual cooling.
            active=(delta.max((1,3))>=16)|(delta.mean((1,3))>=2.65)
            ys,xs=np.nonzero(active)
            if not len(xs):
                payload=packets[-1]
                hold=int.from_bytes(payload[12:15],"little")+duration
                packets[-1]=payload[:12]+u24(hold)+payload[15:]
                continue
            x,y=int(xs.min())*8,int(ys.min())*8
            right,bottom=min(size[0],int(xs.max()+1)*8),min(size[1],int(ys.max()+1)*8)
            crop=rgb[y:bottom,x:right]
            ref=previous[y:bottom,x:right]
            used=active[y//8:(bottom+7)//8,x//8:(right+7)//8]
            if used.mean()>.85:
                ref[:]=crop
                im=Image.fromarray(crop)
            else:
                mask=used.repeat(8,0).repeat(8,1)[:bottom-y,:right-x]
                np.copyto(ref,crop,where=mask[:,:,None])
                im=Image.fromarray(crop)
                im.putalpha(Image.fromarray(mask.astype(np.uint8)*255))
                flags=0
        buf=BytesIO()
        im.save(buf,format="WEBP",quality=q,method=6,alpha_quality=100)
        pixels=b"".join(chunk(tag,p) for tag,p in read_chunks(buf.getvalue()) if tag in (b"ALPH",b"VP8 ",b"VP8L"))
        packets.append(u24(x//2)+u24(y//2)+u24(im.width-1)+u24(im.height-1)+u24(duration)+bytes([flags])+pixels)
    return mux([chunk(b"ANMF",p) for p in packets],size)


def segfile(key,part,width,q):
    return folder(key)/f"{part}-{width}-q{q}.webp"


def render_segment(job):
    key,part,width,q=job
    path=segfile(*job)
    if not path.exists():
        ticks=schedule(key)[part]
        end=times(key)[PARTS.index(part)+1]
        raw=(encode(key,part,ticks,width,q,6,end) if part=="flight"
             else smart_segment(key,part,ticks,width,q,end))
        tmp=path.with_suffix(".pending")
        tmp.write_bytes(raw)
        tmp.replace(path)
    return job,path.stat().st_size


def complete_size(total):
    return sum(total)-44*(len(total)-1)


def build():
    widths={}
    offsets={"flight":-4,"arrival":4,"blast":3,"particles":3,"scar":1}
    def quality(base,p):return max(10,min(100,base+offsets[p]))
    for key in TITLES:
        pilot_data=json.loads((folder(key)/"pilot.json").read_bytes())
        # Stationary-camera scenes benefit from sparse updates; flight is dominated by scrolling terrain.
        estimate=pilot_data["flight"]+.54*sum(v for k,v in pilot_data.items() if k!="flight")
        widths[key]=max(840,min(1500,round(1200*(9_800_000/estimate)**.5/40)*40))
    sizes={}
    observations={k:{} for k in TITLES}
    bases={k:84 for k in TITLES}
    with ProcessPoolExecutor(max_workers=9) as pool:
        while bases:
            jobs=[(k,p,widths[k],quality(b,p)) for k,b in bases.items() for p in PARTS]
            for job,n in pool.map(render_segment,[j for j in jobs if j not in sizes],chunksize=1):
                sizes[job]=n
            next_bases={}
            for k,b in bases.items():
                hist=observations[k]
                total=complete_size([sizes[k,p,widths[k],quality(b,p)] for p in PARTS])
                hist[b]=total
                print(k,widths[k],"Q",b,total,flush=True)
                lo=max((q for q,n in hist.items() if n<LIMIT),default=None)
                hi=min((q for q,n in hist.items() if n>=LIMIT and (lo is None or q>lo)),default=None)
                if lo is not None and (lo==104 or (hi is not None and hi-lo<=2)):
                    continue
                if lo is not None and hi is not None:
                    factor=(LIMIT-hist[lo])/(hist[hi]-hist[lo])
                    guess=round(lo+(hi-lo)*factor)
                    guess=max(lo+1,min(hi-1,guess))
                else:
                    other=[(q,n) for q,n in hist.items() if q!=b and n!=total]
                    slope=.041
                    if other:
                        q,n=min(other,key=lambda pair:abs(pair[0]-b))
                        slope=max(.014,min(.13,np.log(total/n)/(b-q)))
                    guess=round(b+np.log(9_980_000/total)/slope)
                    guess=min(104,max(15,guess))
                    if total>=LIMIT:
                        guess=min(b-1,guess)
                        if guess<15:raise ValueError((k,"Cannot fit selected resolution",hist))
                    else:guess=max(b+1,guess)
                next_bases[k]=int(guess)
            bases=next_bases
    selections={}
    weights={"flight":3,"arrival":.55,"blast":1.7,"particles":2.1,"scar":2.0}
    for k,width in widths.items():
        choices=[[q for (name,part,w,q) in sizes if (name,part,w)==(k,p,width)] for p in PARTS]
        best=None
        for levels in itertools.product(*choices):
            n=complete_size([sizes[k,p,width,q] for p,q in zip(PARTS,levels)])
            if n>=LIMIT:continue
            # Penalize sacrificing an entire phase for a negligible gain in another.
            score=sum(weights[p]*(-np.exp(-(q-offsets[p])/13)) for p,q in zip(PARTS,levels))
            if best is None or (score,n)>best[:2]:best=(score,n,levels)
        assert best
        selections[k]=dict(width=width,qualities=dict(zip(PARTS,map(int,best[2]))),bytes=best[1])
    (WORK/"choices.json").write_text(json.dumps(selections,indent=2))
    return selections


def verify_source(key,bank,index,tick):
    # Decode with an independent, integral-second seek and an explicit frame number.
    second=max(0,tick//60-1)
    filters=(f"select=eq(n\\,{tick-second*60}),crop=2700:2160:570:0,"
             f"scale={BASE[0]}:{BASE[1]}:flags=lanczos+accurate_rnd,format=rgb24")
    frame=subprocess.check_output([str(FF),"-v","error","-nostdin","-threads","3","-ss",str(second),"-i",str(SOURCE),
        "-map","0:v:0","-frames:v","1","-an","-vf",filters,"-filter_threads","2","-threads","1","-f","rawvideo","pipe:1"])
    assert frame==bank[index[tick]].tobytes(),(key,tick,"master frame mismatch")


def finish_still(packets,source,base_q,remaining):
    # Playback stops on this opaque full-canvas frame, so it can use the residual budget independently.
    original=packets[-1]
    tag,frame=next(read_chunks(b"RIFF"+struct.pack("<I",len(original)+4)+b"WEBP"+original))
    assert tag==b"ANMF" and frame[:6]==bytes(6) and frame[15]==2
    assert tuple(int.from_bytes(frame[j:j+3],"little")+1 for j in (6,9))==source.size
    def render(q,lossless=False):
        out=BytesIO()
        source.save(out,"WEBP",quality=q,method=6,lossless=lossless)
        pixels=b"".join(chunk(tag,data) for tag,data in read_chunks(out.getvalue()) if tag in (b"VP8 ",b"VP8L"))
        return chunk(b"ANMF",frame[:16]+pixels)
    budget=len(original)+remaining
    lo,hi=base_q,101
    while hi-lo>1:
        mid=(hi+lo)//2
        candidate=render(mid)
        if len(candidate)<=budget:
            packets[-1],lo=candidate,mid
        else:hi=mid
    if lo==100:
        candidate=render(100,True)
        if len(candidate)<=budget:
            packets[-1]=candidate
            return "lossless"
    return lo


def deliver(key,choice):
    width=choice["width"]
    size=(width,width*4//5)
    packets=[]
    for part in PARTS:
        raw=segfile(key,part,width,choice["qualities"][part]).read_bytes()
        frames=[p for tag,p in read_chunks(raw) if tag==b"ANMF"]
        assert frames and frames[0][:6]==bytes(6)
        assert tuple(1+int.from_bytes(frames[0][j:j+3],"little") for j in (6,9))==size
        packets.extend(chunk(b"ANMF",f) for f in frames)
    base_size=44+sum(map(len,packets))
    assert base_size==choice["bytes"] and base_size<LIMIT,(key,base_size,choice)
    plan=schedule(key)
    bank,index=source_frames(key)
    edges=times(key)
    ticks=sum(plan.values(),[])
    cold_q=finish_still(packets,picture(bank,index,ticks[-1],width),choice["qualities"]["scar"],LIMIT-1-base_size)
    raw=mux(packets,size,plays=1)
    assert len(raw)<LIMIT
    at=lambda t:round(t*1000/60)-round(ticks[0]*1000/60)
    sample=[("launch",ticks[0]),("flight",plan["flight"][len(plan["flight"])//2]),
            ("arrival",plan["arrival"][-1]),("blast",plan["blast"][len(plan["blast"])//2]),
            ("particles",plan["particles"][len(plan["particles"])//2]),("cooling",plan["scar"][15]),
            ("before_handoff",plan["scar"][-7]),("handoff",plan["scar"][-6]),
            ("after_handoff",plan["scar"][-5]),("settled",ticks[-1])]
    for t in (ticks[0],plan["blast"][0],ticks[-1]):
        verify_source(key,bank,index,t)
    checks={}
    qa=[]
    poster=None
    elapsed=0
    decoded_timing=[]
    with Image.open(BytesIO(raw)) as film:
        assert film.size==size and film.info["loop"]==1 and film.is_animated
        count=film.n_frames
        for i in range(count):
            film.seek(i)
            film.load()
            stop=elapsed+film.info["duration"]
            assert stop>elapsed
            decoded_timing.append((elapsed,stop-elapsed))
            for label,t in sample:
                if elapsed<=at(t)<stop:
                    im=film.convert("RGB")
                    ref=np.asarray(picture(bank,index,t,width),dtype=np.int16)
                    compare=np.asarray(im,dtype=np.int16)
                    d=ref-compare
                    mae=float(abs(d).mean())
                    psnr=float(10*np.log10(255**2/max(1e-9,np.square(d,dtype=np.float32).mean())))
                    assert mae<8 and psnr>28,(key,label,mae,psnr)
                    scores={"frame":t,"source_time_seconds":round(t/60,3),"mae":round(mae,3),"psnr_db":round(psnr,2)}
                    if label=="flight":
                        roi=np.s_[:size[1]//2,2*width//5:3*width//5]
                        colored=np.ptp(ref[roi],axis=2)
                        mask=(colored>55)&(ref[roi].max(2)>85)
                        retention=np.ptp(compare[roi],axis=2)[mask].mean()/colored[mask].mean()
                        assert mask.sum()>50 and retention>.83,(key,retention)
                        scores["orb_color_retained"]=round(float(retention),3)
                    if label in ("flight","blast","particles","cooling","settled"):
                        qa.append(im.resize((230,184),Image.Resampling.LANCZOS))
                    if label=="blast":
                        poster=im.resize((440,352),Image.Resampling.LANCZOS)
                    checks[label]=scores
            elapsed=stop
    assert elapsed==at(edges[-1]) and len(checks)==len(sample) and len(qa)==5,(key,elapsed,checks)
    tmp=OUT/f"{key}.pending.webp"
    tmp.write_bytes(raw)
    subprocess.run([str(FF),"-v","error","-xerror","-threads","2","-i",str(tmp),"-map","0:v:0",
                    "-fps_mode","passthrough","-enc_time_base","1:1000","-f","null","-"],check=True)
    probe=subprocess.check_output([str(FF.with_name("ffprobe.exe")),"-v","error","-select_streams","v:0",
        "-show_packets","-show_entries","packet=pts_time,duration_time","-of","csv=p=0",str(tmp)],text=True)
    assert decoded_timing==[tuple(round(float(x)*1000) for x in row.split(",")) for row in probe.splitlines()]
    final=OUT/f"{key}.webp"
    tmp.replace(final)
    buf=BytesIO()
    poster.save(buf,"JPEG",quality=91)
    result=dict(family=key,title=TITLES[key],explosion=IMPACTS[key],file=final.name,bytes=len(raw),sha256=sha(final),
        dimensions=size,frames=count,duration_ms=elapsed,source_range_frames=[ticks[0],edges[-1]],
        quality=choice["qualities"],settled_still_quality=cold_q,
        cut_ms={p:at(plan[p][0]) for p in PARTS},checked=checks)
    return result,qa,base64.b64encode(buf.getvalue()).decode("ascii")


def publish():
    choices=json.loads((WORK/"choices.json").read_bytes())
    OUT.mkdir(parents=True,exist_ok=True)
    local=REPO/"temp/helios-film-webps"
    local.mkdir(exist_ok=True)
    grid=Image.new("RGB",(5*230,6*208),(15,18,21))
    draw=ImageDraw.Draw(grid)
    records=[]
    cards=[]
    with ThreadPoolExecutor(3) as pool:
        jobs={k:pool.submit(deliver,k,choices[k]) for k in TITLES}
        for i,(key,job) in enumerate(jobs.items()):
            record,strip,poster=job.result()
            records.append(record)
            for j,(pic,role) in enumerate(zip(strip,("Orb and filament","Explosion","Particles","Cooling","Settled"))):
                grid.paste(pic,(230*j,208*i))
                draw.text((230*j+4,208*i+186),f"{TITLES[key]} / {role}",fill="white")
            name=record["file"]
            cards.append(f'<article><a href="{name}"><img alt="Play {TITLES[key]}" src="data:image/jpeg;base64,{poster}"></a>'
                         f'<h2><a href="{name}">{TITLES[key]}</a></h2><p>{IMPACTS[key]} · {record["bytes"]:,} bytes</p></article>')
            print("Verified",key,record["bytes"],record["dimensions"],record["frames"],flush=True)
    grid.save(local/"decoded-review.jpg",quality=94)
    header='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>HELIOS · Six plasma shots</title><style>body{background:#131619;color:#ece9e1;font:16px/1.5 system-ui;margin:2rem auto;padding:0 1rem;max-width:1200px}main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(290px,100%),1fr));gap:2rem 1.5rem}img{width:100%;height:auto;display:block}h2{font-size:1.18rem;margin:.65rem 0 0}p{margin:0;color:#c8c7bf}a{color:#edca83}</style><h1>HELIOS</h1><main>'''
    (OUT/"index.html").write_text(header+"".join(cards)+"</main></html>",encoding="utf8")
    (OUT/"index.json").write_text(json.dumps(dict(source=str(SOURCE),source_sha256=REPORT["sha256"],
        source_canvas=REPORT["size"],source_fps=60,crop=[2700,2160,570,0],max_bytes_exclusive=LIMIT,
        playback="Real time, once through the settled scar",films=records),indent=2),encoding="utf8")


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("action",choices=["prepare","pilot","build","publish"])
    args=ap.parse_args()
    if args.action=="prepare":
        assert sha(SOURCE)==REPORT["sha256"]
    if args.action=="build":
        build()
    elif args.action=="publish":
        publish()
    else:
        with ThreadPoolExecutor(2 if args.action=="prepare" else 6) as pool:
            list(pool.map(extract if args.action=="prepare" else pilot,TITLES))
