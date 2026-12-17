"""Check the recorded scar handoffs and the final UHD video's timing, sound and chapters."""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw

from spectral_motion import TITLES
from youtube_masters import ART,HOME


def handoff(key):
    folder=HOME/"passes"/key/"script-output/showcase"/key
    meta=json.loads((folder/"take.json").read_bytes())
    assert meta["settled"] and meta["film_family"]==key and meta["capture_resolution"]==[3840,2160]
    assert len(meta["hit_counts"])==4 and min(meta["hit_counts"])>0
    assert meta["impact"]-meta["launch"]>=150
    def luminance(name):
        with Image.open(folder/name) as im:
            return np.asarray(im.convert("L"),dtype=np.int16)
    cold=luminance("scar-0490.jpg")
    ground=luminance("terrain-0000.jpg")
    zoom=meta["camera_zooms"]["scar"]*32
    # Use well-defined glass features, away from the four targets and their moving shadows.
    y,x=np.mgrid[4:cold.shape[0]-4:3,4:cold.shape[1]-4:3]
    tx,ty=(x-1920)/zoom,(y-1080)/zoom
    mask=tx*tx+ty*ty<13.5**2
    for ox,oy in ((-9,3),(8,-6),(-4,-8),(9,5)):
        mask &= (abs(tx-ox)>2.8)|(abs(ty-oy+1)>3.7)
    signal=abs(cold[y,x]-ground[y,x])
    mask &= signal>max(2,np.percentile(signal[mask],82))
    y,x=y[mask],x[mask]
    assert len(x)>1500,(key,len(x))
    desired=cold[y,x]
    rows=[]
    for t in range(477,485):
        im=luminance(f"scar-{t:04}.jpg")
        loss,dx,dy=min((float(np.abs(im[y+dy,x+dx]-desired).mean()),dx,dy)
                       for dy in range(-3,4) for dx in range(-3,4))
        strength=float(np.mean(abs(im[y,x]-ground[y,x]))/np.mean(abs(desired-ground[y,x])))
        assert dx==dy==0 and .94<strength<1.06,(key,t,dx,dy,strength)
        rows.append(dict(tick=t,dx=dx,dy=dy,luma_error=round(loss,3),relative_strength=round(strength,4)))
    midpoint=[]
    # A missing or double-drawn half would flash on the native 240-tick changeover.
    for t in range(234,247):
        with Image.open(folder/f"scar-{t:04}.jpg") as im:
            midpoint.append(np.asarray(im.convert("L").resize((960,540)),dtype=np.float32)[34:508,225:738])
    errors=np.array([np.abs(b-(a+c)/2).mean() for a,b,c in zip(midpoint,midpoint[1:],midpoint[2:])])
    assert max(errors[4:8])<max(1.2,3*float(np.median(errors))),(key,errors)
    return dict(sampled_native_pixels=len(x),ticks=rows,hit_counts=meta["hit_counts"],
                midpoint_luma_error=[round(float(value),3) for value in errors],
                flight_ticks=meta["impact"]-meta["launch"],render=json.loads((ART/key/"film-masters.json").read_bytes()))


def verify():
    import youtube_film as f
    assert f.HQ
    report_file=f.OUT/"production.json"
    report=json.loads(report_file.read_bytes())
    score=HOME/"edit/score/request.json"
    if score.exists():
        wanted=json.loads(score.read_bytes())["sha256"]
        deadline=time.monotonic()+600
        while report.get("music",{}).get("sha256")!=wanted:
            if time.monotonic()>deadline:raise TimeoutError("The requested soundtrack is still pending")
            time.sleep(1)
            report=json.loads(report_file.read_bytes())
        assert report["game_music"] is False
    probe=next((f.REPO/"output/media-review-tools").rglob("ffprobe.exe"))
    info=json.loads(subprocess.check_output([probe,"-v","error","-show_streams","-show_chapters","-of","json",f.MP4]))
    video,audio=(next(s for s in info["streams"] if s["codec_type"]==typ) for typ in ("video","audio"))
    assert (video["width"],video["height"],video["avg_frame_rate"],video["pix_fmt"])==(3840,2160,"60/1","yuv420p")
    assert video["color_space"]=="bt709" and int(video["nb_frames"])==report["frames"]
    packets=subprocess.check_output([probe,"-v","error","-select_streams","v:0","-show_packets",
        "-show_entries","packet=pts","-of","csv=p=0",f.MP4],text=True)
    pts=np.sort(np.array([int(s) for s in packets.splitlines()],dtype=np.int64))
    step=Fraction(1,60)/Fraction(video["time_base"])
    assert len(pts)==report["frames"] and pts[0]==0 and step.denominator==1 and np.all(np.diff(pts)==int(step))
    assert (audio["codec_name"],audio["sample_rate"],audio["channels"])==("aac","48000",2)
    assert abs(float(audio["duration"])-float(video["duration"]))<=1/60
    assert len(info["chapters"])==len(report["chapters"])==8
    for a,b in zip(info["chapters"],report["chapters"]):
        assert a["tags"]["title"]==b["title"] and abs(float(a["start_time"])-b["seconds"])<.002
    with f.MP4.open("rb") as movie:
        head=movie.read(2_000_000)
        assert head.index(b"moov")<head.index(b"mdat")
    subprocess.run([f.FF,"-v","error","-xerror","-i",f.MP4,"-map","0:v","-map","0:a","-f","null","-"],check=True)
    signal=f.decode(f.MP4)
    soundtrack_correlations=[]
    if score.exists():
        original=f.decode(HOME/"edit/score/scored-mix.wav")
        for sec in (8,32,63,86,99):
            s=slice(sec*48000,(sec+1)*48000)
            correlation=float(np.corrcoef(signal[s].ravel(),original[s].ravel())[0,1])
            assert correlation>.94,(sec,correlation)
            soundtrack_correlations.append(round(correlation,5))
    rms=[]
    for cue in report["cues"]:
        start=cue["frame"]*800
        level=float(10*np.log10(np.mean(signal[start:start+24000]**2)))
        assert level>-32,(cue,level)
        rms.append(round(level,1))
    assert float(report["loudness"]["input_tp"])<-.15
    frames,chapters,_,_=f.edit()
    def thumb(index):
        rgb=subprocess.check_output([f.FF,"-v","error","-ss",f"{index/60:.7f}","-i",f.MP4,
            "-an","-frames:v","1","-vf","scale=320:180","-f","rawvideo","-pix_fmt","rgb24","pipe:1"])
        return Image.frombytes("RGB",(320,180),rgb)
    grid=Image.new("RGB",(5*320,7*201),(14,17,19))
    draw=ImageDraw.Draw(grid)
    def show(row,column,index,label):
        grid.paste(thumb(index),(column*320,row*201))
        draw.text((column*320+4,row*201+182),label,fill="white")
    for row,key in enumerate(TITLES):
        for col,(part,frac) in enumerate((("gun",.68),("flight",.71),("blast",.74),("particles",.38),("scar",.86))):
            candidates=[i for i,(path,k,style,_) in enumerate(frames) if k==key and style in ("","title") and path.startswith(key+"/"+part+"-")]
            show(row,col,candidates[round((len(candidates)-1)*frac)],key+" / "+part)
    for col,(idx,label) in enumerate(((65,"Opening"),(chapters[-2][0]+100,"Modder example"),
            (chapters[-1][0]+34,"Six turrets"),(next(i for i,v in enumerate(frames) if "finale-0060" in v[0]),"Six impacts"),
            (len(frames)-42,"End card"))):
        show(6,col,idx,label)
    grid.save(f.MP4.parent/"contact-sheet.jpg",quality=94)
    handoffs={k:handoff(k) for k in TITLES}
    seams={}
    for frame in ("formation-0138.jpg","finale-0060.jpg","finale-0240.jpg","finale-0482.jpg"):
        zoom=.654 if frame.startswith("formation") else .608
        differences=[]
        for n,(left,right) in enumerate(zip(TITLES,list(TITLES)[1:]),-2):
            x=round(1920+n*34*32*zoom)
            strip=(x-3,0,x+3,2160)
            def samples(key):
                with Image.open(HOME/"passes"/key/"script-output/showcase/volley"/frame) as im:
                    return np.asarray(im.crop(strip),dtype=np.int16)
            dif=np.abs(samples(left)-samples(right))
            differences.append(dict(mean=round(float(dif.mean()),3),p99=round(float(np.percentile(dif,99)),1)))
        seams[frame]=differences
    qa=dict(decoded_to_end=True,fast_start=True,chapters=8,one_video_sample_per_60th=True,
            frames=report["frames"],duration=report["duration_seconds"],
            video={k:video[k] for k in ("codec_name","width","height","avg_frame_rate","color_space")},
            audio={k:audio[k] for k in ("codec_name","channels","sample_rate","bit_rate")},cue_dbfs=rms,handoffs=handoffs,
            volley_boundary_checks=seams,scored_aac_correlations=soundtrack_correlations)
    (f.OUT/"verification.json").write_text(json.dumps(qa,indent=2))
    print("Verified",f.MP4,flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--family",choices=TITLES)
    args=ap.parse_args()
    if args.family:print(json.dumps(handoff(args.family)))
    else:verify()
