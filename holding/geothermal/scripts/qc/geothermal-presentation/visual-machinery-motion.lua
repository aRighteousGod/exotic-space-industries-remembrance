-- Private native review: one candidate, four facings, real day/night, and its
-- existing native clock owner. Authored simulation updates provide supplies.
-- Local state is confined to this capture; the shared helper owns on_tick.
local config=require("__esir-qc-native-tests__.fixture-config")
local definition,asset
local prefix="ei-geothermal-"
local scenes,frames,checks={},{},{}
local current,start,next_tick,sample,complete=1,nil,nil,0,false

---@param name string
---@param passed boolean
---@param detail any
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end

---@param owner LuaEntity
---@return table
local function clock_state(owner)
    if asset.mode=="generator" then
        return {energy=owner.energy_generated_last_tick,disabled=owner.disabled_by_script}
    end
    return {progress=owner.crafting_progress,products=owner.products_finished,disabled=owner.disabled_by_script}
end

---@param player LuaPlayer
---@param tick MapTick
local function prepare(player,tick)
    definition=prototypes.mod_data["esir-qc-machinery-motion"].data
    asset=definition.asset
    assert(definition.candidate_sha256==config.parameters.machinery_candidate_sha256)
    player.set_controller{type=defines.controllers.god}
    player.game_view_settings.show_controller_gui=false
    player.game_view_settings.show_entity_info=false
    for direction_index,direction in ipairs{defines.direction.north,defines.direction.east,defines.direction.south,defines.direction.west} do
        for _,night in ipairs{false,true} do
            local label=({"north","east","south","west"})[direction_index]..(night and "-night" or "-day")
            local surface=game.create_surface("machinery-motion-"..label,{width=64,height=64})
            surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
            for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
            local camera={}
            local facade=setmetatable({surfaces={[1]=surface},simulation=camera},{__index=function(_,key) return game[key] end})
            local environment=setmetatable({game=facade,storage={}},{__index=_G})
            assert(load(definition.simulation.init,"=machinery-init:"..label,"t",environment))()
            local update=assert(load(definition.simulation.update,"=machinery-update:"..label,"t",environment))
            local body=assert(surface.find_entity(prefix..asset.name,{0,0}))
            local owner=asset.mode=="worker" and assert(surface.find_entity(prefix..asset.name.."-worker",body.position)) or body
            body.direction=direction;owner.direction=direction
            owner.disabled_by_script=true
            surface.always_day=false;surface.freeze_daytime=true;surface.daytime=night and .5 or 0
            scenes[#scenes+1]={label=label,surface=surface,body=body,owner=owner,update=update,night=night,direction=direction,
                camera={body.position.x,body.position.y-.25},active_changes=0,restart_changes=0,stopped_samples=0}
            check(label.."-native-facing",body.direction==direction and owner.direction==direction)
        end
    end
    player.teleport(scenes[1].body.position,scenes[1].surface)
    next_tick=tick+60
end

---@param elapsed number
---@return string
local function phase_at(elapsed)
    return elapsed<180 and "running" or elapsed<240 and "stopped" or "restarted"
end

---@param player LuaPlayer
---@param tick MapTick
local function finish_job(player,tick)
    local scene=scenes[current]
    if asset.mode~="ambient" then
        check(scene.label.."-active-native-clock",scene.active_changes>0,scene.active_changes)
        check(scene.label.."-restart-native-clock",scene.restart_changes>0,scene.restart_changes)
        check(scene.label.."-stopped-native-clock",scene.stopped_samples>0,scene.stopped_samples)
    end
    scene.owner.disabled_by_script=true
    current=current+1;sample=0;start=nil
    if not scenes[current] then
        local passed=#frames==680
        for _,row in ipairs(checks) do passed=passed and row.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{
            passed=passed,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            frames=frames,checks=checks,candidate_sha256=definition.candidate_sha256,
            scope="Private machinery candidate; four facings at actual day/night, native owner clock, running/stopped/restarted. Ambient mode is decorative throughout. Pixel and continuous-playback review remain required."},false)
        complete=true;return
    end
    player.teleport(scenes[current].body.position,scenes[current].surface)
    next_tick=tick+60
end

---@param tick MapTick
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if #scenes==0 then prepare(player,tick);return end
    local scene=scenes[current]
    local elapsed=start and tick-start or -1
    local phase=phase_at(elapsed)
    for index,row in ipairs(scenes) do
        assert(row.body.valid and row.owner.valid)
        row.update()
        -- Supplies remain authored. Only the actual animation-clock owner's
        -- disabled state is controlled; decorative supports stay disabled.
        row.owner.disabled_by_script=asset.mode=="ambient" or index~=current or not start or phase=="stopped"
    end
    if tick<next_tick then return end
    if not start then
        start=tick;elapsed=0;phase="running"
        scene.owner.disabled_by_script=asset.mode=="ambient"
    end
    local state=clock_state(scene.owner)
    if asset.mode~="ambient" then
        if phase=="stopped" and elapsed>=190 then
            local quiet=asset.mode=="generator" and state.energy==0 or
                asset.mode~="generator" and scene.previous and state.progress==scene.previous.progress and state.products==scene.previous.products
            check(scene.label.."-stopped-at-"..elapsed,state.disabled and quiet,state)
            scene.stopped_samples=scene.stopped_samples+1
        elseif phase~="stopped" and scene.previous then
            local advanced=asset.mode=="generator" and state.energy>0 or
                asset.mode~="generator" and (state.progress~=scene.previous.progress or state.products~=scene.previous.products)
            if advanced then
                if phase=="running" then scene.active_changes=scene.active_changes+1
                else scene.restart_changes=scene.restart_changes+1 end
            end
        end
    end
    local path=string.format("geothermal-visual/machinery-%s-%s-%03d.png",asset.name,scene.label,sample)
    check(path.."-cadence",elapsed==sample*5)
    check(path.."-lighting",scene.surface.freeze_daytime and scene.surface.daytime==(scene.night and .5 or 0)
        and (scene.night and not scene.surface.always_day and scene.surface.darkness>.5 or not scene.night and scene.surface.darkness<.1))
    check(path.."-facing",scene.body.direction==scene.direction and scene.owner.direction==scene.direction)
    game.take_screenshot{player=player,surface=scene.surface,position=scene.camera,resolution={800,640},zoom=1,
        path=path,show_gui=false,show_entity_info=false,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,tick=tick,elapsed_ticks=elapsed,sample=sample,asset=asset.name,mode=asset.mode,
        direction=scene.direction,night=scene.night,phase=asset.mode=="ambient" and "ambient" or phase,
        clock=state,owner=scene.owner.name,body_position=scene.body.position,camera=scene.camera,zoom=1,
        daytime=scene.surface.daytime,darkness=scene.surface.darkness}
    game.set_wait_for_screenshots_to_finish()
    scene.previous=state;sample=sample+1
    if sample==85 then finish_job(player,tick) else next_tick=tick+5 end
end
remote.add_interface("esir-geothermal-visual",{step=step})
