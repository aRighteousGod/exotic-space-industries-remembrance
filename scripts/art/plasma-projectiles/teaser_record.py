"""Record six uncropped, single-family shots using the public HELIOS pack."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

from night_range import HERE, NAME, PACK_FILE, REPO, TRAIL_OUTPUT, setup
from spectral_motion import TITLES

WORK=REPO/"temp/helios-teaser-v1"
OUTPUT=TRAIL_OUTPUT.parent/"helios-teasers"
TAKE=WORK/"final-take"
NATIVE=TAKE/"ground-player/script-output/teasers"


def digest(file):
    with file.open("rb") as stream:
        return hashlib.file_digest(stream,"sha256").hexdigest()


def capture(hits=False):
    work=TAKE/"isolated" if hits else TAKE
    name="teaser-hits" if hits else "teasers"
    native=work/"ground-player/script-output"/name
    mods=work/"ground-mods"
    mods.mkdir(parents=True,exist_ok=True)
    src=TRAIL_OUTPUT/PACK_FILE
    expected=json.loads((TRAIL_OUTPUT/"pack.json").read_bytes())["sha256"]
    assert digest(src)==expected
    if not (mods/PACK_FILE).exists():os.link(src,mods/PACK_FILE)
    assert digest(mods/PACK_FILE)==expected
    launch=setup(work,publish=False)
    mod=mods/(NAME+"_0.1.0")
    # Only the canonical 1x lineup is needed. All five components use the release dispatcher.
    (mod/"range_size_mode.lua").write_text("return false\n")
    assert (mod/"range_capture_mode.lua").read_text().strip()=="return false"
    shutil.copyfile(HERE/("teaser_hit.lua" if hits else "teaser_capture.lua"),mod/"film.lua")
    if hits:
        path=mod/"data.lua"
        data=path.read_text(encoding="utf8")
        line="    for _,effect in ipairs(fx.impact_effects) do table.insert(impact,effect) end"
        assert data.count(line)==1
        path.write_text(data.replace(line,"    -- Isolate the four victims' registered hit animations."),encoding="utf8")
    ctl=mod/"control.lua"
    body=ctl.read_text(encoding="utf8")
    marker="script.on_event(defines.events.on_tick,function(event)\n"
    assert body.count(marker)==1
    params="families,surface,fire,origin,samples" if hits else "families,surface,fire,x_of,origin,samples"
    ctl.write_text(body.replace(marker,'local film=require("film")('+params+')\n'+marker+'    film(event.tick)\n'),encoding="utf8")
    fingerprints={"pack_sha256":expected,"camera_sha256":digest(mod/"film.lua"),
                  "range_data_sha256":digest(mod/"data.lua"),"controller_sha256":digest(ctl)}
    inputs=work/"inputs.json"
    if inputs.is_file() and json.loads(inputs.read_bytes())!=fingerprints and native.exists():
        raise ValueError("Use a fresh capture directory for different source inputs")
    inputs.write_text(json.dumps(fingerprints,indent=2))
    def ready(key):
        file=native/key/"take.json"
        if not file.exists():return False
        take=json.loads(file.read_bytes())
        if hits:return take["hits"]==[1]*4 and len(take["layers"])==16 and len(take["frames"])==47
        assert take["hits"]==[1]*4 and take["pack"]=="1.0.0"
        return len(list(file.parent.glob("*.png")))==len(take["frames"])>150
    if all(ready(k) for k in TITLES):return
    opts=subprocess.STARTUPINFO()
    opts.dwFlags|=subprocess.STARTF_USESHOWWINDOW
    opts.wShowWindow=subprocess.SW_HIDE
    with (work/"capture.log").open("wb") as log:
        proc=subprocess.Popen(launch+["--disable-audio"],cwd=work,stdout=log,stderr=subprocess.STDOUT,
            startupinfo=opts,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"))
        try:
            deadline=time.monotonic()+1500
            seen=set()
            while time.monotonic()<deadline:
                for key in TITLES:
                    if key not in seen and ready(key):
                        seen.add(key)
                        print("Native take complete:",key,flush=True)
                if len(seen)==6:return
                logfile=work/"ground-player/factorio-current.log"
                tail=logfile.read_text(encoding="utf8",errors="replace")[-2400:] if logfile.exists() else ""
                if proc.poll() is not None or any(s in tail for s in ("non-recoverable error","Error MainLoop.cpp","Failed to load mods","Failed to load scenario")):
                    raise RuntimeError(tail)
                time.sleep(1)
            raise TimeoutError("Capture did not finish")
        finally:
            if proc.poll() is None:proc.terminate()
            proc.wait(timeout=20)


if __name__=="__main__":
    capture("--hits" in sys.argv)
