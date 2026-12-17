"""Exercise public registration and actual subscriptions against the unmodified release ZIP."""
import json
import os
from pathlib import Path
import subprocess
import sys
from zipfile import ZipFile

from library_pack import OUTPUT,FILE,VERSION,PACK,sha
from night_range import ENGINE
from ground_benchmark import run

PROBE="plasma-library-test"
VIEW="plasma-library-inspect"
INSTRUMENT='''
if script.mod_name=="helios-plasma-effects" then
    local wave=require("__helios-plasma-effects__.lib.ground_shockwave")
    local emit=wave.emit
    wave.emit=function(surface,shot,...)
        local before=shot.births
        emit(surface,shot,...)
        local added=shot.births-before
        storage.probe_births=(storage.probe_births or 0)+added
        if shot.scale==.5 then storage.small_births=(storage.small_births or 0)+added end
    end
    remote.add_interface("plasma-library-inspect",{state=function()
        local alarms=prototypes.entity["helios-event-alarm"] and
            game.surfaces[1].count_entities_filtered{name="helios-event-alarm"} or 0
        return {
            trigger=script.get_event_handler(defines.events.on_script_trigger_effect)~=nil,
            ticking=script.get_event_handler(defines.events.on_tick)~=nil,
            actors=alarms,births=storage.probe_births or 0,small_births=storage.small_births or 0,
            started=storage.shots or 0
        }
    end})
end
'''
EMITTER='''
for _,key in ipairs({"captive-sun","viridian-thorn"}) do
    local id="esir-plasma-fx-"..key
    local p=table.deepcopy(data.raw.explosion.explosion)
    p.name="probe-"..key
    p.created_effect={type="direct",action_delivery={type="instant",source_effects={
        {type="script",effect_id=id.."-hit"},{type="script",effect_id=id.."-ground"}}}}
    data:extend({p})
end
'''
CHECK='''
local function state() return remote.call("plasma-library-inspect","state") end
script.on_event(defines.events.on_tick,function(e)
    local mode=script.test_arg or "two"
    local hit=mode=="one" or mode=="two" or mode=="resume"
    local ground=mode=="two" or mode=="resume"
    local s=game.surfaces[1]
    local q=state()
    if mode=="removed" then
        assert(not q.trigger and not q.ticking and q.actors==0,"removed subscription")
        helpers.write_file("removed.json",helpers.table_to_json(q),false)
        script.finish_test(true)
        return
    end
    if not storage.start then
        if not script.test_arg and not game.get_player(1) then return end
        assert(q.trigger==hit and not q.ticking and q.actors==0,"initial "..serpent.line(q))
        s.request_to_generate_chunks({0,0},1)
        s.force_generate_chunk_requests()
        local tiles={}
        for x=-15,15 do for y=-15,15 do tiles[#tiles+1]={name="dirt-7",position={x,y}} end end
        s.set_tiles(tiles)
        storage.start=e.tick
        s.create_entity{name="probe-viridian-thorn",position={0,0}}
        return
    end
    local age=e.tick-storage.start
    if age==2 then
        assert(q.started==0 and q.actors==0 and #rendering.get_all_objects("helios-plasma-effects")==0,"unregistered family")
        s.create_entity{name="probe-captive-sun",position={0,0}}
        if ground then s.create_entity{name="probe-small-ground",position={0,0}} end
    elseif age==5 then
        assert(not q.ticking and q.actors==(ground and 1 or 0),"subscription after impact "..serpent.line(q))
        local objects=rendering.get_all_objects("helios-plasma-effects")
        assert(#objects==(hit and 4 or 0),"duplicate or missing hit playback "..#objects)
    elseif age==28 and mode=="two" then
        game.auto_save("plasma-library-active")
    elseif age==110 then
        assert(q.births==(ground and 2304 or 0) and q.small_births==(ground and 1152 or 0)
            and q.started==(ground and 2 or 0),"births "..serpent.line(q))
        storage.observed=q
    elseif age==145 then
        assert(q.trigger==hit and not q.ticking and q.actors==0 and #rendering.get_all_objects("helios-plasma-effects")==0,"idle "..serpent.line(q))
        helpers.write_file(mode..".json",helpers.table_to_json({idle=q,peak=storage.observed}),false)
        script.finish_test(true)
    end
end)
'''


def check(work):
    work.mkdir(parents=True,exist_ok=False)
    mods=work/"mods"
    mods.mkdir()
    src=OUTPUT/FILE
    assert sha(src)==json.loads((OUTPUT/"pack.json").read_text())["sha256"]
    if src.drive==work.drive:os.link(src,mods/FILE)
    else:
        import shutil
        shutil.copyfile(src,mods/FILE)
    def mod(name):
        path=mods/(name+"_0.0.1")
        path.mkdir()
        (path/"info.json").write_text(json.dumps(dict(name=name,title=name,author="ESIR",version="0.0.1",
            factorio_version="2.1",dependencies=["base",PACK+" >= "+VERSION])))
        return path
    probe=mod(PROBE)
    (probe/"instrument-control.lua").write_text(INSTRUMENT)
    (probe/"data.lua").write_text(EMITTER)
    (probe/"control.lua").write_text(CHECK)
    scenario=probe/"scenarios/check"
    scenario.mkdir(parents=True)
    (scenario/"control.lua").write_text("-- The fixture controls the test.")
    with ZipFile(src) as z:
        example=z.read(FILE[:-4]+"/examples/data.lua").decode()
    for tag,body in {
        "art":'local a=g.register("captive-sun",{"flight","scar","explosion"});assert(a.flight and a.scar and a.explosion and not a.hit)',
        "one":'''local a=g.register("captive-sun",{"hit"})
assert(a.hit and not a.ground)
local b=g.register("captive-sun",{components={"flight","scar"},scale=.5})
assert(b.flight and b.scar and not b.ground and not b.hit)
assert(not pcall(g.register,"captive-sun",{scale=0}))
assert(not pcall(g.register,"captive-sun",{flight_scale=math.huge}))''',
        "two":'''local a=g.register("captive-sun")
local base=g.register("captive-sun",{scale=1,flight_scale=1})
assert(a.hit and a.ground and a.flight.animation~=base.flight.animation)
assert(a.ground.effect_id==base.ground.effect_id and a.scar.entity_name==base.scar.entity_name)
local small=g.register("captive-sun",{scale=.5})
local override=g.register("captive-sun",{scale=1,flight_scale=.5})
assert(small.flight.smoke[1].name==override.flight.smoke[1].name and override.ground.effect_id==a.ground.effect_id)
local emitter=table.deepcopy(data.raw.explosion.explosion)
emitter.name="probe-small-ground"
emitter.created_effect={type="direct",action_delivery={type="instant",source_effects={small.ground}}}
data:extend{emitter}
'''+example,
    }.items():
        (mod("probe-"+tag)/"data.lua").write_text('local g=require("__helios-plasma-effects__.lib.graphics")\n'+body)
    write=work/"write"
    write.mkdir()
    ini=work/"config.ini"
    ini.write_text("[path]\nread-data="+(ENGINE.parents[2]/"data").as_posix()+"\nwrite-data="+write.as_posix()+"\n")
    summary={}
    for mode,extra in (("none",[]),("art",["art"]),("one",["one"]),("two",["one","two"]),
                       ("resume",["one","two"]),("removed",[])):
        enabled=["base",PACK,PROBE]+["probe-"+x for x in extra]
        chosen=["base",PACK,PROBE,"probe-art","probe-one","probe-two","elevated-rails","quality","space-age"]
        (mods/"mod-list.json").write_text(json.dumps({"mods":[dict(name=n,enabled=n in enabled) for n in chosen]}))
        cli=[str(ENGINE),"--config",str(ini),"--mod-directory",str(mods),"--disable-audio","--instrument-mod",PROBE]
        args=["--test-scenario",PROBE+"/check"]
        if mode in ("resume","removed"):
            save=write/"saves/_autosave-plasma-library-active.zip"
            if mode=="resume":
                run(cli+["--load-scenario",PROBE+"/check","--window-size","800x600"],work/"save.log",save)
            args=["--test-save",str(save)]
        log=work/(mode+".log")
        cmd=cli+args+["--test-ticks","230","--test-arg",mode]
        with log.open("wb") as stream:
            rc=subprocess.run(cmd,stdout=stream,stderr=subprocess.STDOUT,timeout=120).returncode
        proof=write/"script-output"/(mode+".json")
        assert rc==0 and proof.is_file(),log.read_text(errors="replace")[-2800:]
        summary[mode]=json.loads(proof.read_text())
        print(mode,summary[mode],flush=True)
    (OUTPUT/"native-library.json").write_text(json.dumps(dict(sha256=sha(src),cases=summary),indent=2))


if __name__=="__main__":
    check(Path(sys.argv[1]).resolve())
