"""Keep full-speed native gameplay crops before the private capture view closes."""
import hashlib
import json
import math
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
from PIL import Image

REPO=Path(__file__).resolve().parents[3]
NAMES=("witness-engine","palimpsest","black-suture")


def walkout_qualifies(witnesses):
    checked=[w for w in witnesses if w["elapsed"]==167]
    if len(checked)!=1 or len(checked[0]["actors"])!=3:
        return False
    # Verify that the engineer moves clear of the admission point and all
    # animation handles remain there.
    return all(3<actor["displacement"]<6 and actor["fixed_handles"]>0
               for actor in checked[0]["actors"])


def detail_capture_size(variant):
    if variant.get("visible_width",{}).get("target_width_tiles")==12:
        return 1344
    full_resolution=variant.get("authored_pixels_per_tile")==64 or any(layer["scale"]==.5 for layer in variant["layers"])
    return round(672*variant.get("world_size_multiplier",1)) if full_resolution else 0


def capture_layout(manifest):
    if manifest and all(v.get("visible_width",{}).get("target_width_tiles")==12 for v in manifest["variants"]):
        return 24,2304,672
    return 12,1536,512


def encode_capture(sequence,path,name,camera,size,crop=None,panorama=None):
    if sorted(p.stem for p in sequence.glob("*.png"))!=[f"{k:04d}" for k in range(1,289)]:
        raise ValueError("Incomplete native capture "+str(sequence))
    tool=imageio_ffmpeg.get_ffmpeg_exe()
    sound=REPO/"exotic-space-industries-remembrance-graphics-8/sounds/arrival-effects"/(name+".ogg")
    with Image.open(sequence/"0001.png") as first:
        if first.size!=(panorama if crop else (size,size)):
            raise ValueError("Unexpected engine capture resolution at "+str(sequence))
    command=[tool,"-hide_banner","-loglevel","error","-y","-threads","2",
             "-framerate","60","-start_number","1","-i",str(sequence/"%04d.png"),"-i",str(sound),
             "-map","0:v:0","-map","1:a:0"]
    if crop:
        command.extend(["-vf",crop])
    command.extend(["-c:v","libx264","-threads","3","-pix_fmt","yuv420p","-crf","13",
                    "-c:a","aac","-b:a","160k","-t","4.8","-movflags","+faststart",str(path)])
    subprocess.run(command,check=True)
    process=subprocess.run([tool,"-hide_banner","-i",str(path),"-map","0:v:0","-f","null","-"],
                           stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True)
    log=process.stderr.decode(errors="replace")
    count=re.findall(r"frame=\s*(\d+)",log)
    if not count or int(count[-1])!=288 or not re.search(r"Duration: 00:00:04\.80",log) or "Audio: aac" not in log:
        raise ValueError("Incorrect native clip duration, audio or frame count: "+str(path))
    return {"file":path.name,"variant":name,"camera":camera,"size":[size,size],
            "pixels_per_tile":32 if crop else 64,"sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
            "sound_sha256":hashlib.sha256(sound.read_bytes()).hexdigest(),
            "sound":"original cue synchronized to captured frame 1; offline mix"}


def export_native_clips(capture,output,report,manifest):
    output.mkdir(parents=True,exist_ok=True)
    walk=next(ctx for ctx in report["contexts"] if ctx["name"]=="factory-walkout")
    witnesses=walk["walkout"]
    if not walkout_qualifies(witnesses):
        raise ValueError("Walking actors must visibly clear their own fixed effects and stay apart")
    factory=next(ctx for ctx in report["contexts"] if ctx["name"]=="factory-day")
    seams=factory["segment_checks"]
    expected={(index,layer["name"],layer["offset"]+delta) for index,var in enumerate(manifest["variants"],1)
              for layer in var["layers"] if layer["name"].endswith("-01") for delta in (-1,0,1)}
    if {(row["variant"],row["layer"],row["elapsed"]) for row in seams}!=expected or len(seams)!=len(expected):
        raise ValueError("Actual animation transitions differ from the complete staged manifest")
    receipt={"walking_witness":witnesses,"segment_witness":seams,"fps":60,"frames":288,"engine":report["engine"],"clips":[]}
    spacing,wide,high=capture_layout(manifest)
    for series in ("animation","walkout"):
        for idx,variant in enumerate(manifest["variants"]):
            name=variant["name"]
            if name!=NAMES[idx]:
                raise ValueError("Packed order differs from the fixture's actor positions")
            path=output/(name+("-walkout" if series=="walkout" else "")+".mp4")
            side=672 if spacing==24 else max(384,64*math.ceil(336*variant.get("world_size_multiplier",1)/64))
            center=wide//2+(idx-1)*spacing*32
            crop=f"crop={side}:{side}:{center-side//2}:{(high-side)//2}"
            receipt["clips"].append(encode_capture(capture/series,path,name,series,side,crop,(wide,high)))
    for variant in manifest["variants"]:
        side=detail_capture_size(variant)
        if side:
            name=variant["name"]
            receipt["clips"].append(encode_capture(capture/"detail"/name,output/(name+"-detail.mp4"),name,"detail",side))
    (output/"verification.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    return receipt
