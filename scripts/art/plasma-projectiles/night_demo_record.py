"""Capture one synchronized volley from the installed six-lane midnight range."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from night_range import ENGINE,HERE,NAME,ROOT,PACK_FILE,TRAIL_OUTPUT,link_range_media
from spectral_motion import TITLES

GALLERY=Path("D:/ESIR/plasma-scar-settling/registered/final/webp")


def capture(work):
    work.mkdir(parents=True,exist_ok=False)
    mods=work/"mods"
    mods.mkdir()
    prod=ROOT/"ground-mods"
    with (prod/PACK_FILE).open("rb") as stream:
        pack_sha=hashlib.file_digest(stream,"sha256").hexdigest()
    assert pack_sha==json.loads((TRAIL_OUTPUT/"pack.json").read_text())["sha256"]
    os.link(prod/PACK_FILE,mods/PACK_FILE)
    shutil.copyfile(prod/"mod-list.json",mods/"mod-list.json")
    link_range_media(mods)
    mod=mods/(NAME+"_0.1.0")
    shutil.copytree(prod/mod.name,mod)
    if (mod/"range_capture_mode.lua").exists():
        (mod/"range_capture_mode.lua").write_text("return true\n")
    shutil.copyfile(HERE/"night_demo_capture.lua",mod/"film.lua")
    heroes=[]
    for key in TITLES:
        maps=GALLERY.parents[1]/"maps"/key/"maps.json"
        x,y=json.loads(maps.read_text())["frames"][120]["hero_xy"]
        heroes.append("{"+str(x)+","+str(y)+"}")
    ctl=mod/"control.lua"
    source=ctl.read_text("utf8")
    marker="script.on_event(defines.events.on_tick,function(event)\n"
    assert source.count(marker)==1
    hook='local film=require("film")(families,surface,fire_all,x_of,origin,{'+",".join(heroes)+"})\n"
    ctl.write_text(source.replace(marker,hook+marker+"    film(event.tick)\n"),encoding="utf8")
    write=work/"write"
    write.mkdir()
    config=work/"config.ini"
    config.write_text(f"[path]\nread-data={(ENGINE.parents[2]/'data').as_posix()}\nwrite-data={write.as_posix()}\n"+
        "[graphics]\nfull-screen=false\ngraphics-quality=high\ntexture-compression-level=high-quality\nvideo-memory-usage=high\n"+
        "[sound]\nmaster-volume=0\n",encoding="utf8")
    (work/"inputs.json").write_text(json.dumps({"pack":pack_sha,"controls":hashlib.sha256(source.encode()).hexdigest(),
        "range_prototypes":hashlib.sha256((mod/"data.lua").read_bytes()).hexdigest(),
        "families":list(TITLES),"camera":hashlib.sha256((mod/"film.lua").read_bytes()).hexdigest()},indent=2))
    args=[str(ENGINE),"--config",str(config),"--mod-directory",str(mods),"--disable-migration-window",
          "--load-scenario",NAME+"/night-range","--window-size","1100x720"]
    startup=subprocess.STARTUPINFO()
    startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow=subprocess.SW_HIDE
    with (work/"console.txt").open("wb") as log:
        proc=subprocess.Popen(args,cwd=work,stdout=log,stderr=subprocess.STDOUT,startupinfo=startup,
                              env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        print(f"Capturing in private Factorio process {proc.pid}",flush=True)
        out=write/"script-output/demos"
        try:
            start=time.monotonic()
            while time.monotonic()-start<900:
                if (out/"frames.json").exists():
                    record=json.loads((out/"frames.json").read_text())
                    expected=len(record["rows"])*2
                    if all(len(list((out/f).glob("*.png")))==expected for f in TITLES):
                        print(expected//2,"native pairs per family, flight ticks:",record["flight_ticks"],flush=True)
                        return
                if proc.poll() is not None:raise RuntimeError(f"Factorio exited {proc.returncode}")
                current=write/"factorio-current.log"
                if current.exists():
                    tail=current.read_text(encoding="utf8",errors="replace")[-4800:]
                    if any(t in tail for t in ("Failed to load mods","non-recoverable error","Failed to load scenario")):
                        raise RuntimeError(tail)
                time.sleep(1)
            raise TimeoutError("The native frame sequence did not complete")
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=20)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    capture(parser.parse_args().work.resolve())
