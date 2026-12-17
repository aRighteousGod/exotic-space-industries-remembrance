-- Pending private fixture: actual pages for the 30 remaining canonical bodies.
-- The accepted purge page is excluded. This file runs in the helper mod so the
-- other previews retain their authored runtime-mod selection plus this observer.
local config=require("fixture-config")
local rows,by_name
local started,opened,index,finished=nil,nil,1,false
local first_capture=false
local frames={}
local observation

local function catalogue()
    if rows then return end
    rows,by_name={},{}
    local data=prototypes.mod_data["esir-qc-geothermal-presentation"].data
    assert(#data.scenes==31,"Canonical scene count changed")
    for _,check in ipairs(data.checks) do assert(check.passed,check.name) end
    for _,row in ipairs(data.scenes) do
        if row.name~="ei-geothermal-purge-turret" and config.parameters.factoriopedia_pages[row.name] then
            rows[#rows+1]=row
            by_name[row.name]=row
        end
    end
    assert(#rows==config.parameters.factoriopedia_page_count and #rows>0)
    if not game.simulation then
        helpers.write_file("factoriopedia-family-catalogue.json",helpers.table_to_json{
            run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            scenes=prototypes.mod_data["esir-qc-factoriopedia-family"].data.scenes},false)
    end
end

---@param name string
---@param phase string
local function probe(name,phase)
    assert(game.simulation,"Family observer called outside a native simulation")
    catalogue()
    local row=assert(by_name[name],"Unselected preview")
    local tick=game.tick -- Native scene callback has no supplied event tick.
    local surface=game.surfaces[1]
    if phase=="init" then
        local bodies=surface.find_entities_filtered{name=name}
        assert(#bodies==1,"Expected one canonical preview body: "..name)
        local body=bodies[1]
        observation={body=body,name=name,updates=0,damage=0,stages={},
            initial={x=body.position.x,y=body.position.y},written=false}
        if row.kind=="unit" then
            -- Scene storage belongs to its own script context, not this helper.
            -- Retain the actual target identity before the first native update.
            local targets=surface.find_entities_filtered{name="stone-wall"}
            assert(#targets==1,"Expected one native unit target: "..name)
            observation.target=targets[1]
        end
        return
    end
    local current=assert(observation,"Preview has no init observation")
    assert(current.name==name)
    if phase=="before" then
        -- Read damage before the authored update heals its native target.
        local target=current.target
        if row.kind=="unit" and target and target.valid then
            current.damage=current.damage+math.max(0,target.max_health-target.health)
        end
        return
    end
    assert(phase=="after")
    current.updates=current.updates+1
    local body=current.body
    assert(body and body.valid,"Preview body disappeared: "..name)
    if name=="ei-mantle-bloom-cocoon" then current.stages[body.graphics_variation]=true end
    if current.written or current.updates<600 then return end
    local checks={}
    local function check(label,value,detail)
        checks[#checks+1]={name=label,passed=not not value,detail=detail}
    end
    check("actual-simulation",game.simulation~=nil)
    check("canonical-body",body.name==name)
    check("authored-floor",surface.get_tile(0,0).name==row.expected_tile)
    local camera=game.simulation.camera_position
    check("native-camera-readable",camera and type(camera.x)=="number" and type(camera.y)=="number")
    if row.rig then
        local worker=surface.find_entity(name.."-worker",body.position)
        check("native-worker-active",worker and worker.valid
            and (worker.crafting_progress>0 or worker.products_finished>0))
    elseif row.kind=="generator" then
        check("native-generation-under-load",body.energy_generated_last_tick>0,body.energy_generated_last_tick)
    elseif row.kind=="heat-pipe" then
        local pipe=surface.find_entity("heat-pipe",{body.position.x,body.position.y+2})
        check("native-heat-transfer",pipe and pipe.valid and pipe.temperature>25,
            pipe and pipe.valid and pipe.temperature)
    elseif row.kind=="unit" then
        local target=current.target
        local displacement=math.sqrt((body.position.x-current.initial.x)^2+(body.position.y-current.initial.y)^2)
        check("native-movement",displacement>0.1,displacement)
        check("native-target-survives",target and target.valid)
        check("native-attack",current.damage>0,current.damage)
    elseif name=="ei-mantle-bloom-cocoon" then
        for stage=9,12 do check("native-encasement-stage-"..stage,current.stages[stage]) end
        local machine=surface.find_entity("assembling-machine-2",{0,0})
        check("encased-machine-survives",machine and machine.valid)
    elseif name=="ei-geothermal-exchanger" or name=="ei-geothermal-anomalous-separator"
        or name=="ei-geothermal-cultivation-vessel" or name=="ei-geothermal-survey-station" then
        check("native-process-active",body.crafting_progress>0 or body.products_finished>0,
            {progress=body.crafting_progress,products=body.products_finished,status=body.status})
    end
    local passed=true
    for _,check in ipairs(checks) do passed=passed and check.passed end
    local result={passed=passed,run_id=config.run_id,input_hash=config.input_hash,
        entity=name,kind=row.kind,rig=row.rig,simulation=true,tick=tick,updates=current.updates,checks=checks,
        engine=script.active_mods.base,position=body.position,
        camera_position=camera}
    log("ESIR_FAMILY_TRUE_SIMULATION "..helpers.table_to_json(result))
    helpers.write_file("factoriopedia-family-"..name..".json",helpers.table_to_json(result),false)
    current.written=true
end

---@param tick MapTick
local function step(tick)
    if game.simulation or finished or not game.players[1] then return end
    catalogue()
    local player=game.players[1]
    if not started then
        started=tick
        player.set_controller{type=defines.controllers.god}
        -- InformaTron 0.5.0 skips its delayed welcome for a cheat-mode player.
        -- This private observer does no hand crafting; user settings stay intact.
        player.cheat_mode=true
        player.game_view_settings.show_controller_gui=true
        return
    end
    if tick-started<60 then return end
    local row=rows[index]
    if not row then
        assert(#frames==2*#rows)
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{
            passed=true,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            fixture_cheat_mode=player.cheat_mode,
            frames=frames,checks={{name="actual-pages-requested",passed=true}},
            scope="Explicit canonical encyclopedia pages, two GUI stills each; host must verify the exact selected simulation witnesses; no continuous playback or listening acceptance"},false)
        finished=true
        return
    end
    if not opened then
        player.open_factoriopedia_gui(prototypes.entity[row.name])
        opened=tick
        first_capture=false
        return
    end
    local elapsed=tick-opened
    local phase
    if not first_capture and elapsed>=60 then phase="early"
    elseif first_capture and elapsed==600 then phase="late" end
    if phase then
        assert(player.cheat_mode,"Private welcome suppression changed during capture")
        local path="geothermal-visual/factoriopedia-"..row.name.."-"..phase..".png"
        game.take_screenshot{player=player,by_player=player,resolution={1600,1000},
            path=path,show_gui=true,force_render=true}
        frames[#frames+1]={path=path,entity=row.name,kind="actual-factoriopedia",phase=phase,
            tick=tick,opened_tick=opened,elapsed=elapsed,fixture_cheat_mode=player.cheat_mode}
        first_capture=true
    end
    -- Leave the requested late image time to flush before opening another page.
    if elapsed>=610 then index=index+1;opened=nil end
end

---@param name string
---@param phase string
---@param message string
local function failure(name,phase,message)
    local result={passed=false,run_id=config.run_id,input_hash=config.input_hash,
        entity=name,phase=phase,error=message,tick=game.tick,simulation=game.simulation~=nil}
    log("ESIR_FAMILY_SIMULATION_ERROR "..helpers.table_to_json(result))
    helpers.write_file("factoriopedia-family-error-"..name..".json",helpers.table_to_json(result),false)
end

remote.add_interface("esir-factoriopedia-family",{probe=probe,failure=failure})
script.on_init(function()
    if game.simulation then return end
    local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
    for name,prototype in pairs(prototypes.mod_setting) do
        defaults[prototype.setting_type][name]=prototype.default_value
    end
    helpers.write_file("native-setting-defaults.json",helpers.table_to_json{
        run_id=config.run_id,suite=config.suite,profile=config.profile,phase=config.phase,
        input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true)
        remote.call("freeplay","set_disable_crashsite",true)
    end
end)
script.on_event(defines.events.on_tick,function(event) step(event.tick) end)
script.on_event(defines.events.on_player_created,function(event)
    if game.simulation then return end
    step(event.tick)
    game.tick_paused=false
end)
