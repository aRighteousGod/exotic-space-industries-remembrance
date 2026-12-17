"""Stage the native 96-pose atlas and generate previews from its decoded pixels."""
import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageEnhance

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/".codex/skills/meshy-blender-spritesheet/scripts"))
import png_frames

KINDS = {"captive-sun":"The Captive Sun","eclipse-engine":"The Eclipse Engine",
         "shear-star":"The Shear Star","fractured-helios":"The Fractured Helios"}
CELL = 128


def blur(a, sigma, r):
    distance = abs(np.arange(-r,r+1))
    # Compact optical spread preserves transparent packing space around the
    # outermost ejecta and rolls off smoothly before the finite kernel edge.
    taper = np.clip((r+1-distance)/2,0,1)
    g = np.exp(-.5*(distance/sigma)**2)*taper
    g /= g.sum()
    for axis in (0,1):
        pad = [(0,0)]*3
        pad[axis] = (r,r)
        src = np.pad(a,pad)
        extent = a.shape[axis]
        a = sum(w*src[i:i+extent] if axis==0 else w*src[:,i:i+extent] for i,w in enumerate(g))
    return a


def glow(rgba):
    rgb, alpha = rgba[:,:,:3], rgba[:,:,3:]
    emitting = rgb*alpha
    bloom = .42*blur(emitting,2.0,5)+.21*blur(emitting,3.0,6)
    halo_alpha = bloom.max(axis=2,keepdims=True)
    out_alpha = alpha+(1-alpha)*halo_alpha
    premul = emitting+(1-alpha)*bloom
    out = np.concatenate([premul/np.maximum(out_alpha,1e-12),out_alpha],axis=2)
    # Infinitesimal Gaussian tails disappear at the same cutoff on every pose.
    out[out_alpha[:,:,0]<1/1024] = 0
    return np.uint16(np.clip(out,0,1)*65535+.5)


def native_seam(native):
    errors = []
    with np.load(native/"poses/000.npz") as a, np.load(native/"poses/096.npz") as b:
        for role in range(len([k for k in a.files if k.startswith("TIME_")])):
            def sorted_points(p):
                order = p[f"TIME_{role}"].ravel().argsort()
                return p[f"POSITION_{role}"][order,:3]
            x,y = sorted_points(a),sorted_points(b)
            assert len(x)==len(y)
            errors.append(float(abs(x-y).max()) if len(x) else 0.)
    assert max(errors)<1e-4,errors
    return errors


def premul(frame):
    data = np.asarray(frame,dtype=np.float32)/255
    data[:,:,:3] *= data[:,:,3:]
    return data


def backgrounds():
    profile = json.loads((REPO/".codex/esir/factorio-development.json").read_text())
    executable = REPO/profile["engine_path"]
    terrain = executable.parents[2]/"data/base/graphics/terrain"
    result = []
    for file, brightness in [("dirt-7.png",.77),("concrete/refined-concrete.png",1.50)]:
        with Image.open(terrain/file) as im:
            # The first atlas row contains opaque terrain variants.
            strip = im.crop((0,0,1024,64)).convert("RGB")
        bg = Image.new("RGB",(1024,112))
        for row in range(4):
            bg.paste(strip,(-(row%3)*64,row*32))
            bg.paste(strip,(1024-(row%3)*64,row*32))
        result.append(ImageEnhance.Brightness(bg).enhance(brightness).convert("RGBA"))
    return result


def font(size):
    for path in ["C:/Windows/Fonts/segoeui.ttf","C:/Windows/Fonts/arial.ttf"]:
        if Path(path).is_file():
            return ImageFont.truetype(path,size)
    return ImageFont.load_default()


def write_video(path, images):
    iterator = iter(images)
    first = next(iterator)
    cmd = [imageio_ffmpeg.get_ffmpeg_exe(),"-nostdin","-hide_banner","-loglevel","error","-y",
           "-f","rawvideo","-pixel_format","rgb24","-video_size",f"{first.width}x{first.height}",
           "-framerate","60","-i","pipe:0","-an","-c:v","libx264","-preset","fast",
           "-crf","15","-pix_fmt","yuv420p","-movflags","+faststart",str(path)]
    proc = subprocess.Popen(cmd,stdin=subprocess.PIPE)
    try:
        proc.stdin.write(first.convert("RGB").tobytes())
        for im in iterator:
            proc.stdin.write(im.convert("RGB").tobytes())
    finally:
        proc.stdin.close()
    if proc.wait():
        raise RuntimeError("Could not encode "+str(path))


def movies(title, poses, folder):
    large = [p.resize((192,192),Image.Resampling.LANCZOS) for p in poses]
    small = [p.resize((64,64),Image.Resampling.LANCZOS) for p in poses]
    caption = font(16)
    gamebg = backgrounds()
    def loops():
        base = Image.new("RGBA",(432,256),(23,21,31,255))
        d = ImageDraw.Draw(base)
        d.text((12,7),title,font=caption,fill="#f7e7da")
        d.text((14,218),"3x detail",font=caption,fill="#c7b6c5")
        d.text((244,218),"Gameplay scale",font=caption,fill="#c7b6c5")
        for n in range(288):
            i = n%96
            img = base.copy()
            img.alpha_composite(large[i],(14,26))
            img.alpha_composite(small[i],(266,94))
            d = ImageDraw.Draw(img)
            label = f"Loop {n//96+1}   {i+1:02}/96"
            d.text((268,7),label,font=caption,fill="#d9c7ca")
            if i in (94,95,0,1):
                d.rectangle((12,246,420,249),fill="#f4c78b")
            yield img
    def volleys():
        base = Image.new("RGBA",(960,284),(23,21,31,255))
        d = ImageDraw.Draw(base)
        d.text((10,6),title+"  /  volley",font=caption,fill="#f7e7da")
        d.text((10,262),"Composited terrain   |   launches at ticks 0, 8, 16",font=caption,fill="#c7b6c5")
        # Follow the projectile group with a shared camera offset. Distances
        # use the actual start speed and acceleration with no deviation.
        for n in range(144):
            img = base.copy()
            t = n%48
            # Hold the muzzle through the final launch. All three complete
            # sprites are simultaneously in shot at ticks 16, 17 and 18.
            middle_age = max(0,t-8)
            middle_dist = .1*middle_age+.13*middle_age*(middle_age+1)/2
            camera = 0 if t<=18 else min(24,max(0,middle_dist-10))
            sx = round(camera*32)%1024
            for bg,y in zip(gamebg,(35,148)):
                img.alpha_composite(bg,(-sx,y))
                img.alpha_composite(bg,(1024-sx,y))
            for delay,dy in ((0,-6),(8,3),(16,8)):
                age = t-delay
                if age<0:
                    continue
                dist = .1*age+.13*age*(age+1)/2
                if dist>40:
                    continue
                x = round(72+32*(dist-camera))-32
                for y in (91,204):
                    # Camera follows the group until the first shot has passed.
                    img.alpha_composite(small[age%96],(x,y+dy-32))
            yield img
    write_video(folder/"loop.mp4",loops())
    write_video(folder/"volley.mp4",volleys())


def stage(render, out, name):
    folder = out/name
    folder.mkdir(parents=True,exist_ok=True)
    receipt = json.loads((render/name/"render.json").read_text())
    assert len(receipt["strips"])==9 and receipt["quality"]["profile"]=="final"
    phases = []
    for row in receipt["strips"]:
        src = render/name/f"strip-{row['first']:03}.png"
        assert hashlib.sha256(src.read_bytes()).hexdigest()==row["sha256"]
        raw, depth, meta = png_frames.read_frame(src)
        assert depth==16 and raw.shape==(128,128*row["frames"],8)
        raw = raw.copy().view(">u2").reshape(128,-1,4).astype(np.float32)/65535
        phases.extend(glow(raw[:,i*128:(i+1)*128]) for i in range(row["frames"]))
    sheet = np.concatenate([np.concatenate(phases[i:i+12],axis=1) for i in range(0,96,12)],axis=0)
    path = folder/(name+".png")
    png_frames.write_frame(path,sheet.astype(">u2").view(np.uint8).reshape(1024,1536,8),16,meta)
    continuation_path = folder/"continuation.png"
    continuation_pixels = phases[96].astype(">u2").view(np.uint8).reshape(128,128,8)
    png_frames.write_frame(continuation_path,continuation_pixels,16,meta)
    with Image.open(path) as atlas:
        poses = [atlas.crop((i%12*128,i//12*128,(i%12+1)*128,(i//12+1)*128)).convert("RGBA") for i in range(96)]
    arrays = [premul(im) for im in poses]
    deltas = [float(np.mean(abs(a-b))) for a,b in zip(arrays,arrays[1:]+arrays[:1])]
    cont = Image.fromarray((phases[96]>>8).astype(np.uint8))
    continuation = float(np.mean(abs(arrays[0]-premul(cont))))
    margins = []
    for phase in phases:
        yy,xx = np.nonzero(phase[:,:,3] > 128)
        margins.append(int(min(xx.min(),yy.min(),127-xx.max(),127-yy.max())))
    qa = {"frames":96,"cell":[128,128],"sheet":[1536,1024],"center":[64,64],
          "distinct":len({hashlib.sha256(p.tobytes()).hexdigest() for p in poses}),
          "alpha_margin_min_px":min(margins),"minimum_interframe_delta":min(deltas),
          "seam_delta":deltas[-1],"p95_delta":float(np.percentile(deltas[:-1],95)),
          "first_continuation_delta":continuation,"native_max_axis_errors":native_seam(Path(receipt["native"])),
          "continuation_sha256":hashlib.sha256(continuation_path.read_bytes()).hexdigest(),
          "atlas_sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
          "quality":"final","review":"Composited previews, source footage at 60 fps"}
    (folder/"render.json").write_text(json.dumps(receipt,indent=2))
    (folder/"qa.json").write_text(json.dumps(qa,indent=2))
    assert qa["distinct"]==96 and min(margins)>=2 and min(deltas)>0,qa
    assert deltas[-1] <= qa["p95_delta"]*1.6 and continuation < .002,qa
    from hit_glow import export_page, standalone_single
    light = export_page(path,folder/(name+"-glow.png"),128,12,qa["atlas_sha256"])
    standalone_single(folder/"animation.lua",light,True)
    movies(KINDS[name],poses,folder)
    print(name,qa,flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--render",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    parser.add_argument("--variant",choices=KINDS,action="append")
    args = parser.parse_args()
    for variant in args.variant or KINDS:
        stage(args.render,args.out,variant)
