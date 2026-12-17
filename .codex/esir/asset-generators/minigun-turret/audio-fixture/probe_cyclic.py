"""Audio-enabled comparison of cyclic projectile/stream playback.

Automatic diagnostic, independent of desktop UI automation. It never changes
the review fixture or shipping prototypes. Output is registered managed evidence.
"""
import configparser
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import threading
import wave
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
import runner

DATA = r'''
local root="__esir-qc-native-tests__/audio/"
local cyclic={}
for _,stage in ipairs({"begin","middle","end"}) do
    cyclic[stage.."_sound"]={filename=root.."cyclic-smooth-"..stage..".ogg",volume=.525,
        category="weapon",audible_distance_modifier=.66,
        aggregation={max_count=4,priority="closest",remove=false,count_already_playing=true,
            progress_threshold=1,volume_reduction_rate=2}}
end
local gun=table.deepcopy(data.raw["ammo-turret"]["gun-turret"])
gun.name="probe-projectile";gun.minable=nil
gun.attack_parameters.cooldown=.25
gun.attack_parameters.sound=nil
gun.attack_parameters.cyclic_sound=table.deepcopy(cyclic)
local gun_simple=table.deepcopy(gun)
gun_simple.name="probe-projectile-simple"
for _,sound in pairs(gun_simple.attack_parameters.cyclic_sound) do sound.aggregation=nil end
local flame=table.deepcopy(data.raw["fluid-turret"]["flamethrower-turret"])
flame.name="probe-stream";flame.minable=nil
local stream=table.deepcopy(data.raw.stream["flamethrower-fire-stream"])
stream.name="probe-harmless-stream";stream.action=nil;stream.initial_action=nil
flame.attack_parameters.ammo_type.action.action_delivery.stream=stream.name
local vanilla=table.deepcopy(flame)
vanilla.name="probe-stream-vanilla"
flame.attack_parameters.cyclic_sound=table.deepcopy(cyclic)
local simple=table.deepcopy(flame)
simple.name="probe-stream-simple"
for _,sound in pairs(simple.attack_parameters.cyclic_sound) do sound.aggregation=nil end
local target=table.deepcopy(data.raw.wall["stone-wall"])
target.name="probe-target";target.is_military_target=true;target.damaged_trigger_effect=nil
data:extend({gun,gun_simple,simple,vanilla,flame,stream,target,
    {type="sound",name="probe-direct",filename=root.."cyclic-smooth-middle.ogg",volume=.525,category="weapon",
        audible_distance_modifier=.66}})
'''

CONTROL = r'''
local config=require("probe-config")
local specs={
    {name="quiet",ticks=180},
    {name="direct-sample",ticks=360,direct=true},
    {name="quiet",ticks=180},
    {name="projectile-cyclic",ticks=360,entity="probe-projectile"},
    {name="quiet",ticks=180},
    {name="projectile-no-aggregation",ticks=360,entity="probe-projectile-simple"},
    {name="quiet",ticks=180},
    {name="stream-cyclic",ticks=360,entity="probe-stream"},
    {name="quiet",ticks=180},
    {name="stream-no-aggregation",ticks=360,entity="probe-stream-simple"},
    {name="quiet",ticks=180}}
script.on_init(function()
    local surface=game.create_surface("cyclic-probe",{width=64,height=64,autoplace_controls={}})
    surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
    for _,entity in pairs(surface.find_entities()) do entity.destroy() end
    surface.destroy_decoratives{}
    local tiles={}
    for x=-31,31 do for y=-31,31 do tiles[#tiles+1]={name="lab-dark-1",position={x,y}} end end
    surface.set_tiles(tiles);surface.always_day=true
    storage.probe={surface=surface,phase=0,results={}}
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true) end
end)
script.on_event(defines.events.on_player_created,function(event)
    local player=game.get_player(event.player_index)
    player.set_controller{type=defines.controllers.spectator}
    player.teleport({0,8},storage.probe.surface);player.zoom=1
    player.force.chart(player.surface,{{-32,-32},{32,32}})
    player.gui.left.add{type="label",name="probe_status",caption="Automatic cyclic playback diagnostic"}
    storage.probe.begin=event.tick+300
    helpers.write_file("probe-ready.json",helpers.table_to_json{run_id=config.run_id,tick=event.tick},false)
end)
script.on_event(defines.events.on_tick,function(event)
    local s=storage.probe
    if config.character_listener and s.begin and event.tick==s.begin-240 then
        local player=game.players[1]
        if player.controller_type==defines.controllers.cutscene then player.exit_cutscene() end
        if not player.character then
            player.set_controller{type=defines.controllers.god}
            assert(player.create_character())
        end
        player.set_controller{type=defines.controllers.character,character=player.character}
        assert(player.teleport({0,8},s.surface))
        player.character.destructible=false;player.zoom=1
    end
    if not s.begin or event.tick<s.begin or s.done then return end
    if s.phase==0 or event.tick>=s.until_tick then
        if s.turret and s.turret.valid then
            local row=s.results[#s.results]
            if s.turret.type=="ammo-turret" then
                local remaining=0
                local inventory=s.turret.get_inventory(defines.inventory.turret_ammo)
                for i=1,#inventory do
                    local stack=inventory[i]
                    if stack.valid_for_read then remaining=remaining+(stack.count-1)*stack.prototype.magazine_size+stack.ammo end
                end
                row.shots=s.initial_rounds-remaining
            else row.fluid_supplied=s.fluid_supplied end
            s.turret.destroy()
        end
        if s.target and s.target.valid then s.target.destroy() end
        s.phase=s.phase+1
        if s.phase>#specs then
            s.done=true
            helpers.write_file("probe-complete.json",helpers.table_to_json{
                run_id=config.run_id,complete=true,results=s.results,tick=event.tick},false)
            return
        end
        local spec=specs[s.phase]
        s.started=event.tick;s.until_tick=event.tick+spec.ticks
        local player=game.players[1]
        s.results[#s.results+1]={name=spec.name,tick=event.tick,controller=player.controller_type,
            surface=player.surface.name,position=player.position,has_character=player.character~=nil}
        helpers.write_file("probe-phase.json",helpers.table_to_json{run_id=config.run_id,name=spec.name,tick=event.tick},false)
        game.players[1].gui.left.probe_status.caption=spec.name
        if spec.entity then
            s.fluid_supplied=0
            s.target=s.surface.create_entity{name="probe-target",position={0,-14},force="enemy"}
            s.target.destructible=false
            s.turret=s.surface.create_entity{name=spec.entity,position={0,0},force="player"}
            s.turret.shooting_target=s.target
            if s.turret.type=="ammo-turret" then
                s.initial_rounds=s.turret.insert{name="firearm-magazine",count=200}*prototypes.item["firearm-magazine"].magazine_size
                s.turret.energy=666000
            end
        end
        game.take_screenshot{player=1,path="probe-phase-"..s.phase..".png",resolution={1280,720},show_gui=true}
    end
    local spec=specs[s.phase]
    if spec.direct and (event.tick-s.started)%120==0 then
        s.surface.play_sound{path="probe-direct",position={0,0}}
    end
    if s.turret and s.turret.valid and s.turret.type=="fluid-turret" then
        s.fluid_supplied=s.fluid_supplied+s.turret.insert_fluid{name="light-oil",amount=100}
    end
    if s.turret and s.turret.valid and s.turret.type=="ammo-turret" then s.turret.energy=666000 end
end)
'''


def main():
    source = runner.read_json(Path(sys.argv[1]))
    esir = len(sys.argv)>5 and sys.argv[5]=="esir"
    record = runner.read_json(Path(sys.argv[2])) if len(sys.argv)>2 and sys.argv[2]!="-" else runner.managed("stage", {"quality": "enabled" if esir else "disabled", "base_only": not esir, "test_dependencies": [],
        "engine": source["engine"], "scenario": "cyclic-playback-diagnostic",
        "reproduction": "python " + str(Path(__file__).resolve()) + " " + sys.argv[1]})
    evidence = Path(record["evidence"])
    runner.write_json(evidence / "probe-context.json", record)
    helper = Path(record["mutable"]["esir-qc-native-tests"])
    data = DATA.replace('data.raw["ammo-turret"]["gun-turret"]', 'data.raw["ammo-turret"]["ei-gatling-turret"]') if esir else DATA
    (helper / "data-final-fixes.lua").write_text(data, encoding="utf-8")
    (helper / "control.lua").write_text(CONTROL, encoding="utf-8")
    character_listener=len(sys.argv)>4 and sys.argv[4]=="character"
    (helper / "probe-config.lua").write_text("return " + runner.lua({"run_id": record["run_id"],
        "character_listener":character_listener}), encoding="utf-8")
    runner.write_json(helper / "info.json", {"name":"esir-qc-native-tests","version":"0.0.1",
        "title":"Cyclic playback diagnostic","author":"ESIR private QC",
        "factorio_version":"2.1","dependencies":["base = 2.1.24"]+(["exotic-space-industries-remembrance"] if esir else [])})
    audio = helper / "audio"
    audio.mkdir(exist_ok=True)
    for path in Path(source["audio"]).glob("cyclic-smooth-*.ogg"):
        shutil.copy2(path, audio / path.name)
    ini = configparser.ConfigParser()
    ini.read(record["config"])
    environment_volume=sys.argv[3] if len(sys.argv)>3 else "0"
    assert environment_volume in ("0","1")
    ini["sound"]={"music-volume":"0","world-ambient-volume":"0","environment-sounds-volume":environment_volume,
        "master-volume":"0.65","weapons-volume":"0.8","game-effects-volume":"1"}
    with Path(record["config"]).open("w",encoding="utf-8") as file:
        ini.write(file,space_around_delimiters=False)
    seed = evidence / "probe.zip"
    common=[record["engine"],"--config",runner.native_path(record["config"]),
        "--mod-directory",runner.native_path(record["mods"])]
    created=runner.run_process([*common,"--disable-audio","--create",str(seed)],evidence/"create.log",180)
    assert created["exit_code"]==0 and not created["fatal"],created
    with (evidence/"client.log").open("w",encoding="utf-8") as log:
        client=subprocess.Popen([*common,"--load-game",str(seed),"--window-size","1280x720"],
            env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"),stdout=log,stderr=subprocess.STDOUT)
    record["client_pid"]=client.pid
    runner.write_json(evidence / "probe-context.json",record)
    print(json.dumps({"context":str(evidence/"probe-context.json"),"pid":client.pid}),flush=True)
    ready=Path(record["write_data"])/"script-output/probe-ready.json"
    started=time.time()
    try:
        while not ready.exists() or ready.stat().st_mtime<started:
            assert client.poll() is None,"Diagnostic client exited"
            assert time.time()-started<360,"No player-ready marker"
            time.sleep(.2)
        sys.path.insert(0,str(Path(source["evidence"])/"python"))
        from capture_loopback import capture
        trace=[]
        done=threading.Event()
        phase_path=Path(record["write_data"])/"script-output/probe-phase.json"
        def observe():
            last=None
            while not done.wait(.05):
                try:
                    if phase_path.stat().st_mtime<started: continue
                    phase=runner.read_json(phase_path)
                    if phase["tick"]!=last:
                        trace.append({**phase,"observed_at":time.time()});last=phase["tick"]
                except (OSError,ValueError): pass
        observer=threading.Thread(target=observe,daemon=True);observer.start()
        try:
            capture_report=capture(evidence/"native-loopback.wav",58)
        finally:
            done.set();observer.join()
        runner.write_json(evidence/"phase-times.json",trace)
        complete=Path(record["write_data"])/"script-output/probe-complete.json"
        assert complete.exists() and complete.stat().st_mtime>=started,"Diagnostic did not finish"
        shutil.copy2(complete,evidence/complete.name)
        with wave.open(str(evidence/"native-loopback.wav")) as wav:
            rate=wav.getframerate()
            samples=np.frombuffer(wav.readframes(wav.getnframes()),dtype="<i2").reshape(-1,wav.getnchannels())/32768.
        levels=[]
        for i,phase in enumerate(trace):
            start=phase["observed_at"]-capture_report["started_at"]+1
            end=(trace[i+1]["observed_at"]-capture_report["started_at"]-.3) if i+1<len(trace) else len(samples)/rate-.3
            clip=samples[max(0,int(start*rate)):int(end*rate)]
            assert clip.size, (phase,start,end)
            levels.append({"phase":phase["name"],"tick":phase["tick"],"start_seconds":start,"end_seconds":end,
                "rms_dbfs":float(20*np.log10(max(np.sqrt(np.mean(clip*clip)),1e-10)))})
        runner.write_json(evidence/"phase-levels.json",levels)
    finally:
        if client.poll() is None:
            client.terminate();client.wait(timeout=20)
    source_roots={"helper":helper}
    if esir: source_roots["main"]=record["mutable"]["exotic-space-industries-remembrance"]
    source_digest,source_manifest=runner.source_hash(source_roots)
    runner.write_json(evidence/"identity.json",{"engine_version":record["engine_version"],"sound_settings":dict(ini["sound"]),
        "character_listener":character_listener,"projectile_source":"ei-gatling-turret" if esir else "gun-turret",
        "source_digest":source_digest,"source_manifest":source_manifest,
        "source_audio_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in audio.glob("*.ogg")},
        "helper_hashes":{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in helper.glob("*.lua")}})
    from analyze_playback import analyze
    analyze(evidence,audio/"cyclic-smooth-middle.ogg")
    runner.managed("validate",{"run_id":record["run_id"]})
    print(json.dumps({"complete":True,"evidence":str(evidence)}))


if __name__=="__main__":
    main()
