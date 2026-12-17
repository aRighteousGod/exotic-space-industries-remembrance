"""Capture the floor, layer-isolation and resolution comparisons in one native session."""
import argparse
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from night_range import ENGINE,HERE,NAME,PACK,TRAIL_OUTPUT,cmd,setup
from spectral_motion import TITLES


def capture(root):
    root.mkdir(parents=True,exist_ok=False)
    setup(root,capture_mode=True)
    mod=root/"ground-mods"/(NAME+"_0.1.0")
    shutil.copyfile(HERE/"ground_review.lua",mod/"ground_review.lua")
    for key in TITLES:
        for side in (128,256):
            file=f"{key}-{side}.png"
            shutil.copyfile(TRAIL_OUTPUT.parent/"ground-final/studies"/file,mod/file)
            with (mod/"data.lua").open("a") as stream:
                stream.write(f'\ndata:extend({{{{type="sprite", name="range-ground-{key}-study-{side}", flags={{"light"}}, size={side}, filename="__{NAME}__/{file}"}}}})\n')
    path=mod/"control.lua"
    marker="script.on_event(defines.events.on_tick,function(event)\n"
    body=path.read_text("utf8")
    assert body.count(marker)==1
    hook='local ground_review=require("ground_review")(families,surface,fire,fire_all,origin,set_floor,restore,ground)\n'
    path.write_text(body.replace(marker,hook+marker+'    if not script.test_arg then ground_review(event.tick) end\n'),encoding="utf8")
    launch=cmd(root,["--disable-audio","--disable-migration-window","--load-scenario",NAME+"/night-range","--window-size","960x680"])
    si=subprocess.STARTUPINFO()
    si.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow=subprocess.SW_HIDE
    out=root/"ground-player/script-output/ground-review"
    with (root/"capture.log").open("wb") as log:
        proc=subprocess.Popen(launch,stdout=log,stderr=subprocess.STDOUT,startupinfo=si,cwd=root,
            env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        try:
            until=time.monotonic()+750
            while time.monotonic()<until:
                if (out/"done.json").exists():
                    record=json.loads((out/"done.json").read_text())
                    assert len(record["takes"])==11
                    print(out,len(list(out.rglob("*.png"))),"captures",flush=True)
                    return
                if proc.poll() is not None: raise RuntimeError(proc.returncode)
                file=root/"ground-player/factorio-current.log"
                if file.exists():
                    tail=file.read_text(errors="replace")[-4000:]
                    if any(v in tail for v in ("Failed to load mods","non-recoverable error","Failed to load scenario","Error MainLoop.cpp")): raise RuntimeError(tail)
                time.sleep(1)
            raise TimeoutError(str(out))
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=20)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("work",type=Path)
    capture(parser.parse_args().work.resolve())
