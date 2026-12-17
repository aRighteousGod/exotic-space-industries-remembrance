"""Build and launch an isolated, playable six-lane Factorio comparison range."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image

from batch import HERE, REPO
from hit_glow import layers as write_shot_layers, place
from hit_motion import FAMILIES
from hit_test import area_source
from scar_publish import settings as write_scar_settings
from spectral_motion import IMPACTS, TITLES
from library_pack import FILE as PACK_FILE, OUTPUT as TRAIL_OUTPUT, VERSION as PACK_VERSION, PACK
sys.path.insert(0,str(REPO/"scripts"))
from esir_qc_storage import junction

NAME = "esir-plasma-range"
RANGE_HOME = Path("D:/ESIR/plasma-night-range")
ROOT = RANGE_HOME/Path(PACK_FILE).stem
ESIR_ART=("exotic-space-industries-remembrance-graphics-1","exotic-space-industries-remembrance-graphics-2")
HITS = Path("D:/ESIR/plasma-target-hits")
SCARS = Path("D:/ESIR/plasma-scar-settling/registered/final")
PROFILE = json.loads((REPO/".codex/esir/factorio-development.json").read_text())
ENGINE = REPO/PROFILE["engine_path"]


def mod_dir(root):
    return root/"mods"/(NAME+"_0.1.0")


def reduce_page(pair):
    src,dest = pair
    if dest.exists() and dest.stat().st_mtime_ns>=src.stat().st_mtime_ns:
        return
    tmp=dest.with_suffix(".pending.png")
    with Image.open(src) as im:
        w,h=im.size
        assert (w,h)==(7040,3520)
        # Each tile has transparent edge padding. BOX averages premultiplied
        # color/coverage inside each 2x2 square without sampling adjacent cells.
        result=im.convert("RGBA").resize((w//2,h//2),Image.Resampling.BOX)
        result.save(tmp,compress_level=1)
    tmp.replace(dest)


def media(root):
    mod=mod_dir(root)
    pages=[]
    for f in FAMILIES:
        target=mod/f
        target.mkdir(parents=True,exist_ok=True)
        source=HITS/f
        layers=json.loads((source/"emission.json").read_text())
        hits=json.loads((source/"hit.json").read_text())["layers"]
        scar=json.loads((SCARS/f/"qa.json").read_text())
        assert scar["frame_size"]==[1760,1760] and scar["frames"]==120
        for name in (layers["flight"]["source"],layers["flight"]["file"],*(r["file"] for r in hits.values())):
            place(source/name,target/name)
        place(SCARS/f/scar["cold_file"],target/scar["cold_file"])
        for page in layers["explosion"]:
            for k in ("source","file"):
                pages.append((source/page[k],target/page[k]))
        for name in scar["pages"]["glass"]+scar["pages"]["glow"]:
            pages.append((SCARS/f/name,target/name))
        write_shot_layers(target,f,layers["flight"])
        write_scar_settings(target,scar)
    assert len(pages)==468
    with ThreadPoolExecutor(3) as pool:
        for i,_ in enumerate(pool.map(reduce_page,pages),1):
            if i%39==0:print(f"Prepared {i}/{len(pages)} atlas pages",flush=True)
    print("Night range media ready",flush=True)


def cmd(root,action,testing=False):
    config="ground-test-config.ini" if testing else "ground-player-config.ini"
    return [str(ENGINE),"--config",str(root/config),"--mod-directory",str(root/"ground-mods"),*action]


def link_range_media(mods):
    """Expose the actual ESIR packs to the range and its private recording profiles."""
    enabled={m["name"] for m in json.loads((mods/"mod-list.json").read_text())["mods"] if m["enabled"]}
    for name in ESIR_ART:
        if name not in enabled:continue
        source=REPO/name
        link=mods/name
        if not link.exists():junction(link,source)
        if not link.samefile(source):raise ValueError(f"Range media resolves to another directory: {link}")


def install_selected_pack(mods):
    archive=mods/PACK_FILE
    proof=json.loads((TRAIL_OUTPUT/"pack.json").read_text())
    assert proof["archive"]==PACK_FILE and proof["trail_pngs"]==24
    expected=proof["sha256"]
    if archive.exists():
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()==expected:
                return
    source=TRAIL_OUTPUT/PACK_FILE
    with tempfile.NamedTemporaryFile(dir=mods,suffix=".pending",delete=False) as temp:
        pending=Path(temp.name)
    try:
        shutil.copyfile(source,pending)
        with pending.open("rb") as stream:
            if hashlib.file_digest(stream,"sha256").hexdigest()!=expected:
                raise ValueError(f"Trail asset pack failed its published SHA-256 check: {source}")
        pending.replace(archive)
    finally:
        pending.unlink(missing_ok=True)


def verify_handoffs(root,captures=None):
    """Measure translation of the glass using the consecutive native frames at zoom 1."""
    captures=captures or root/"ground-player/script-output/range-review/handoff"
    rows={}
    offsets=np.arange(-64,65)
    for family in FAMILIES:
        images=[]
        for phase in ("ground",*(f"tick-{t}" for t in range(479,484))):
            with Image.open(captures/f"{family}-{phase}.png") as image:
                assert image.size==(960,960)
                images.append(np.asarray(image.convert("RGB"),dtype=np.float32))
        # Remove the fixed terrain and exclude the targets, health bars and moving biters.
        # The remaining signal is the glass itself. One tile at this zoom is 32 px.
        y,x=np.ogrid[:960,:960]
        visible=(x-480)**2+(y-480)**2 < (13.6*32)**2
        for tx,ty in ((-9,3),(8,-6),(-4,-8),(9,5)):
            visible &= (abs(x-480-32*tx)>88)|(abs(y-480-32*ty+35)>100)
        signals=[np.log1p(np.linalg.norm(frame-images[0],axis=2))*visible for frame in images[1:]]
        hot,cold=signals[0],signals[-1]
        # Compare every presented frame. Matching endpoints alone misses a one-tick double draw.
        energy=[float(np.linalg.norm(signal)) for signal in signals]
        assert min(energy)>.97*min(energy[0],energy[-1]) and max(energy)<1.03*max(energy[0],energy[-1]),(family,energy)
        norm=np.linalg.norm(hot)*np.linalg.norm(cold)
        assert norm>0,family
        corr=np.fft.irfft2(np.fft.rfft2(cold)*np.fft.rfft2(hot).conj(),s=hot.shape,axes=(0,1))/norm
        window=corr[np.ix_(offsets,offsets)]
        iy,ix=np.unravel_index(np.argmax(window),window.shape)
        dx,dy=int(offsets[ix]),int(offsets[iy])
        rows[family]={"dx_px":dx,"dy_px":dy,"correlation":round(float(window[iy,ix]),4),
                      "relative_strength":[round(v/energy[-1],4) for v in energy]}
        assert dx==dy==0 and window[iy,ix]>.8,(family,rows[family])
    receipt=captures/"registration.json"
    receipt.write_text(json.dumps({"checked_ticks":list(range(479,484)),"pixels_per_tile":32,"families":rows},indent=2))
    print(receipt.read_text())


def setup(root,witness=False,capture_mode=False,publish=True):
    mods=root/"ground-mods"
    mod=mods/(NAME+"_0.1.0")
    mod.mkdir(parents=True,exist_ok=True)
    install_selected_pack(mods)
    (mod/"info.json").write_text(json.dumps(dict(name=NAME,title="ESIR Plasma Night Range",version="0.1.0",
        factorio_version="2.1",author="ESIR",dependencies=["base >= 2.1.25",PACK+" = "+PACK_VERSION,*ESIR_ART])))
    (mods/"mod-list.json").write_text(json.dumps({"mods":[{"name":k,"enabled":k in ("base",PACK,NAME,*ESIR_ART)}
        for k in ("base","elevated-rails","quality","space-age",PACK,NAME,*ESIR_ART)]}))
    link_range_media(mods)
    for config,folder in (("ground-test-config.ini","ground-native-test"),("ground-player-config.ini","ground-player")):
        (root/folder).mkdir(exist_ok=True)
        if not (root/config).exists():
            (root/config).write_text("[path]\nread-data="+(ENGINE.parents[2]/"data").as_posix()+
                "\nwrite-data="+(root/folder).as_posix()+"\n[graphics]\nfull-screen=false\ntexture-compression-level=high-quality\n"+
                "video-memory-usage=high\ngraphics-quality=high\n")
    (mod/"area.lua").write_text(area_source())
    (mod/"range_capture_mode.lua").write_text("return "+("true" if capture_mode else "false")+"\n")
    (mod/"range_size_mode.lua").write_text("return "+("true" if PACK=="helios-plasma-effects" and not capture_mode else "false")+"\n")
    rows=[f'    {{key="{f}", name="{TITLES[f]}", impact="{IMPACTS[f]}"}},' for f in FAMILIES]
    (mod/"families.lua").write_text("return {\n"+"\n".join(rows)+"\n}\n")
    for src,dst in (("night_data.lua","data.lua"),("night_control.lua","control.lua"),("night_layout.lua","night_layout.lua"),
                    ("ground_data.lua","ground_data.lua"),("ground_motion.lua","ground_motion.lua"),
                    ("ground_shockwave.lua","ground_shockwave.lua")):
        shutil.copyfile(HERE/src,mod/dst)
    for entry in ("night-range","night-range-review"):
        scenario=mod/"scenarios"/entry
        scenario.mkdir(parents=True,exist_ok=True)
        (scenario/"control.lua").write_text("-- The private range mod owns the controls and surface.\n")
        (scenario/"description.json").write_text(json.dumps({"order":"a","multiplayer-compatible":True}))
    launch=cmd(root,["--disable-migration-window","--load-scenario",NAME+"/night-range","--window-size","1600x900"])
    args=subprocess.list2cmdline(launch)
    (root/"Open Plasma Night Range.cmd").write_text(
        '@echo off\nsetlocal\nset "SteamAppId=427520"\nset "SteamGameId=427520"\nstart "" '+args+"\n",encoding="utf8")
    if publish and root==ROOT:
        shutil.copyfile(root/"Open Plasma Night Range.cmd",RANGE_HOME/"Open Plasma Night Range.cmd")
    if witness: launch[launch.index(NAME+"/night-range")]=NAME+"/night-range-review"
    return launch


def test_range(root):
    # Only the test profile adds markers to observe the transient native lights.
    live=root/"ground-mods"
    testmods=root/"light-test-mods"
    mod=NAME+"_0.1.0"
    shutil.copytree(live/mod,testmods/mod,dirs_exist_ok=True)
    shutil.copyfile(HERE/"night_light_test.lua",testmods/mod/"data-final-fixes.lua")
    shutil.copyfile(live/"mod-list.json",testmods/"mod-list.json")
    link_range_media(testmods)
    source=live/PACK_FILE
    dest=testmods/PACK_FILE
    if not dest.exists() or not dest.samefile(source):
        pending=dest.with_suffix(".pending-link")
        os.link(source,pending)
        pending.replace(dest)
    receipt=root/"ground-native-test/script-output/plasma-range-test.json"
    receipt.unlink(missing_ok=True)
    args=cmd(root,["--disable-audio","--disable-migration-window","--test-scenario",NAME+"/night-range",
                   "--test-ticks","1800","--test-arg","range-acceptance"],testing=True)
    args[args.index("--mod-directory")+1]=str(testmods)
    with (root/"ground-test.log").open("wb") as stream:
        result=subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT,timeout=120)
    if result.returncode or not receipt.is_file():
        raise RuntimeError((root/"ground-test.log").read_text(errors="replace")[-3600:])
    report=json.loads(receipt.read_text())
    assert report["pack"]==PACK_VERSION and len(report["lanes"])==6
    if PACK=="helios-plasma-effects":
        scale_receipt=receipt.with_name("plasma-size-test.json")
        scale_receipt.unlink(missing_ok=True)
        args[args.index("--test-ticks")+1]="3500"
        args[args.index("--test-arg")+1]="scale-acceptance"
        with (root/"scale-test.log").open("wb") as stream:
            result=subprocess.run(args,stdout=stream,stderr=subprocess.STDOUT,timeout=120)
        if result.returncode or not scale_receipt.is_file():
            raise RuntimeError((root/"scale-test.log").read_text(errors="replace")[-3600:])
        cases=json.loads(scale_receipt.read_text())
        assert len({(row["family"],row["lane"]) for row in cases})==36
        if root==ROOT:shutil.copyfile(scale_receipt,TRAIL_OUTPUT/"scale-check.json")
    return receipt


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("action",choices=("media","setup","test","open","verify"))
    p.add_argument("--root",type=Path,default=ROOT)
    p.add_argument("--witness",action="store_true",help="Capture one native volley on first entry, then leave manual control available.")
    a=p.parse_args()
    root=a.root.resolve()
    if a.action=="media":
        media(root)
    elif a.action=="verify":
        verify_handoffs(root)
    else:
        launch=setup(root,a.witness,publish=a.action!="test")
        if a.action=="test":
            receipt=test_range(root)
            if root==ROOT:
                shutil.copyfile(receipt,TRAIL_OUTPUT/"night-range.json")
                shutil.copyfile(root/"Open Plasma Night Range.cmd",RANGE_HOME/"Open Plasma Night Range.cmd")
            print(receipt.read_text())
        elif a.action=="open":
            with (root/"ground-launch.log").open("w") as stream:
                proc=subprocess.Popen(launch,stdout=stream,stderr=subprocess.STDOUT,cwd=root,
                                      env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"),
                                      creationflags=subprocess.CREATE_NO_WINDOW if os.name=="nt" else 0)
            print("Launched native window, PID",proc.pid)
