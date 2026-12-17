"""Build the standalone timer experiment from the exact optimized pack."""
import json
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED, ZipInfo

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from night_range import ENGINE,REPO
from library_pack import OUTPUT as RELEASE_OUTPUT,MAX_BYTES
from particle_benchmark import digest
PACK="esir-plasma-effect-assets"
VERSION="0.2.2"
NAME=PACK+"_"+VERSION
OUTPUT=RELEASE_OUTPUT.parent/"library-021"
BASE=OUTPUT/(PACK+"_0.2.1.zip")
WORK=REPO/"temp/helios-event-r1"
OUT=OUTPUT.parent/"helios-event"
PIN="edf2324590d524554e19cecee0d0e8bd9f2c32380b36b8923208b2241f4b461b"

def replacements(z):
    read=lambda f:z.read(BASE.stem+"/"+f).decode("utf8")
    # Freeze the timer implementation used in the published comparison.
    promoted=OUTPUT.parent/"library-022"/(NAME+".zip")
    assert digest(promoted)=="27fd2d6a1e66961f9e33753cc0f2a65322cfd677ad1a8919971219a523550d8a"
    with ZipFile(promoted) as release:
        timer={f:release.read(NAME+"/"+f).decode("utf8") for f in ("control.lua","lib/event_native.lua")}
    meta=json.loads(read("info.json"))
    meta.update(version=VERSION,title="HELIOS — Event Timer Experiment")
    gfx=read("lib/graphics.lua")
    marker="    if want.ground then\n        ensure"
    assert gfx.count(marker)==1
    gfx=gfx.replace(marker,'    if want.ground then\n        require(root..".lib.event_native").register(key)\n        ensure')
    wave=read("lib/ground_shockwave.lua")
    marker="return M"
    assert wave.count(marker)==1
    wave=wave.replace(marker,'''local pulse_ages={}
for key,schedule in pairs(schedules) do
    local ages={}
    for age in pairs(schedule.ages) do ages[#ages+1]=age end
    table.sort(ages)
    pulse_ages[key]=ages
end
function M.pulse_ages(key) return pulse_ages[key] end
function M.has_pulse(key,age) return schedules[key].ages[age]~=nil end
return M''')
    heading="# HELIOS — Event Timer Experiment\n\nExperimental 0.2.2 build for comparison with optimized 0.2.1. The mod ID and consumer API are shared. Install one build in each test profile.\n"
    docs=read("README.md").split("\n",1)[1]
    old="The tick handler runs only while a ground impact is active and detaches when the last one ends."
    assert docs.count(old)==1
    docs=docs.replace(old,"Ground playback uses one expiring timer per active surface to deliver particle pulses. The engine plays the shaped light through its fade. Terrain is sampled when each pulse arrives. A tile edited on the emission tick can therefore produce different debris than in 0.2.1.")
    return {k:v.encode() for k,v in {"info.json":json.dumps(meta,indent=2),"lib/graphics.lua":gfx,
        **timer,
        "lib/ground_shockwave.lua":wave,"README.md":heading+"\n"+docs,
        "changelog.txt":"-"*99+"\nVersion: 0.2.2\nDate: 2026-12-06\n  Changes:\n    - Experimental event-driven shockwaves and native terrain light playback.\n"+read("changelog.txt")}.items()}

def build(archive=False):
    assert digest(BASE)==PIN
    OUT.mkdir(parents=True,exist_ok=True)
    mod=WORK/"source"/NAME
    with ZipFile(BASE) as z:
        changes=replacements(z)
        for entry in z.infolist():
            key=entry.filename.split("/",1)[1]
            path=mod/key
            if key not in changes and not path.exists():
                path.parent.mkdir(parents=True,exist_ok=True)
                path.write_bytes(z.read(entry))
        for key,value in changes.items():
            path=mod/key;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(value)
        if archive:
            tmp=OUT/(NAME+".pending")
            with ZipFile(tmp,"w") as target:
                for p in sorted(mod.rglob("*")):
                    if p.is_file():
                        i=ZipInfo(NAME+"/"+p.relative_to(mod).as_posix(),(2026,12,6,0,0,0))
                        target.writestr(i,p.read_bytes(),compress_type=ZIP_DEFLATED,compresslevel=6)
            assert tmp.stat().st_size<=MAX_BYTES,tmp.stat().st_size
            with ZipFile(tmp) as candidate:
                assert candidate.testzip() is None
                oldfiles={n.split("/",1)[1] for n in z.namelist()}
                assert {n.split("/",1)[1] for n in candidate.namelist()}==oldfiles|set(changes)
                for key in oldfiles-set(changes):
                    assert z.read(BASE.stem+"/"+key)==candidate.read(NAME+"/"+key)
            path=OUT/(NAME+".zip");tmp.replace(path)
            print(path,digest(path),path.stat().st_size,flush=True)
    return mod

if __name__=="__main__": build("--zip" in sys.argv)
