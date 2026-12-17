"""Project the approved NeXus impact cache onto the registered ground plane."""
import argparse
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from PIL import Image, ImageFilter

from scar_registration import channels
from spectral_motion import TITLES
from trail_pack import OUTPUT as PRIOR, FILE as PRIOR_FILE, NAME

OUTPUT = PRIOR.parent / "ground-final"
VERSION = "0.1.2"
FILE = f"{NAME}_{VERSION}.zip"
NATIVE = Path("D:/ESIR/plasma-turret-27t-64px/native")
SCARS = Path("D:/ESIR/plasma-scar-settling/registered/registration")
PRIOR_SHA = "3462130df00152c8b8191ccd1f6617c6e1381b6afdee7271951f19a470d97138"
SPAN = 27.5
MASTER = 704
KEYS = tuple(TITLES)
# Display hues from the revised Quill study. Gain is controlled independently.
HUES = [
    ("fffbc8","f9e13c","827015"), ("faedff","b764ea","4b284c"),
    ("ffd49a","e68124","763b16"), ("ffe5d3","f14d2c","651e24"),
    ("d9f8ff","386fe7","1c306d"), ("ddffe6","48ce69","29632b"),
]


def sha(p):
    with p.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def mask(family, studies):
    src = NATIVE / (family+"-impact")
    ids = np.load(src/"ids.npy")
    registered = json.loads((SCARS/(family+".json")).read_text())
    assert registered["row_match_p99_tiles"] < .015 and len(ids)==393216
    h,_,_,_,l,_ = channels(ids)
    core = .025 if family=="eclipse-engine" else .15
    cloud = np.zeros((MASTER, MASTER), dtype="float64")
    sources = {}
    for tick in (60,72,96,110):
        path=src/f"{tick:03}.npy"
        data=np.load(path)
        order=np.arange(len(ids)) if len(data)==len(ids) else np.flatnonzero(l>=core)
        assert len(data)==len(order), (family,tick)
        # Exclude the common shell and ignition bulb. Preserve native lobes and gaps.
        keep=(l[order]>=core)&(l[order]<.74)
        if family=="viridian-thorn":
            keep &= (h[order]<.43)  # Three adjacent sails share one luminous root.
        d=data[keep].astype("float32")
        x,y,z,r=d[:,:4].T
        weight=r*r*(d[:,4:7]@np.array([.2126,.7152,.0722]))/(1+.09*np.abs(z))
        if family=="cobalt-undertow":
            weight*=np.clip((np.hypot(x,y)-3)/2.5,0,1)*np.clip((3-y)/2,.07,1)
        elif family=="shear-star":
            weight*=np.clip((np.hypot(x,y)-1.5)/1.6,0,1)
        plane=np.histogram2d(-y,x,bins=MASTER,range=[[-SPAN/2,SPAN/2]]*2,weights=weight)[0]
        cloud+=plane/max(np.percentile(plane[plane>0],92),1.e-9)
        sources[path.name]=sha(path)
    raw=Image.fromarray(np.uint8(255*np.clip(cloud/np.percentile(cloud[cloud>0],98.7),0,1)))
    tight=np.asarray(raw.filter(ImageFilter.GaussianBlur(4)),dtype=float)
    broad=np.asarray(raw.filter(ImageFilter.GaussianBlur(16)),dtype=float)
    field=.77*tight+.23*broad
    field=np.clip(field/max(1,np.percentile(field[field>1],99.6)),0,1)**.76
    Y,X=np.mgrid[:MASTER,:MASTER]
    x=(X+.5-MASTER/2)*SPAN/MASTER
    y=(Y+.5-MASTER/2)*SPAN/MASTER
    angle=np.arctan2(y,x)
    # Contact patches are ordered by angle, sampled on the actual light ridges.
    count={"captive-sun":9,"eclipse-engine":9,"shear-star":6,"fractured-helios":3,
           "cobalt-undertow":10,"viridian-thorn":7}[family]
    valid=field*(np.hypot(x,y)>1.65)
    used=valid.copy()
    peaks=[]
    for _ in range(count):
        iy,ix=np.unravel_index(used.argmax(),used.shape)
        px,py=x[iy,ix],y[iy,ix]
        peaks.append((round(float(px),3),round(float(py),3)))
        distance=np.hypot(x-px,y-py)
        if family in ("fractured-helios","shear-star"):
            diff=np.arccos(np.clip(np.cos(angle-angle[iy,ix]),-1,1))
            used*=np.clip(diff/(2*np.pi/count*.75),0,1)**6
        used*=np.clip(distance/3.3,0,1)**5
    peaks.sort(key=lambda p:np.arctan2(p[1],p[0]))
    master=Image.fromarray(np.uint8(np.rint(255*field)))
    for side in (128,256):
        channel=master.resize((side,side),Image.Resampling.LANCZOS)
        # Match Wube's light textures, including identical intensity and coverage.
        Image.merge("LA",(channel,channel)).save(studies/f"{family}-{side}.png",optimize=True)
    return dict(anchors=peaks,sources=sources,quality="final",pivot=[0,0],span=SPAN)


def build(small=()):
    prior=PRIOR/PRIOR_FILE
    assert sha(prior)==PRIOR_SHA
    studies=OUTPUT/"studies"
    studies.mkdir(parents=True,exist_ok=True)
    proof=json.loads((NATIVE/"complete.json").read_text())
    assert proof["native_per_impact"]==393216 and proof["frames"]==192
    optics=json.loads((NATIVE.parent/"optics/cycles.json").read_text())
    assert optics["quality"]["profile"]=="final"
    files={}
    rows={}
    lua=["-- Generated from the registered ground-plane NeXus cache.","return {"]
    for i,key in enumerate(KEYS):
        row=mask(key,studies)
        size=128 if key in small else 256
        files[f"{key}/{key}-ground.png"]=(studies/f"{key}-{size}.png").read_bytes()
        def rgb(color):
            return "{"+",".join(f"{int(color[c:c+2],16)/255:.4f}" for c in (0,2,4))+"}"
        points=",".join("{"+f"{x},{y}"+"}" for x,y in row["anchors"])
        lua.append(f'  ["{key}"]={{size={size},span={SPAN},hot={rgb(HUES[i][0])},hue={rgb(HUES[i][1])},cold={rgb(HUES[i][2])},anchors={{{points}}}}},')
        rows[key]=dict(row,size=size)
    files["ground.lua"]=("\n".join(lua+["}",""])).encode()
    archive=OUTPUT/FILE
    tmp=archive.with_suffix(".pending")
    with ZipFile(prior) as base, ZipFile(tmp,"w") as target:
        def put(path,data):
            info=ZipInfo(archive.stem+"/"+path,date_time=base.infolist()[0].date_time)
            target.writestr(info,data,compress_type=ZIP_DEFLATED,compresslevel=6)
        for entry in base.infolist():
            path=entry.filename.split("/",1)[1]
            data=base.read(entry)
            if path=="info.json":
                meta=json.loads(data)
                meta.update(version=VERSION,description=meta["description"]+" Includes six shaped terrain lights.")
                data=json.dumps(meta,indent=2).encode()
            put(path,data)
        for path,data in files.items():
            put(path,data)
    with ZipFile(tmp) as target,ZipFile(prior) as base:
        assert target.testzip() is None and len(target.infolist())==len(base.infolist())+len(files)
        for old in base.infolist():
            name=old.filename.split("/",1)[1]
            if name!="info.json":
                assert base.read(old)==target.read(archive.stem+"/"+name)
    assert tmp.stat().st_size<250_000_000
    tmp.replace(archive)
    receipt=dict(archive=FILE,bytes=archive.stat().st_size,sha256=sha(archive),base_sha256=PRIOR_SHA,
                 trail_pngs=24,families=rows,quality="final")
    (OUTPUT/"pack.json").write_text(json.dumps(receipt,indent=2))
    print(archive,receipt["bytes"],flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--small",action="append",choices=KEYS,default=[])
    build(parser.parse_args().small)
