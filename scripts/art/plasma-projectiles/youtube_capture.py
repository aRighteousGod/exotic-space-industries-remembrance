"""Capture the seven director's takes for the HELIOS widescreen showcase."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import time

from night_range import HERE,NAME,PACK_FILE,REPO,TRAIL_OUTPUT,setup,junction
from spectral_motion import TITLES
from teaser_record import digest

PROFILE=os.environ.get("HELIOS_FILM_PROFILE","1080p24")
if PROFILE not in ("1080p24","4k60","hq64"):
    raise ValueError(f"Unknown HELIOS film profile: {PROFILE}")
UHD=PROFILE!="1080p24"
HQ=PROFILE=="hq64"
FAMILY=os.environ.get("HELIOS_FILM_FAMILY","")
WORK=REPO/"temp"/("helios-4k60-r1" if UHD else "helios-scar-fix-r1")/"formation"
MEDIA=Path("D:/ESIR/renders")/("helios-youtube-4k60-r1" if UHD else "helios-youtube-scar-r1")
TAKES=MEDIA/"script-output/showcase"
OUT=TRAIL_OUTPUT.parent/"helios-showcase"
if UHD:OUT=OUT/"4k60"
if HQ:
    from youtube_masters import ART,HOME
    if FAMILY and FAMILY not in TITLES:raise ValueError(FAMILY)
    MEDIA=HOME
    WORK=REPO/"temp/helios-4k60-r1/hq"/(FAMILY or "edit")
    RUN=MEDIA/"passes"/FAMILY if FAMILY else MEDIA
    TAKES=RUN/"script-output/showcase"
else:RUN=MEDIA
LINK="https://mods.factorio.com/mod/helios-plasma-effects"


def capture():
    mods=WORK/"ground-mods"
    mods.mkdir(parents=True,exist_ok=True)
    RUN.mkdir(parents=True,exist_ok=True)
    pack=TRAIL_OUTPUT/PACK_FILE
    if not (mods/PACK_FILE).exists():os.link(pack,mods/PACK_FILE)
    assert digest(mods/PACK_FILE)==json.loads((TRAIL_OUTPUT/"pack.json").read_bytes())["sha256"]
    launch=setup(WORK,publish=False)
    cfg=WORK/"ground-player-config.ini"
    lines=cfg.read_text().splitlines()
    cfg.write_text("\n".join("write-data="+RUN.as_posix() if l.startswith("write-data=") else l for l in lines)+"\n")
    mod=mods/(NAME+"_0.1.0")
    (mod/"range_size_mode.lua").write_text("return false\n")
    assert (mod/"range_capture_mode.lua").read_text().strip()=="return false"
    camera=mod/"youtube_camera.lua"
    shutil.copyfile(HERE/"youtube_camera.lua",camera)
    (mod/"film_uhd.lua").write_text("return "+("true" if UHD else "false")+"\n")
    (mod/"film_family.lua").write_text("return "+(json.dumps(FAMILY) if HQ else "false")+"\n")
    if HQ:
        assert FAMILY and (ART/FAMILY/"film-masters.json").is_file()
        master_link=mod/"film-masters"
        if not master_link.exists():junction(master_link,ART/FAMILY)
        assert master_link.samefile(ART/FAMILY)
        shutil.copyfile(HERE/"youtube_masters.lua",mod/"data-final-fixes.lua")
    # The private camera starts six identically aimed guns together for the closing shot.
    data=mod/"data.lua"
    source=data.read_text(encoding="utf8")
    assert source.count("rotation_speed=.0025,")==1
    source=source.replace("rotation_speed=.0025,","rotation_speed=.5,")
    if UHD:
        # A slower private range projectile gives the follow shot real motion on each 60 Hz tick.
        assert source.count("acceleration=.13,")==1
        source=source.replace("acceleration=.13,","acceleration=.0098,")
    data.write_text(source,encoding="utf8")
    control=mod/"control.lua"
    body=control.read_text(encoding="utf8")
    if HQ:
        position="local pos={x=x_of(i)+spec[2],y=impact_y+spec[3]}"
        assert body.count(position)==1
        body=body.replace(position,"local aim=origin(i)\n        local pos={x=aim.x+spec[2],y=aim.y+spec[3]}")
        bucket="local lane=storage.lanes[math.floor(target.position.x/34+4)]"
        assert body.count(bucket)==1
        body=body.replace(bucket,"local lane=storage.lanes[storage.showcase_aim and index or math.floor(target.position.x/34+4)]")
    for a,b in (
        ("width=256,height=128","width=256,height=256"),
        ("local function origin(i) return {x=x_of(i),y=impact_y} end",
         "local function origin(i) return storage.showcase_aim or {x=x_of(i),y=impact_y} end"),
        ("script.on_event(defines.events.on_tick,function(event)\n",
         'local movie=require("youtube_camera")(families,surface,fire,fire_all,origin)\nscript.on_event(defines.events.on_tick,function(event)\n    movie(event.tick)\n'),
    ):
        assert body.count(a)==1
        body=body.replace(a,b)
    control.write_text(body,encoding="utf8")
    inputs={"pack":digest(pack),"camera":digest(camera),"control":digest(control),"prototypes":digest(mod/"data.lua"),
            "profile":PROFILE}
    if HQ:
        inputs.update(family=FAMILY,masters=digest(ART/FAMILY/"film-masters.json"),overrides=digest(mod/"data-final-fixes.lua"))
    fingerprint=RUN/"inputs.json"
    if fingerprint.exists() and json.loads(fingerprint.read_bytes())!=inputs and TAKES.exists():
        raise ValueError("Existing capture uses different inputs")
    fingerprint.write_text(json.dumps(inputs,indent=2))
    keys=([FAMILY] if HQ else list(TITLES))+["volley"]
    def complete(key):
        file=TAKES/key/"take.json"
        if not file.exists():return False
        take=json.loads(file.read_bytes())
        return (take["settled"] and len(take["rows"])>140 and
                all((TAKES/r["file"]).is_file() for r in take["rows"]))
    if all(complete(k) for k in keys):return
    opts=subprocess.STARTUPINFO()
    opts.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    opts.wShowWindow=subprocess.SW_HIDE
    with (WORK/"capture.log").open("wb") as log:
        started=time.time_ns()
        proc=subprocess.Popen(launch+["--disable-audio"],cwd=WORK,stdout=log,stderr=subprocess.STDOUT,
            startupinfo=opts,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        try:
            end=time.monotonic()+(7200 if UHD else 2000)
            done=set()
            while time.monotonic()<end:
                for key in keys:
                    if key not in done and complete(key):
                        done.add(key)
                        print("Captured",key,flush=True)
                if len(done)==len(keys):return
                logfile=RUN/"factorio-current.log"
                tail=(logfile.read_text(encoding="utf8",errors="replace")[-3000:]
                      if logfile.exists() and logfile.stat().st_mtime_ns>=started else "")
                if proc.poll() is not None or any(s in tail for s in ("non-recoverable error","Error MainLoop.cpp","Failed to load mods","Failed to load scenario")):
                    raise RuntimeError(tail)
                time.sleep(1)
            raise TimeoutError("Capture incomplete")
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=20)


if __name__=="__main__":
    capture()
