"""Audit moving relief, its last emissive feature, packed layers and preview hold."""
import argparse
import json
from pathlib import Path
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image

from scar_maps import FAMILIES
from scar_publish import FFMPEG,SIZE,SLOTS,checksum,dump
from stage import png_frames


def verify_packed_bytes(dest,render,q):
    left,top,right,bottom=q["bounds"]
    w,h=q["frame_size"]
    checked=0
    for kind in ("glass","glow"):
        command=[FFMPEG,"-v","error","-threads","3","-start_number","0","-i",str(render/(kind+"-%03d.png")),
                 "-frames:v","120","-f","rawvideo","-pix_fmt","rgba64be","-threads","2","pipe:1"]
        with subprocess.Popen(command,stdout=subprocess.PIPE) as decoder:
            for name in q["pages"][kind]:
                atlas,depth,_=png_frames.read_frame(dest/name)
                assert depth==16 and atlas.shape==(2*h,4*w,8)
                for slot in range(SLOTS):
                    raw=decoder.stdout.read(SIZE*SIZE*8)
                    src=np.frombuffer(raw,np.uint8).reshape(SIZE,SIZE,8)
                    y,x=divmod(slot,4)
                    assert np.array_equal(src[top:bottom,left:right],atlas[y*h:(y+1)*h,x*w:(x+1)*w]),(name,slot)
                    checked+=1
                del atlas
            assert not decoder.stdout.read(1) and decoder.wait()==0
    assert checksum(render/"glass-120.png")==checksum(dest/q["cold_file"])
    return checked


def audit(root,family):
    dest=root/"final"/family
    render=root/"render"/family
    maps=root/"maps"/family
    q=json.loads((dest/"qa.json").read_text())
    profile=json.loads((render/"cycles.json").read_text())
    assert profile["profile"]["profile"]=="final" and profile["resources"]["cycles_device"]["scene_device"]=="GPU"
    frames=json.loads((maps/"maps.json").read_text())["frames"]
    assert len(frames)==121 and len(q["pages"]["glow"])==len(q["pages"]["glass"])==15
    packed=verify_packed_bytes(dest,render,q)
    cold_alpha=subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(),"-v","error","-i",
        str(render/"glow-120.png"),"-vf","extractplanes=a","-frames:v","1",
        "-pix_fmt","gray16be","-f","rawvideo","pipe:1"])
    assert len(cold_alpha)==1760*1760*2 and not np.frombuffer(cold_alpha,np.uint16).any()
    assert "delay=479," in (dest/"scar.lua").read_text()
    late=[]
    for idx in (65,95,112,118,119,120):
        x,y=frames[idx]["hero_xy"]
        cx,cy=round(880+64*x),round(880-64*y)
        box=(cx-46,cy-46,cx+47,cy+47)
        with Image.open(render/f"glow-{idx:03}.png") as im:
            alpha=np.asarray(im.crop(box).getchannel("A"))
        with Image.open(render/f"glass-{idx:03}.png") as im:
            patch=np.asarray(im.crop(box)).astype(float)
        with Image.open(dest/q["cold_file"]) as im:
            final=np.asarray(im.crop(box)).astype(float)
        delta=np.max(np.abs(patch-final),axis=2)
        late.append({"tick":idx*4,"xy":frames[idx]["hero_xy"],"hero_peak_glow":int(alpha.max()),
                     "hero_pixels_different_from_cold":int(np.count_nonzero(delta>=2))})
    assert late[-2]["hero_peak_glow"]>0 and late[-1]["hero_peak_glow"]==0
    assert late[-1]["hero_pixels_different_from_cold"]==0
    assert late[1]["hero_pixels_different_from_cold"]>15
    it=imageio_ffmpeg.read_frames(str(dest/q["preview"]["filename"]),pix_fmt="rgb24",
        output_params=["-vf","scale=240:240:flags=area"])
    meta=next(it)
    movie=np.array([np.frombuffer(b,np.uint8) for b in it]).astype(np.int16)
    assert len(movie)==540 and meta["fps"]==60 and meta["source_size"]==(960,960)
    differences=np.abs(movie[480:]-movie[-1])
    stable=float(differences.mean(axis=1).max())
    # An H.264 intra frame can requantize stationary terrain during the hold.
    # Check the mean and the tail as well as the source's zero 16-bit heat.
    p99=float(np.percentile(differences,99,axis=1).max())
    assert stable<1 and p99<=5,(stable,p99)
    assert float(np.abs(movie[-1]-movie[0]).mean())>.25
    q["verified_motion"]={"late_feature":late,"clear_glow_at_tick":480,
                          "cold_alpha_16bit_max":0,"decoded_frames":len(movie),
                          "packed_frames_byte_equal_16bit":packed,
                          "cold_hold_mean_rgb_delta_255":stable,"cold_hold_p99_rgb_delta_255":p99}
    dump(dest/"qa.json",q)
    print(family,late[-2],round(stable,4),flush=True)


if __name__=="__main__":
    ap=argparse.ArgumentParser();ap.add_argument("root",type=Path)
    ap.add_argument("--family",choices=FAMILIES,action="append")
    args=ap.parse_args()
    for family in args.family or FAMILIES:audit(args.root.resolve(),family)
