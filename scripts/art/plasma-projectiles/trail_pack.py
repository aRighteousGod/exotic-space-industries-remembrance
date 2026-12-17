"""Build the versioned single-pack derivative of the approved full-frame archive."""
import argparse
from io import BytesIO
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from PIL import Image

from batch import HERE,REPO
from hit_glow import digest,emission,read_rows
from stage import glow
from trail_motion import CELL,FAMILIES,FRAMES

NAME="esir-plasma-effect-assets"
BASE_SHA="0590ea813efe71fa5e2d631835c50287e8f371a055db38f95e0e269d920bf2f8"
BASE=REPO/"output/plasma-projectiles/pack-fit/motion20"/(NAME+"_0.1.0.zip")
OUTPUT=REPO/"output/plasma-projectiles/trails-final"
VERSION="0.1.1"
FILE=NAME+"_"+VERSION+".zip"


def sheets(raw,family,full_filament=False):
    output={}
    for role,w,h,columns in (("filament",56,640,12),("accent",144,144,8)):
        atlases=[Image.new("RGBA",(columns*w,FRAMES//columns*h)) for _ in range(2)]
        levels=[[],[]]
        for i in range(FRAMES):
            y,x=i//6*192,i%6*CELL
            if role=="filament":
                # Turn the forward-facing (right) render north. The original
                # x=314 px is the orb anchor, five pixels below the rotated top.
                cell=np.pad(raw[y+4:y+44,x:x+CELL],((8,8),(0,0),(0,0)))
                offset=(0,315)
            else:
                core=raw[y+52:y+180,x+96:x+224]
                assert not (core[[0,-1],:,3].max()>256 or core[:,[0,-1],3].max()>256),(family,i)
                cell=np.pad(core,((8,8),(8,8),(0,0)))
                offset=(0,0)
            optical=glow(cell.astype(np.float32)/65535.)
            for j,rgba in enumerate((optical,emission(optical))):
                pixels=((rgba.astype(np.uint32)+128)//257).astype("uint8")
                pixels[pixels[:,:,3]==0]=0
                img=Image.fromarray(pixels)
                if role=="filament":img=img.transpose(Image.Transpose.ROTATE_90)
                a=np.asarray(img.getchannel("A"))
                assert not (a[:1].any() or a[-1:].any() or a[:,:1].any() or a[:,-1:].any()),(family,role,i)
                levels[j].append(int(a.sum()))
                atlases[j].paste(img,(w*(i%columns)+offset[0],h*(i//columns)+offset[1]))
        assert min(levels[0])>1000 if role=="filament" else levels[0][-1]==0
        assert max(levels[1])>500 and levels[0]!=levels[1],(family,role,levels)
        for j,sheet in enumerate(atlases):
            stream=BytesIO()
            if role=="filament" and j and not full_filament:
                # The narrow colour line stays at 64 px/tile. Box-filter premultiplied
                # light at 32 px/tile; every cell dimension and origin is even.
                sheet=sheet.resize((sheet.width//2,sheet.height//2),Image.Resampling.BOX)
            sheet.save(stream,"PNG",compress_level=9)
            filename=family+"-"+role+("-glow" if j else "")+".png"
            output[family+"/"+filename]=stream.getvalue()
    return output


def build(root,destination):
    assert digest(BASE)==BASE_SHA
    destination.mkdir(parents=True,exist_ok=True)
    new={"trails.lua":(HERE/"trails.lua").read_bytes()}
    families={}
    for f in FAMILIES:
        folder=root/"render"/f
        meta=json.loads((folder/"render.json").read_text())
        assert meta["quality"]["profile"]=="final" and meta["sha256"]==digest(folder/"atlas.png")
        raw=np.concatenate([a for _,a in read_rows(folder/"atlas.png",6*CELL,768)])
        new.update(sheets(raw,f))
        families[f]={"master_sha256":meta["sha256"],"poses":FRAMES,"layers":["filament","filament-glow","accent","accent-glow"]}
    archive=destination/FILE
    tmp=archive.with_suffix(".pending")
    base_prefix=NAME+"_0.1.0/"
    prefix=NAME+"_"+VERSION+"/"
    with ZipFile(BASE) as base, ZipFile(tmp,"w") as out:
        def put(name,payload):
            item=ZipInfo(prefix+name,date_time=base.infolist()[0].date_time)
            out.writestr(item,payload,compress_type=ZIP_DEFLATED,compresslevel=6)
        for old in base.infolist():
            assert old.filename.startswith(base_prefix)
            name=old.filename[len(base_prefix):]
            payload=base.read(old)
            if name=="info.json":
                meta=json.loads(payload)
                meta.update(version=VERSION,description="Six plasma projectiles with filament trails, detached accents, target hits, explosions, cooling scars and separate glow maps.")
                payload=json.dumps(meta,indent=2).encode()
            put(name,payload)
        for name,payload in new.items():put(name,payload)
    with ZipFile(tmp) as z,ZipFile(BASE) as base:
        assert z.testzip() is None and len(z.infolist())==len(base.infolist())+len(new)
        for old in base.infolist():
            name=old.filename[len(base_prefix):]
            if name!="info.json":
                entry=z.getinfo(prefix+name)
                assert (entry.CRC,entry.file_size)==(old.CRC,old.file_size)
    assert tmp.stat().st_size<250_000_000,"Exceeded the selected single-pack budget"
    tmp.replace(archive)
    summary={"archive":FILE,"sha256":digest(archive),"bytes":archive.stat().st_size,"base_sha256":BASE_SHA,
             "quality":"final","families":families,"trail_pngs":len(new)-1}
    (destination/"pack.json").write_text(json.dumps(summary,indent=2))
    print(archive,summary["bytes"],summary["sha256"],flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path)
    p.add_argument("--destination",type=Path,default=OUTPUT)
    args=p.parse_args()
    build(args.root,args.destination)
