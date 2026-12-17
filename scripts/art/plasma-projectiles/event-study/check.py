"""Run side-by-side native event and optical probes in separate mod profiles."""
import json,os,shutil,sys
from pathlib import Path
from build import HERE,WORK,OUT,BASE,PACK,NAME,VERSION,ENGINE,build
from ground_benchmark import run as graphics
from particle_benchmark import run as headless
from spectral_motion import TITLES
PROBE="helios-event-probe"

def run(version,mode,archive=False):
    root=WORK/(version+"-"+mode)
    root.mkdir(parents=True,exist_ok=True)
    mods=root/"mods" if version=="reference" or archive else WORK/"source"
    mods.mkdir(exist_ok=True)
    if version=="reference" or archive:
        path=BASE if version=="reference" else OUT/(NAME+".zip")
        target=mods/path.name
        if not target.exists() or not target.samefile(path):
            pending=target.with_suffix(".pending-link")
            os.link(path,pending);pending.replace(target)
    else: build()
    mod=mods/(PROBE+"_0.1.0")
    scenario=mod/"scenarios/test";scenario.mkdir(parents=True,exist_ok=True)
    (scenario/"control.lua").write_text("-- Private fixture.\n")
    (scenario/"description.json").write_text('{"order":"a"}')
    (mod/"info.json").write_text(json.dumps(dict(name=PROBE,title="HELIOS event study",author="ESIR",version="0.1.0",
        factorio_version="2.1",dependencies=["base",PACK])))
    (mods/"mod-list.json").write_text(json.dumps({"mods":[dict(name=n,enabled=n in ("base",PACK,PROBE)) for n in ("base","quality","elevated-rails","space-age",PROBE,PACK)]}))
    shutil.copyfile(HERE/"fixture.lua",mod/"control.lua")
    shutil.copyfile(HERE/"instrument.lua",mod/"instrument-control.lua")
    (mod/"keys.lua").write_text("return {"+",".join(json.dumps(k) for k in TITLES)+"}")
    (mod/"candidate.lua").write_text("return "+str(version!="reference").lower())
    (mod/"mode.lua").write_text("return "+json.dumps(mode))
    (mod/"data.lua").write_text('''
local g=require("__esir-plasma-effect-assets__.lib.graphics")
for _,key in ipairs(require("keys")) do
 local fx=g.register(key,{"ground"})
 data:extend{{type="explosion",name="study-"..key,flags={"not-on-map"},height=0,
    animations={{filename="__core__/graphics/empty.png",width=1,height=1}},
    created_effect={type="direct",action_delivery={type="instant",source_effects={fx.ground}}}}}
 data:extend{{type="explosion",name="engine-study-"..key,flags={"not-on-map"},height=0,delay=3,
    animations={{filename="__core__/graphics/empty.png",width=1,height=1}},
    explosion_effect={type="direct",action_delivery={type="instant",source_effects={fx.ground}}}}}
end''')
    write=root/"write";write.mkdir(exist_ok=True)
    cfg=root/"config.ini";cfg.write_text("[path]\nread-data="+(ENGINE.parents[2]/"data").as_posix()+"\nwrite-data="+write.as_posix()+"\n[graphics]\ngraphics-quality=high\nfull-screen=false\ntexture-compression-level=high-quality\n")
    out=write/"script-output/study";proof=out/"done.json";proof.unlink(missing_ok=True)
    args=[str(ENGINE),"--config",str(cfg),"--mod-directory",str(mods),"--disable-audio","--instrument-mod",PROBE]
    if mode.startswith("optics"):
        seed=WORK/"optics-seed.zip"
        if not seed.exists():
            assert version=="reference"
            headless(root,args,["--create",str(seed),"--map-gen-seed","4141"],"create")
        graphics(args+["--load-game",str(seed),"--window-size","900x650","--disable-migration-window"],root/"run.log",proof)
    else:
        headless(root,args,["--test-scenario",PROBE+"/test","--test-ticks","230"],"run")
    print(version,mode,proof.read_text(),flush=True)

if __name__=="__main__":run(sys.argv[1],sys.argv[2],"--archive" in sys.argv)
