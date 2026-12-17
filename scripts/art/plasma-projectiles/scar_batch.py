"""Resume the sorted glass batch; CPU packing can overlap the next GPU render."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from batch import HERE,REPO,blender_job
from scar_maps import FAMILIES,make
from scar_registration import register
from scar_publish import dump,gallery,movies,pack,review_poses,settings

BLENDER="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe"


def await_native(destination):
    while not (destination/"complete.json").exists():
        if (destination/"error.json").is_file():
            raise RuntimeError((destination/"error.json").read_text())
        time.sleep(2)


def cycles(root,family,pilot,frames=None):
    name="pilot-renders" if pilot else "render"
    folder=root/name/family
    folder.mkdir(parents=True,exist_ok=True)
    args=[BLENDER,"--background","--factory-startup","--disable-autoexec",str(REPO/"factorioRenderingPreset_v4.blend"),
          "--threads","8","--python-exit-code","1","--python",str(HERE/"scar_cycles.py"),
          "--",str(root),"--family",family,"--quality","final"]
    if pilot: args.append("--pilot")
    if frames: args+=["--frames",*map(str,frames)]
    blender_job(args,folder/"cycles.log",dict(os.environ,OPTIX_CACHE_PATH=str(root/"optix-cache")))


def publish(root,family):
    folder=root/"final"/family
    if (folder/"qa.json").exists(): return
    q=pack(root,family)
    settings(folder,q)
    q["preview"]=movies(root,q)
    dump(folder/"qa.json",q)
    print(family,"sheets and films verified",flush=True)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("root",type=Path);p.add_argument("--pilot",action="store_true")
    p.add_argument("--native",type=Path,help="Existing ID-matched floor-collision capture")
    p.add_argument("--blast",type=Path,default=Path("D:/ESIR/plasma-turret-27t-64px/native"))
    p.add_argument("--quill",type=Path,help="Retained Quill dialogue directory")
    p.add_argument("--family",choices=FAMILIES,action="append")
    p.add_argument("--frames",type=int,nargs="+")
    args=p.parse_args();root=args.root.resolve()
    root.mkdir(parents=True,exist_ok=True)
    families=args.family or FAMILIES
    captured=(args.native or root/("pilot" if args.pilot else "native")).resolve()
    await_native(captured)
    quill=(args.quill or root/"quill").resolve()
    dump(root/"inputs.json",{"native":str(captured),"quill":str(quill),"blast_native":str(args.blast.resolve())})
    def maps(f):
        folder=root/("pilot-maps" if args.pilot else "maps")/f
        if not args.pilot and not (root/"registration"/(f+".json")).is_file():
            register(root,args.blast,captured,f)
        if (folder/"maps.json").is_file():
            if not args.pilot and not json.loads((folder/"maps.json").read_text()).get("registered_to_blast"):
                raise RuntimeError(f"Unregistered maps at {folder}; choose a fresh destination for this take")
        else:
            make(root,f,args.pilot,captured)
    with ThreadPoolExecutor(2) as preparation, ThreadPoolExecutor(1) as exporter:
        ready={f:preparation.submit(maps,f) for f in families}
        exported=[]
        if not args.pilot and not args.frames and len(families)>1:
            for f in families:
                ready[f].result()
                cycles(root,f,False,[36,39,65,115,120])
                review_poses(root,f)
                print(f,"full-size review poses ready",flush=True)
        for f in families:
            ready[f].result()
            cycles(root,f,args.pilot,args.frames)
            print(f,"Cycles complete",flush=True)
            if not args.pilot and not args.frames:
                exported.append(exporter.submit(publish,root,f))
        for future in exported: future.result()
    if not args.pilot and all((root/"final"/f/"qa.json").exists() for f in FAMILIES):
        gallery(root)
