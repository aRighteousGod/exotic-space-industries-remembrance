"""Save midway through a burst, then verify cold load with the event build and replay of the optimized save."""
import json,os,shutil
from build import WORK,OUT,BASE,NAME,PACK,ENGINE,HERE
from particle_benchmark import run as headless
from ground_benchmark import run as graphical
from check import PROBE

def main():
    root=WORK/"saves"
    root.mkdir(exist_ok=True)
    reference=WORK/"reference-optics/mods"/(PROBE+"_0.1.0")
    records={}
    for gen in ("reference","candidate"):
        env=root/gen
        write=env/"write";write.mkdir(parents=True,exist_ok=True)
        mods=env/"mods";mods.mkdir(exist_ok=True)
        src=BASE if gen=="reference" else OUT/(NAME+".zip")
        target=mods/src.name
        if not target.exists() or not target.samefile(src):
            pending=target.with_suffix(".pending-link")
            os.link(src,pending);pending.replace(target)
        mod=mods/reference.name
        shutil.copytree(reference,mod,dirs_exist_ok=True)
        shutil.copyfile(reference.parent/"mod-list.json",mods/"mod-list.json")
        # Capture from load, before either mod's first on_tick or the configuration upgrade callback.
        (mod/"instrument-control.lua").write_text((HERE/"instrument.lua").read_text().replace("local capture=false","local capture=true"))
        (mod/"control.lua").write_text('''
local interface="helios-event-witness"
local keys=require("keys")
script.on_event(defines.events.on_tick,function(e)
    local s=game.surfaces["HELIOS study 1"]
    if not storage.born then
        if not game.get_player(1) then return end
        storage.born=e.tick
        for i,key in ipairs(keys) do s.create_entity{name="study-"..key,position={i-3,0}} end
    end
    local age=e.tick-storage.born
    if age==21 and not script.test_arg then game.auto_save("event-mid-impact") end
    if script.test_arg=="resume" then
        if not storage.tracing then
            storage.tracing=true;remote.call(interface,"trace")
            storage.first=remote.call(interface,"state")
        end
        if age==142 then
            local idle=remote.call(interface,"state")
            assert(not idle.ticking and idle.actors==0 and idle.started==6)
            remote.call(interface,"flush")
            helpers.write_file("study/resume.json",helpers.table_to_json({first=storage.first,idle=idle}),false)
            script.finish_test(true)
        end
    end
end)
''')
        cfg=env/"config.ini";cfg.write_text("[path]\nread-data="+(ENGINE.parents[2]/"data").as_posix()+"\nwrite-data="+write.as_posix()+"\n[graphics]\nfull-screen=false\n")
        args=[str(ENGINE),"--mod-directory",str(mods),"--config",str(cfg),"--disable-audio","--instrument-mod",PROBE]
        save=write/"saves/_autosave-event-mid-impact.zip"
        if not save.is_file():
            graphical(args+["--load-game",str(WORK/"optics-seed.zip"),"--window-size","900x650","--disable-migration-window"],env/"save.log",save)
        cases=(("ref-on-ref",save),) if gen=="reference" else (("ref-on-event",root/"reference/write/saves"/save.name),("event-on-event",save))
        for label,seed in cases:
            path=write/"script-output/study/resume.json";path.unlink(missing_ok=True)
            headless(env,args,["--test-save",str(seed),"--test-arg","resume","--test-ticks","180"],label)
            r=json.loads(path.read_text())
            rows=json.loads((path.parent/"traces.json").read_text())
            assert r["first"]["actors"]==6 and len(rows)>2000 and r["first"]["ticking"]==(gen=="reference"),r
            if label=="ref-on-ref": expected=rows
            else: assert rows==expected,(label,len(rows),len(expected))
            records[label]={"particles_after_reload":len(rows),**r}
            print(label,records[label],flush=True)
    (OUT/"save-check.json").write_text(json.dumps(records,indent=2))

if __name__=="__main__":main()
