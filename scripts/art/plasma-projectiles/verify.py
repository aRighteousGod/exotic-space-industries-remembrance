"""Check encoded preview timing and all three visible volleys in decoded video."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

from stage import KINDS, backgrounds


def verify(folder, name):
    folder = folder/name
    frames = {}
    for clip, count in (("loop",288),("volley",144)):
        video = folder/(clip+".mp4")
        n, seconds = imageio_ffmpeg.count_frames_and_secs(str(video))
        assert n==count and abs(seconds-count/60)<.021,(video,n,seconds)
        frames[clip]={"decoded_frames":n,"seconds":seconds}
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(),"-hide_banner","-loglevel","error","-i",str(folder/"volley.mp4"),
           "-vf","select=between(n\\,16\\,18)","-fps_mode","passthrough","-frames:v","3",
           "-f","rawvideo","-pix_fmt","rgb24","pipe:1"]
    raw = subprocess.check_output(cmd)
    actual = np.frombuffer(raw,np.uint8).reshape(3,284,960,3)
    plate = backgrounds()
    sprite = folder/(name+".png")
    checks = []
    with Image.open(sprite) as atlas:
        for tick in (16,17,18):
            for shot,(delay,dy) in enumerate(((0,-6),(8,3),(16,8))):
                age = tick-delay
                dist = .1*age+.13*age*(age+1)/2
                x = round(72+32*dist)
                assert 32<=x<=960-32
                col,row=age%12,age//12
                pic=atlas.crop((128*col,128*row,128*(col+1),128*(row+1))).convert("RGBA")
                pic=pic.resize((64,64),Image.Resampling.LANCZOS)
                for terrain,y in enumerate((91,204)):
                    center = y+dy
                    top = (35,148)[terrain]
                    ground=plate[terrain].crop((x-32,center-top-32,x+32,center-top+32))
                    expected=Image.alpha_composite(ground,pic)
                    crop=np.s_[18:46,18:46,:3]
                    observed=actual[tick-16,center-32:center+32,x-32:x+32].astype(float)[crop]
                    ground_error=float(abs(observed-np.asarray(ground)[crop]).mean())
                    art_error=float(abs(observed-np.asarray(expected)[crop]).mean())
                    assert ground_error>12 and art_error<ground_error*.5,(name,tick,shot,terrain,art_error,ground_error)
                    checks.append({"tick":tick,"shot":shot+1,"terrain":terrain,"center":[x,center],
                                   "sprite_mean_error":round(art_error,2),"empty_terrain_mean_error":round(ground_error,2)})
    qa=json.loads((folder/"qa.json").read_text())
    assert hashlib.sha256(sprite.read_bytes()).hexdigest()==qa["atlas_sha256"]
    render=json.loads((folder/"render.json").read_text())
    assert render["quality"]["profile"]=="final" and render["resources"]["cycles_device"]["scene_device"]=="GPU"
    assert render["quality"]["settings"]["samples"]==1024
    assert not any(d["use"] and d["type"]=="CPU" for d in render["resources"]["cycles_device"]["devices"])
    report={"variant":name,"videos":frames,"three_core_checks":checks,"atlas_sha256":qa["atlas_sha256"]}
    (folder/"preview-verification.json").write_text(json.dumps(report,indent=2))
    return report


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("root",type=Path)
    parser.add_argument("--variant",choices=KINDS,action="append")
    args=parser.parse_args()
    for k in args.variant or KINDS:
        r=verify(args.root,k)
        print(k,r["videos"],len(r["three_core_checks"]))
