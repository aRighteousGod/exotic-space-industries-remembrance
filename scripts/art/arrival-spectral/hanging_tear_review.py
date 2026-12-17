"""View a registered 480-pose Hanging Tear on retained daytime and nighttime Factorio plates."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import subprocess

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from suture_registration import opening_registration

ROLES=("ground","rear","front","luminous")
REPO=Path(__file__).resolve().parents[3]
PLATES=REPO/".factorio-qc/managed/65f736dab4ee40be85ca788f1b217ba6/rendered"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def joined(source,frame):
    layers=[]
    for role in ROLES:
        with Image.open(source/role/f"{frame:04d}.png") as im:
            layers.append(im.convert("RGBA"))
    result=Image.new("RGBA",layers[0].size)
    for image in layers:
        result.alpha_composite(image)
    return result,layers[-1]


def run(source,dest,audio,title,zoom,center_stitch=False):
    manifest=json.loads((source/"render-manifest.json").read_bytes())
    assert manifest["state"]=="complete"
    for role in ROLES:
        assert sorted(p.stem for p in (source/role).glob("*.png"))==[f"{j:04d}" for j in range(1,481)]
    dest.parent.mkdir(parents=True,exist_ok=True)
    if not zoom:
        # The artist's native registration is retained; measure support across the entire shot.
        widths=[]
        for f in range(1,481):
            joined_image,_=joined(source,f)
            mask=np.asarray(joined_image.getchannel("A"))>=32
            columns=np.flatnonzero(mask.sum(axis=0)>=3)
            widths.append(0 if not len(columns) else int(columns[-1]-columns[0]+1))
        zoom=384/max(widths)
    plates=[]
    for scene in ("factory-day","factory-night"):
        with Image.open(PLATES/scene/"black-suture/z1-288.png") as img:
            plates.append(img.convert("RGBA"))
    side=plates[0].width
    if any(p.size!=(side,side) for p in plates):
        raise ValueError("The two review plates must have the same square viewport")
    registration=opening_registration(zoom) if center_stitch else None
    dx,dy=(round(t*32) for t in registration["shift_tiles"]) if registration else (0,0)
    camera_y=64 if center_stitch else 0
    if camera_y:
        # Pan two tiles down for the runoff. Extend only empty paving at the
        # bottom edge, leaving the original engineer and factory objects intact.
        for i,p in enumerate(plates):
            shifted=Image.new("RGBA",p.size)
            shifted.paste(p,(0,-camera_y))
            shifted.paste(p.crop((0,side-camera_y,side,side)),(0,side-camera_y))
            plates[i]=shifted
    template=Image.new("RGB",(side*2+4,side+44),(21,22,26))
    header=ImageDraw.Draw(template)
    font=ImageFont.truetype("C:/Windows/Fonts/segoeui.ttf",17)
    for x,context in ((12,"Daylight"),(side+16,"Night")):
        header.text((x,9),title+"   /   "+context,font=font,fill=(241,238,232))
    ff=imageio_ffmpeg.get_ffmpeg_exe()
    cmd=[ff,"-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{template.width}x{template.height}","-framerate","60","-i","pipe:0",
         "-i",str(audio),"-map","0:v","-map","1:a","-c:v","libx264","-preset","fast","-crf","12","-threads","4",
         "-vf","scale=out_color_matrix=bt709,format=yuv420p","-colorspace","bt709","-color_primaries","bt709",
         "-color_trc","bt709","-c:a","aac","-b:a","192k","-t","8","-movflags","+faststart",str(dest)]
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    widths=[]; samples=[]
    try:
        for f in range(1,481):
            joined_image,glow=joined(source,f)
            box=joined_image.getbbox()
            canvas=template.copy()
            scenes=[p.copy() for p in plates]
            if box:
                # Pad transparent borders before resizing to preserve filtered edges.
                l,u,r,b=box; box=(max(0,l-2),max(0,u-2),min(672,r+2),min(672,b+2))
                scaled=tuple(round((a-336)*zoom) for a in box)
                sz=(max(1,scaled[2]-scaled[0]),max(1,scaled[3]-scaled[1]))
                patch=joined_image.crop(box).resize(sz,Image.Resampling.LANCZOS)
                pos=(side//2+dx+scaled[0],side//2+dy-camera_y+scaled[1])
                if not (0<=pos[0] and 0<=pos[1] and pos[0]+sz[0]<=side and pos[1]+sz[1]<=side):
                    raise ValueError(f"Gameplay review would cut off the effect at {f}, {pos}, {sz}")
                scenes[0].alpha_composite(patch,pos)
                data=np.array(patch)
                columns=np.flatnonzero((data[:,:,3]>=32).sum(axis=0)>=3)
                widths.append(int(columns[-1]-columns[0]+1) if len(columns) else 0)
                data[:,:,:3]=(data[:,:,:3]*np.array([.56,.57,.69])).astype(np.uint8)
                dark=Image.fromarray(data)
                dark.alpha_composite(glow.crop(box).resize(sz,Image.Resampling.LANCZOS))
                scenes[1].alpha_composite(dark,pos)
            for x,panel in zip((0,side+4),scenes): canvas.paste(panel,(x,44))
            if f==16 and registration:
                # Two identically framed crops make the opening anchor easy to inspect.
                center=(side//2,side//2-23-camera_y)
                x,y=center
                pair=Image.new("RGB",(516,256))
                for i,panel in enumerate((plates[0],scenes[0])):
                    pair.paste(panel.crop((x-64,y-64,x+64,y+64)).resize((256,256),Image.Resampling.NEAREST),(i*260,0))
                pair.save(dest.with_name(dest.stem+"-opening.png"))
            if f in (75,160,270,345,392,401,413,446): samples.append((f,canvas.copy()))
            proc.stdin.write(canvas.tobytes())
    finally:
        proc.stdin.close()
        if proc.wait(): raise RuntimeError("Movie encode failed")
    encoded=subprocess.run([ff,"-hide_banner","-i",str(dest),"-map","0:v","-map","0:a","-f","null","-"],
        stdout=subprocess.DEVNULL,stderr=subprocess.PIPE,check=True).stderr.decode(errors="replace")
    assert int(re.findall(r"frame=\s*(\d+)",encoded)[-1])==480 and "Duration: 00:00:08.00" in encoded and "60 fps" in encoded
    sheet=Image.new("RGB",(4*300,2*316),(20,21,24))
    draw=ImageDraw.Draw(sheet)
    for i,(frame,im) in enumerate(samples):
        x=i%4*300;y=i//4*316
        sheet.paste(im.crop((0,44,side,side+44)).resize((300,292),Image.Resampling.LANCZOS),(x,y))
        draw.text((x+6,y+293),str(frame),fill="white")
    sheet.save(dest.with_suffix(".jpg"),quality=94)
    record=dict(frames=480,fps=60,seconds=8,projection="registered sprite layers over retained native plates; night shading approximated",
                source=str(source.resolve()),source_sha256=digest(source/"render-manifest.json"),movie_sha256=digest(dest),
                cue_sha256=digest(audio),scale=zoom,peak_width_pixels=max(widths),bytes=dest.stat().st_size)
    if registration:
        record.update(registration=registration,applied_screen_shift_px=[dx,dy],camera_pan_down_px=camera_y,
                      bottom_plate_extension_px=camera_y)
    dest.with_suffix(".json").write_text(json.dumps(record,indent=2))
    print(json.dumps(record),flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,required=True);p.add_argument("--video",type=Path,required=True)
    p.add_argument("--audio",type=Path,required=True);p.add_argument("--title",default="Black Suture")
    p.add_argument("--scale",type=float)
    p.add_argument("--center-opening-stitch",action="store_true")
    a=p.parse_args();run(a.source,a.video,a.audio,a.title,a.scale,a.center_opening_stitch)
