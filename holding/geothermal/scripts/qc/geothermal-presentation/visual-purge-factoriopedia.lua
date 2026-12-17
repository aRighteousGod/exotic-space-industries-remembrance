-- Actual Factoriopedia GUI, not a facade executing scene strings on a world surface.
-- The private observer runs inside the real simulation with the main controller.
local config=require("__esir-qc-native-tests__.fixture-config")
local balance=require("lib/geothermal-config")
local started,opened,complete,visual,ground,witness=nil,nil,false,0,0,false
local updates=0

-- Simulation errors can be displayed only inside the preview. Preserve the
-- production callback and rethrow its error after retaining a diagnostic.
if script.level.is_simulation then
    local handler=assert(script.get_event_handler(defines.events.on_tick))
    script.on_event(defines.events.on_tick,function(event)
        if event.tick<=2 then log("ESIR_PURGE_SIMULATION_TICK_ENTER "..event.tick) end
        local ok,message=xpcall(function() handler(event) end,debug.traceback)
        if not ok then
            log("ESIR_PURGE_SIMULATION_TICK_ERROR "..message)
            helpers.write_file("purge-simulation-witness.json",helpers.table_to_json{
                passed=false,run_id=config.run_id,input_hash=config.input_hash,
                simulation=true,tick=event.tick,error=message},false)
            error(message,0)
        end
        if event.tick<=2 then log("ESIR_PURGE_SIMULATION_TICK_EXIT "..event.tick) end
    end)
end

---@param phase string
local function simulation_probe(phase)
    if phase=="update" then updates=updates+1 end
    if phase~="init" and updates~=1 and updates~=60 and updates~=300 then return end
    local body=game.surfaces[1].find_entity("ei-geothermal-purge-turret",{0,0})
    local foam=storage.ei and storage.ei.geothermal_purge_foam
    log("ESIR_PURGE_SIMULATION_PROGRESS "..helpers.table_to_json{
        phase=phase,updates=updates,tick=game.tick,paused=game.tick_paused,simulation=game.simulation~=nil,
        main_tick_handler=script.get_event_handler(defines.events.on_tick)~=nil,
        initialized=storage.ei~=nil,visual=visual,ground=ground,entries=foam and table_size(foam.entries) or 0,
        body=body and {fluid=body.get_fluid_count("ei-geothermal-sterilant"),status=body.status,
            target=body.shooting_target and body.shooting_target.name,
            cease_fire=body.force.get_cease_fire("enemy"),friend=body.force.get_friend("enemy")} or false})
end

---@param event EventData.on_script_trigger_effect
local function observe(event)
    if not game.simulation then return end
    if event.effect_id=="esir-qc-purge-simulation-visual" then visual=visual+1 end
    if event.effect_id==balance.ground_impact_effect then ground=ground+1 end
end

---@param tick MapTick
local function simulation_step(tick)
    assert(game.simulation,"Preview observer called outside an actual simulation")
    if tick<=2 then log("ESIR_PURGE_SIMULATION_HELPER_TICK "..tick) end
    if not witness and visual>=10 and ground>0 then
        local foam=assert(storage.ei.geothermal_purge_foam)
        local geology=assert(storage.ei.geothermal)
        assert(not geology.intro and not geology.intro_started,"Preview queued new-world reservoir discovery")
        assert(table_size(foam.entries)==1 and #foam.due.nodes==1,"Actual preview controller custody differs")
        local receipt={passed=true,
            run_id=config.run_id,input_hash=config.input_hash,simulation=true,
            visual_creations=visual,gameplay_impacts=ground,controller_entries=1,tick=tick,
            introductory_field_queued=false}
        log("ESIR_PURGE_TRUE_SIMULATION "..helpers.table_to_json(receipt))
        helpers.write_file("purge-simulation-witness.json",helpers.table_to_json(receipt),false)
        witness=true
    end
    if not witness and tick>=600 then
        local body=game.surfaces[1].find_entity("ei-geothermal-purge-turret",{0,0})
        helpers.write_file("purge-simulation-witness.json",helpers.table_to_json{
            passed=false,run_id=config.run_id,input_hash=config.input_hash,simulation=true,tick=tick,
            visual_creations=visual,gameplay_impacts=ground,
            body=body and {status=body.status,fluid=body.get_fluid_count("ei-geothermal-sterilant"),
                target=body.shooting_target and body.shooting_target.name} or false},false)
        witness=true
    end
end

---@param tick MapTick
local function step(tick)
    if game.simulation or complete or not game.players[1] then return end
    local player=game.players[1]
    if not started then
        started=tick
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=true
        return
    end
    if tick-started<60 then return end
    if not opened then
        player.open_factoriopedia_gui(prototypes.entity["ei-geothermal-purge-turret"])
        game.take_screenshot{player=player,by_player=player,resolution={1600,1000},
            path="geothermal-visual/purge-actual-factoriopedia-initial.png",show_gui=true,force_render=true}
        opened=tick
        return
    end
    if tick-opened<180 then return end
    local path="geothermal-visual/purge-actual-factoriopedia-after-180.png"
    game.take_screenshot{player=player,by_player=player,resolution={1600,1000},path=path,
        show_gui=true,force_render=true}
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{
        passed=true,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
        frames={{path="geothermal-visual/purge-actual-factoriopedia-initial.png",kind="actual-factoriopedia",tick=opened,
            entity="ei-geothermal-purge-turret"},
            {path=path,kind="actual-factoriopedia",tick=tick,entity="ei-geothermal-purge-turret"}},
        checks={{name="actual-factoriopedia-requested",passed=true}},
        scope="Actual encyclopedia window; host must also verify the true simulation controller witness"},false)
    complete=true
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe,
    simulation_step=simulation_step,simulation_probe=simulation_probe})
