"""Verify native motion and reduce each isolated Ultra tile into a shipping sprite."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import shutil
import sys

import numpy as np
from PIL import Image
from forms import DURATIONS, NATIVE_FIELDS, sheet_counts, RELEASES

REPO=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(REPO/".codex/skills/meshy-blender-spritesheet/scripts"))
from png_frames import read_frame

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def reduce_cell(tile):
    values=tile.astype(np.float32)/65535
    rgb,alpha=values[:,:,:3],values[:,:,3:]
    lin=np.where(rgb<=.04045,rgb/12.92,((rgb+.055)/1.055)**2.4)
    def box(a): return a.reshape(a.shape[0]//2,2,a.shape[1]//2,2,-1).mean(axis=(1,3))
    coverage=box(alpha)
    lin=box(lin*alpha)/np.maximum(coverage,1e-12)
    rgb=np.where(lin<=.0031308,12.92*lin,1.055*lin**(1/2.4)-.055)
    return Image.fromarray(np.clip(np.rint(np.concatenate([rgb,coverage],axis=2)*255),0,255).astype("uint8"))

def pack(root,keys):
    out=root/"packed"; out.mkdir(exist_ok=True)
    for key in keys:
        native=root/NATIVE_FIELDS.get(key,"native-r1")
        periods=json.loads((native/"periods.json").read_text())
        batch="world-release" if key in RELEASES else ("arc-relay" if key=="arc" else "ultra")
        render=json.loads((root/batch/(key+".json")).read_text())
        assert render["samples"]==4096 and render["min_samples"]==128
        npy=native/(key+".npy"); poses=np.load(npy)
        assert np.max(abs(poses[0]-poses[periods[key]]))<.001
        for role,count in sheet_counts(key,periods[key]).items():
            groups=render["groups"][role]
            assert sum(groups,[])==list(range(count))
            sheet=Image.new("RGBA",(12*128,math.ceil(count/12)*128))
            page_hashes=[]; unique=set(); visible_ticks=[]
            for i,group in enumerate(groups):
                path=root/batch/f"{key}-{role}-{i}.png"; page_hashes.append(sha(path))
                raw,depth,_=read_frame(path); assert depth==16
                cols=min(8,len(group))
                pixels=raw.view(">u2").reshape(math.ceil(len(group)/cols)*256,cols*256,4)
                for n,tick in enumerate(group):
                    x,y=n%cols*256,n//cols*256
                    frame=reduce_cell(pixels[y:y+256,x:x+256]); bbox=frame.getbbox()
                    if role!="primary" and tick==count-1: assert bbox is None
                    if role=="primary": assert bbox,(key,tick)
                    if bbox:
                        assert min(bbox[:2])>=1 and max(bbox[2:])<=127,(key,role,tick,bbox)
                        visible_ticks.append(tick)
                    unique.add(hashlib.sha256(frame.tobytes()).digest())
                    sheet.paste(frame,(tick%12*128,tick//12*128))
            if key=="arc" and role=="accent":
                assert visible_ticks==[4,5,6] and len(unique)==4, (visible_ticks,len(unique))
            elif key=="corrosive" and role=="accent":
                assert visible_ticks and set(visible_ticks)<=({0}|set(range(44,63)))
            elif role.startswith("release-"):
                assert visible_ticks==list(range(count-1)) and len(unique)>count*.9
            else:
                assert len(unique)>count*.75
            dest=out/f"{key}-{role}.png"; sheet.save(dest)
            (out/f"{key}-{role}.json").write_text(json.dumps(dict(frames=count,role=role,sha256=sha(dest),
                native=sha(npy),batch=batch,page_hashes=page_hashes,unique=len(unique)),indent=2))

if __name__=="__main__":
    cli=argparse.ArgumentParser();cli.add_argument("root",type=Path);cli.add_argument("keys",nargs="*")
    cli.add_argument("--promote",action="store_true");args=cli.parse_args()
    pack(args.root,args.keys or list(DURATIONS))
    if args.promote:
        dest=REPO/"../salvo-projectile-effects/salvo-projectile-effects/graphics/bullet-lingering"
        rows=[args.root/"packed"/f"{k}-{role}" for k in (args.keys or DURATIONS) for role in sheet_counts(k,0)]
        for row in rows: assert sha(row.with_suffix(".png"))==json.loads(row.with_suffix(".json").read_text())["sha256"]
        dest.mkdir(exist_ok=True)
        for row in rows: shutil.copyfile(row.with_suffix(".png"),dest/row.with_suffix(".png").name)
