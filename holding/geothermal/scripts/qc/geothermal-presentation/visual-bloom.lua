-- Current or privately staged Bloom art on natural terrain, with actual night lighting.
-- Specimens are unregistered: this reviews presentation, not colony lifecycle.
-- Organs span a nominal full pulse; units use native movement and attacks.
local config=require("__esir-qc-native-tests__.fixture-config")
local pulse_only=config.parameters.bloom_pulse_only
local scenes,jobs,frames,checks={},{},{},{}
local current,next_tick,sample,job_start=nil,nil,0,nil
local advance,complete=false,false
local organs={
    {name="root",position={-10,-6}}, {name="node",position={0,-6}},
    {name="siphon",position={10,-6}}, {name="brood-loom",position={-6,5}},
    {name="furnace",position={6,5}},
}
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end

---@param name string
---@param terrain string
---@param night boolean
---@return table
local function make_scene(name,terrain,night)
    local surface=game.create_surface("bloom-art-"..name,{width=64,height=64,
        autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
    local tiles={}
    for x=-24,24 do for y=-20,20 do tiles[#tiles+1]={name=terrain,position={x,y}} end end
    surface.set_tiles(tiles);surface.destroy_decoratives{}
    surface.always_day=false;surface.daytime=night and .5 or 0;surface.freeze_daytime=true
    local scene={name=name,surface=surface,terrain=terrain,night=night,bodies={},camera={0,-.5},zoom=.85}
    scenes[#scenes+1]=scene
    return scene
end

local function prepare()
    for _,terrain in ipairs(pulse_only and {"grass-1"} or {"grass-1","sand-1","snow-flat"}) do
        for _,night in ipairs{false,true} do
            local scene=make_scene(terrain..(night and "-night" or "-day"),terrain,night)
            for _,organ in ipairs(organs) do
                local body=assert(scene.surface.create_entity{name="ei-mantle-bloom-"..organ.name,
                    position=organ.position,force="enemy",snap_to_grid=false})
                scene.bodies[#scene.bodies+1]=body
            end
            if not pulse_only then jobs[#jobs+1]={kind="organs-still",scene=scene,count=1,interval=1} end
        end
    end
    -- 55 samples at five ticks span 270 ticks, slightly more than 32/.12.
    -- Sample zero is an observation index, not a claim about authored atlas phase.
    for index=1,2 do jobs[#jobs+1]={kind="organs-pulse",scene=scenes[index],count=55,interval=5} end
    if pulse_only then return end
    for _,night in ipairs{false,true} do
        local scene=make_scene("units-"..(night and "night" or "day"),night and "snow-flat" or "grass-1",night)
        scene.units={};scene.camera={0,0};scene.zoom=.95
        for index,name in ipairs{"scavenger","carrier"} do
            local position={x=-8,y=index==1 and -4 or 4}
            local body=assert(scene.surface.create_entity{name="ei-mantle-bloom-"..name,
                position=position,force="enemy",snap_to_grid=false})
            body.commandable.set_command{type=defines.command.stop,distraction=defines.distraction.none}
            scene.bodies[#scene.bodies+1]=body
            scene.units[#scene.units+1]={body=body,start=position,damage=0,maximum_displacement=0}
        end
        jobs[#jobs+1]={kind="units-move-attack",scene=scene,count=151,interval=2}
    end
end

---@param player LuaPlayer
---@param tick MapTick
local function next_job(player,tick)
    current=(current or 0)+1;sample=0;job_start=nil;advance=false
    local job=jobs[current]
    if not job then
        local passed=#frames==(pulse_only and 110 or 418)
        for _,row in ipairs(checks) do passed=passed and row.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{
            passed=passed,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            frames=frames,checks=checks,candidate_sha256=config.parameters.bloom_candidate_sha256,
            scope=pulse_only and "Five Bloom organ pulse clips at daylight/actual night on grass. Unit and terrain-gallery reviews reused; colony behavior and encyclopedia window excluded."
                or "Five Bloom organs: three natural terrains day/night and two native pulse clips; scavenger/carrier native movement and attacks in day/night. Colony behavior and encyclopedia window excluded."},false)
        complete=true;return
    end
    player.teleport(job.scene.camera,job.scene.surface);player.zoom=job.scene.zoom
    next_tick=tick+180
end

---@param tick MapTick
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not next_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        prepare();next_job(player,tick);return
    end
    -- Observe real damage before replenishing each native attack target.
    for _,scene in ipairs(scenes) do for _,unit in ipairs(scene.units or {}) do
        assert(unit.body.valid)
        if unit.target then
            assert(unit.target.valid,"Bloom review target died between observations")
            unit.damage=unit.damage+math.max(0,unit.target.max_health-unit.target.health)
            unit.target.health=unit.target.max_health
            local position=unit.body.position
            local dx,dy=position.x-unit.start.x,position.y-unit.start.y
            unit.maximum_displacement=math.max(unit.maximum_displacement,math.sqrt(dx*dx+dy*dy))
        end
    end end
    if tick<next_tick then return end
    if advance then next_job(player,tick);return end
    local job=jobs[current];local scene=job.scene
    if not job_start then
        job_start=tick
        for _,unit in ipairs(scene.units or {}) do
            assert(unit.body.teleport(unit.start,nil,false,false))
            unit.target=assert(scene.surface.create_entity{name="stone-wall",
                position={8,unit.start.y},force="player"})
            unit.body.commandable.set_command{type=defines.command.attack,target=unit.target,distraction=defines.distraction.none}
        end
    end
    local path="geothermal-visual/bloom-"..job.kind.."-"..scene.name.."-"..sample..".png"
    -- Frozen noon reports always_day=true in the native fixture; night must not.
    check(path.."-actual-lighting",(not scene.night or not scene.surface.always_day) and scene.surface.freeze_daytime
        and scene.surface.daytime==(scene.night and .5 or 0)
        and (scene.night and scene.surface.darkness>.5 or not scene.night and scene.surface.darkness<.1))
    check(path.."-sampling-cadence",tick-job_start==sample*job.interval)
    local bodies={}
    for _,body in ipairs(scene.bodies) do
        assert(body.valid)
        bodies[#bodies+1]={name=body.name,unit_number=body.unit_number,position=body.position,orientation=body.orientation}
    end
    game.take_screenshot{player=player,surface=scene.surface,position=scene.camera,
        resolution={800,640},zoom=scene.zoom,path=path,show_gui=false,show_entity_info=false,
        anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,kind=job.kind,sample=sample,tick=tick,elapsed_ticks=tick-job_start,
        camera=scene.camera,zoom=scene.zoom,terrain=scene.terrain,night=scene.night,
        daytime=scene.surface.daytime,darkness=scene.surface.darkness,bodies=bodies}
    game.set_wait_for_screenshots_to_finish()
    sample=sample+1
    if sample==job.count then
        for _,unit in ipairs(scene.units or {}) do
            check(scene.name.."-"..unit.body.name.."-native-movement",unit.maximum_displacement>1,unit.maximum_displacement)
            check(scene.name.."-"..unit.body.name.."-native-attack",unit.damage>0,
                {damage=unit.damage,target=unit.target.unit_number,target_position=unit.target.position})
        end
        advance=true;next_tick=tick+1
    else next_tick=tick+job.interval end
end
remote.add_interface("esir-geothermal-visual",{step=step})
