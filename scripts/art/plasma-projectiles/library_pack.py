"""Assemble the public library from the CRC-checked full-frame pack and original art."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import re
import zlib
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

import numpy as np
from PIL import Image,ImageFilter

from ground_pack import OUTPUT as PRIOR, FILE as PRIOR_FILE, sha
from batch import HERE
from spectral_motion import TITLES
from trail_pack import sheets
from trail_motion import CELL
from hit_glow import read_rows

PUBLIC=HERE/"public-pack"
METADATA=json.loads((PUBLIC/"info.json").read_bytes())
PACK=METADATA["name"]
VERSION=METADATA["version"]
FILE=f"{PACK}_{VERSION}.zip"
OUTPUT=PRIOR.parent/("library-"+VERSION.replace(".",""))
SOURCE_SHA="7c84e25da6db99abd6ccc7438e6ccfb6da130de994230cff196271a1dbb6adda"
MAX_BYTES=262_100_000
HITS=Path("D:/ESIR/plasma-target-hits")
TURRET_MEDIA={"turret/plasma-turret.png","turret/plasma-turret_animation.png",
             *(f"turret/plasma_turret_firing_{i}.ogg" for i in range(1,7))}


def png(im):
    stream=BytesIO()
    im.save(stream,"PNG",compress_level=9)
    return stream.getvalue()


def thumbnail(base):
    back=Image.open(HERE/"thumbnail-backplate.png").convert("RGBA").resize((640,640),Image.Resampling.LANCZOS)
    sockets=[("captive-sun",160,57,34),("eclipse-engine",246,103,53),
             ("shear-star",246,203,40),("viridian-thorn",160,249,76),
             ("fractured-helios",74,203,47),("cobalt-undertow",74,103,92)]
    for key,cx,cy,t in sockets:
        layers=base.read(PRIOR_FILE[:-4]+"/"+key+"/layers.lua").decode()
        light,body=re.search(r'light and "([^"]+)" or "([^"]+)"',layers).groups()
        cols=int(re.search(r"line_length=(\d+)",layers)[1])
        cell=(t%cols*128,t//cols*128)
        box=(*cell,cell[0]+128,cell[1]+128)
        with Image.open(HITS/key/body) as src,Image.open(HITS/key/light) as glow:
            orb=src.convert("RGBA").crop(box)
            emission=glow.convert("RGBA").crop(box)
        crop=orb.getchannel("A").point(lambda a:255 if a>=12 else 0).getbbox()
        side=max(crop[2]-crop[0],crop[3]-crop[1])+6
        x=(crop[0]+crop[2]-side)//2
        y=(crop[1]+crop[3]-side)//2
        outer=(x,y,x+side,y+side)
        orb=orb.crop(outer).resize((148,148),Image.Resampling.LANCZOS)
        emission=emission.crop(outer).resize((148,148),Image.Resampling.LANCZOS)
        halo=emission.convert("RGBa").filter(ImageFilter.GaussianBlur(8)).convert("RGBA")
        pos=(2*cx-74,2*cy-74)
        back.alpha_composite(halo,pos)
        back.alpha_composite(orb,pos)
    back.save(OUTPUT/"magazine.png")
    return png(back.convert("RGB").resize((144,144),Image.Resampling.LANCZOS))


def archive(path,base,overrides):
    left=dict(overrides)
    removed=set()
    with ZipFile(path,"w") as output:
        def put(name,payload):
            item=ZipInfo(FILE[:-4]+"/"+name,date_time=(2026,12,6,0,0,0))
            output.writestr(item,payload,compress_type=ZIP_DEFLATED,compresslevel=6)
        for entry in base.infolist():
            name=entry.filename.split("/",1)[1]
            if name in TURRET_MEDIA:
                removed.add(name)
                continue
            put(name,left.pop(name) if name in left else base.read(entry))
        for name,payload in sorted(left.items()):put(name,payload)
    with ZipFile(path) as output:
        assert output.testzip() is None and len(set(output.namelist()))==len(output.namelist())
        assert removed==TURRET_MEDIA
        assert not any("/turret/" in n or n.lower().endswith((".ogg",".wav",".mp3",".flac")) for n in output.namelist())
    assert path.stat().st_size<=MAX_BYTES,path.stat().st_size


def orb8(path):
    with Image.open(path) as im:a=np.array(im.convert("RGBA"))
    a[a[:,:,3]==0]=0
    return png(Image.fromarray(a))


def difference(old,new):
    def optics(payload):
        with Image.open(BytesIO(payload)) as im:
            return np.asarray(im.convert("RGBA").convert("RGBa"),dtype=np.int16)
    a,b=optics(old),optics(new)
    assert a.shape==b.shape
    visible=(a[:,:,3]>0)|(b[:,:,3]>0)
    if not visible.any():return 0.0
    delta=a[visible]-b[visible]
    return round(float(np.sqrt(np.mean(np.square(delta,dtype=np.float64)))),4)


def impact_glow(key,page):
    """Reduce the original eight poses independently at the existing world scale."""
    name=f"{key}-impact-{page:02d}-glow.png"
    sheet=Image.new("RGBA",(1100,550))
    with Image.open(HITS/key/name) as master:
        assert master.size==(7040,3520)
        for i in range(8):
            col,row=i%4,i//4
            pose=master.crop((1760*col,1760*row,1760*(col+1),1760*(row+1)))
            sheet.paste(pose.convert("RGBA").resize((275,275),Image.Resampling.BOX),(275*col,275*row))
    pixels=np.array(sheet)
    pixels[pixels[:,:,3]==0]=0
    return name,png(Image.fromarray(pixels))


def compressed_cost(base,prefix,name,payload):
    # ZIP deflate stores the stream without zlib's two-byte header and four-byte checksum.
    return len(zlib.compress(payload,6))-6-base.getinfo(prefix+name).compress_size


def scar_source(source,key):
    """Adapt the original family factory for both the release library and direct imports."""
    replacements=(
        ("return function(graphics)","return function(graphics, suffix)"),
        (f'local name="ei-plasma-{key}-scar"',f'local name="ei-plasma-{key}-scar"..(suffix or "")'),
        ("-- Extend the three returned prototypes","-- Extend the returned prototypes"),
        ("-- The trigger delivers on the following update. Delay 479 makes\n"
         "        -- the first cold tick 480, directly after the last hot tick 479.",
         "-- The native start trigger gives the cooling animation 120 four-tick poses."),
        ("delay=479,","delay=480,"),
        ("return {prototypes={cold,handoff,hot},on_impact={type=\"create-entity\",entity_name=name,check_buildability=true}}",
         'return require("__helios-plasma-effects__.lib.scar_handoff")(cold,handoff,hot)'),
    )
    for old,new in replacements:
        assert source.count(old)==1,(key,old)
        source=source.replace(old,new)
    return source


def upgrades(base,changes,baseline):
    prefix=PRIOR_FILE[:-4]+"/"
    budget=MAX_BYTES-baseline
    measured=[]
    def add(name,payload):
        nonlocal budget
        cost=compressed_cost(base,prefix,name,payload)
        changes[name]=payload
        budget-=cost
        return cost
    ground=base.read(prefix+"ground.lua").decode()
    for key in TITLES:
        folder=key+"/"
        layers=base.read(prefix+folder+"layers.lua").decode()
        light,body=re.search(r'light and "([^"]+)" or "([^"]+)"',layers).groups()
        for file in (body,light):
            name=folder+file
            pixels=orb8(HITS/key/file)
            error=difference(base.read(prefix+name),pixels)
            cost=add(name,pixels)
            measured.append(dict(file=name,upgrade="RGBA8 orb" if file==body else "RGBA8 orb emission",
                                 bytes=cost,prior_premultiplied_rmse=error))
        before=budget
        for i in range(1,16):
            page=PRIOR.parent/"pack-fit/bank"/key/"scar-glow-12-120"/f"{i:02d}.png"
            add(folder+key+f"-scar-glow-{i:02d}.png",page.read_bytes())
        desc=changes[folder+"scar.lua"].decode()
        assert "width=275, height=275, scale=3.2" in desc
        add(folder+"scar.lua",desc.replace("width=275, height=275, scale=3.2","width=330, height=330, scale=2.666666666666667").encode())
        measured.append(dict(family=key,upgrade="scar emission 10 to 12 px/tile",bytes=before-budget))
        # Regenerate the filament emission from the registered 16-bit NeXus render.
        raw=PRIOR.parent/"trail-build-r1/render"/key/"atlas.png"
        atlas=np.concatenate([a for _,a in read_rows(raw,6*CELL,768)])
        trail=sheets(atlas,key,full_filament=True)
        name=folder+key+"-filament-glow.png"
        measured.append(dict(family=key,upgrade="filament emission 32 to 64 px/tile",bytes=add(name,trail[name])))
        token='["'+key+'"]={size=128'
        if token in ground:
            ground=ground.replace(token,token.replace("128","256"))
            measured.append(dict(family=key,upgrade="terrain light 128 to 256",bytes=add(folder+key+"-ground.png",(PRIOR/"studies"/(key+"-256.png")).read_bytes())))
    add("ground.lua",ground.encode())
    trail=base.read(prefix+"trails.lua").decode()
    assert "width=light and 28 or 56" in trail
    add("trails.lua",trail.replace("width=light and 28 or 56,height=light and 320 or 640","width=56,height=640").replace("scale=light and 1 or .5","scale=.5").encode())
    for key in TITLES:
        for page in (1,2,3,23,24):
            file,pixels=impact_glow(key,page)
            name=key+"/"+file
            measured.append(dict(file=name,upgrade="RGBA8 explosion emission",first_frame=8*page-7,
                                 last_frame=8*page,bytes=add(name,pixels),
                                 prior_premultiplied_rmse=difference(base.read(prefix+name),pixels)))
    # Preserve the color samples, palette and transparency while reclaiming enough
    # deflate space for the same high-precision time windows in every family.
    pages=sorted((e for e in base.infolist() if re.search(r"-impact-\d\d\.png$",e.filename)),
                 key=lambda e:-e.compress_size)
    for entry in pages:
        if budget>=0:break
        name=entry.filename[len(prefix):]
        with Image.open(BytesIO(base.read(entry))) as original:
            candidate=png(original)
            if compressed_cost(base,prefix,name,candidate)>=0:continue
            with Image.open(BytesIO(candidate)) as result:
                assert result.size==original.size and result.convert("RGBA").tobytes()==original.convert("RGBA").tobytes()
        measured.append(dict(file=name,upgrade="lossless PNG repack",bytes=add(name,candidate)))
    assert budget>=0,budget
    return measured


def build(baseline_only=False):
    OUTPUT.mkdir(exist_ok=True)
    original=PRIOR/PRIOR_FILE
    assert sha(original)==SOURCE_SHA
    changes={p.relative_to(PUBLIC).as_posix():p.read_bytes() for p in PUBLIC.rglob("*") if p.is_file()}
    changes["lib/ground_shockwave.lua"]=(HERE/"ground_shockwave.lua").read_bytes()
    target=OUTPUT/FILE
    tmp=target.with_suffix(".pending")
    with ZipFile(original) as base:
        for key in TITLES:
            name=key+"/scar.lua"
            changes[name]=scar_source(base.read(PRIOR_FILE[:-4]+"/"+name).decode(),key).encode()
        changes["thumbnail.png"]=thumbnail(base)
        archive(tmp,base,changes)
        baseline=tmp.stat().st_size
        print("Complete library before quality upgrades:",baseline,flush=True)
        measured=[]
        if not baseline_only:
            measured=upgrades(base,changes,baseline)
            archive(tmp,base,changes)
    tmp.replace(target)
    record=dict(archive=FILE,sha256=sha(target),bytes=target.stat().st_size,limit=MAX_BYTES,
                baseline=baseline,headroom=MAX_BYTES-target.stat().st_size,base_sha256=SOURCE_SHA,
                trail_pngs=24,removed_media=sorted(TURRET_MEDIA),upgrades=measured)
    (OUTPUT/"pack.json").write_text(json.dumps(record,indent=2))
    print(target,record["bytes"],record["headroom"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--baseline-only",action="store_true")
    build(parser.parse_args().baseline_only)
