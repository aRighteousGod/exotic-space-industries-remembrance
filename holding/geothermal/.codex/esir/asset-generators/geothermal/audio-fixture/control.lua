-- Private audio fixture; sole dispatcher. Contract: README.md#contract.
-- storage.geothermal_audio owns the isolated surface, controls and bounded log.
-- Emission requests exercise shipped native sounds, not production owner cadence.
---@class GeothermalAudioReviewConfig
---@field defer_rumble boolean
---@field collapse_filename string|nil Private candidate media, fixed at stage.
---@type GeothermalAudioReviewConfig
local config=require("audio-config")
local scenes=require("scenes")
local testing=script.test_arg=="geothermal-audio-review"
local death_checks=testing and require("death-checks")
-- Silent automated cases retain full request coverage; the interactive review
-- cannot select or emit a sound the user explicitly deferred.
local rumble_deferred=config.defer_rumble and not testing
local GUI="geothermal_audio_review"
local modes={"Geological rumble","Mantle pulse","Both ambient sounds","Bloom death","Entity presentation"}
local listeners={{0,8},{0,40},{-20,0},{20,0}}
local gains={1,0.5,0}
local cases={
    {count=1,gain=1},{count=2,gain=1},{count=3,gain=1},
    {count=3,gain=2},{count=3,gain=3},{count=1,gain=1,death=true},
    {count=3,gain=1,factory=true},
    {count=1,gain=1,scene="ei-geothermal-purge-turret"},
    {count=1,gain=1,scene="ei-geothermal-exchanger"},
    {count=1,gain=1,scene="ei-geothermal-binary-turbine"},
    {count=1,gain=1,scene="ei-mantle-bloom-scavenger"},
    {count=1,gain=1,scene="ei-mantle-bloom-carrier"},
    {count=1,gain=1,scene="ei-geothermal-sterile-barrier",interaction=true},
}

local function attest()
    local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
    local actual={startup={},global={}}
    for name,prototype in pairs(prototypes.mod_setting) do
        defaults[prototype.setting_type][name]=prototype.default_value
    end
    for name,value in pairs(settings.startup) do actual.startup[name]=value.value end
    for name,value in pairs(settings.global) do actual.global[name]=value.value end
    for name,enabled in pairs(config.expected_mods) do
        assert((script.active_mods[name]~=nil)==enabled,"Effective mod selection changed: "..name)
    end
    for name in pairs(script.active_mods) do
        assert(name=="core" or config.expected_mods[name],"Unexpected active mod: "..name)
    end
    helpers.write_file("native-setting-defaults.json",helpers.table_to_json{
        run_id=config.run_id,suite=config.suite,profile=config.profile,phase=config.phase,
        input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
    helpers.write_file("geothermal-audio-session-identity.json",helpers.table_to_json{
        run_id=config.run_id,input_hash=config.input_hash,active_mods=script.active_mods,settings=actual},false)
end

---@param name string
---@param value table
local function write(name,value)
    helpers.write_file(name,helpers.table_to_json(value),false)
end

local function refresh()
    local s=storage.geothermal_audio
    for _,player in pairs(game.players) do
        local root=player.gui.left[GUI]
        if root and root.valid then
            root.status.caption=(s.playing and "Playing" or "Stopped").." | "..modes[s.mode]..
                " | "..s.count.." source(s) | gain "..gains[s.gain].." | factory "..(s.factory and "on" or "off")
            root.entities.selected_index=s.selected_scene
        end
    end
end

---@param player LuaPlayer
local function panel(player)
    local old=player.gui.left[GUI]
    if old then old.destroy() end
    local root=player.gui.left.add{type="frame",name=GUI,direction="vertical",caption="Geothermal audio review"}
    root.style.top_margin=160
    for i,label in ipairs(modes) do
        root.add{type="button",caption=label,tags={parent_gui=GUI,mode=i},
            enabled=not (rumble_deferred and (i==1 or i==3))}
    end
    if rumble_deferred then root.add{type="label",caption="Geological rumble is deferred for this review."} end
    local items={}
    for _,row in ipairs(prototypes.mod_data["geothermal-audio-review-audit"].data.scenes) do
        items[#items+1]=row.name
    end
    root.add{type="drop-down",name="entities",items=items,
        selected_index=storage.geothermal_audio.selected_scene,tags={parent_gui=GUI,action="scene"}}
    for _,row in ipairs({{{"Start / Stop","play"},{"1 / 2 / 3 sources","count"}},
        {{"Near / Far / Left / Right","listener"},{"Gain 1 / 0.5 / 0","gain"}},
        {{"Factory noise on / off","factory"}},
        {{"Open / close entity","open"},{"Native death","death"},{"Reset entity","reset"}}}) do
        local flow=root.add{type="flow"}
        for _,button in ipairs(row) do
            flow.add{type="button",caption=button[1],tags={parent_gui=GUI,action=button[2]}}
        end
    end
    local interactions=root.add{type="flow"}
    for _,button in ipairs{{"Repair barrier","repair"},{"Mine barrier","mine"},{"Stop interaction","stop-interaction"},{"Damage / hit effect","hit"}} do
        interactions.add{type="button",caption=button[1],tags={parent_gui=GUI,action=button[2]}}
    end
    root.add{type="button",caption="Hit into water",tags={parent_gui=GUI,action="water-hit"}}
    root.add{type="label",name="status",caption="Stopped"}
    root.add{type="label",caption="Stop prevents new requests; current tails can last 6 seconds."}
    root.add{type="label",caption="Gain: ambient only. Source count: ambient/root requests only."}
    root.add{type="label",caption="Entity mode uses shipped scenes. Open/close requires an entity GUI."}
    root.add{type="label",caption="This scene tests native mixing, not production colony or incident timing."}
    refresh()
end

---@param player LuaPlayer
local function stop_interaction(player)
    player.repair_state={repairing=false,position=player.position}
    player.mining_state={mining=false}
end

---@param player LuaPlayer
---@param action string
local function start_interaction(player,action)
    local s=storage.geothermal_audio;local scene=s.scene
    if not scene or not scene.body.valid or scene.row.name~="ei-geothermal-sterile-barrier" then
        player.print("Select a live Sterile Barrier in Entity presentation; Reset entity after mining.");return
    end
    stop_interaction(player)
    local body=scene.body
    assert(player.teleport({body.position.x,body.position.y+3},scene.surface))
    player.opened=nil
    player.update_selected_entity(body.position)
    assert(player.selected==body,"Native barrier selection failed")
    if action=="repair" then
        body.health=math.max(1,body.max_health*0.25)
        scene.metrics.repair_health_start=body.health
        assert(player.clear_cursor() and player.cursor_stack.set_stack{name="repair-pack",count=1})
        player.repair_state={repairing=true,position=body.position}
    else
        assert(player.clear_cursor())
        player.mining_state={mining=true,position=body.position}
    end
end

---@param player LuaPlayer
local function water_hit(player)
    local scene=storage.geothermal_audio.scene
    if not scene then return end
    local effect=scene.row.damaged_trigger_effect
    assert(effect and effect.type=="create-entity","Hit family no longer uses a single native effect")
    local tiles={}
    for x=9,15 do for y=-6,0 do tiles[#tiles+1]={name="water",position={x,y}} end end
    scene.surface.set_tiles(tiles)
    assert(player.teleport({10,3},scene.surface))
    -- Native explosion/particles on water, to hear conditional landing sounds.
    -- This auditions the exact effect, not its ordinary damage-filter cadence.
    assert(scene.surface.create_entity{name=effect.entity_name,position={12,-3}})
    scene.metrics.water_hits=scene.metrics.water_hits+1
end

---@param player LuaPlayer
local function position_player(player)
    local s=storage.geothermal_audio
    player.cheat_mode=true -- Suppress the dependency welcome in this private fixture.
    if player.controller_type==defines.controllers.cutscene then player.exit_cutscene() end
    if not player.character then
        player.set_controller{type=defines.controllers.god}
        assert(player.create_character(),"Listener character creation failed")
    end
    player.set_controller{type=defines.controllers.character,character=player.character}
    stop_interaction(player)
    local surface=s.mode==5 and s.scene and s.scene.surface or s.surface
    assert(player.teleport(listeners[s.listener],surface),"Listener teleport failed")
    player.character.destructible=false
    player.force.chart(surface,{{-64,-64},{64,64}})
    player.zoom=1
    panel(player)
end

---@param index integer
---@param tick uint
local function select_scene(index,tick)
    local s=storage.geothermal_audio
    for _,player in pairs(game.players) do
        stop_interaction(player)
        player.opened=nil
        assert(player.teleport(listeners[s.listener],s.surface))
    end
    s.selected_scene=index
    local row=assert(prototypes.mod_data["geothermal-audio-review-audit"].data.scenes[index])
    s.scene=scenes.create(row,tick)
    scenes.set_running(s.scene,s.playing,tick)
    for _,player in pairs(game.players) do position_player(player) end
end

---@param tick uint
local function record_controls(tick)
    local s=storage.geothermal_audio
    local record={event="controls",run_id=config.run_id,input_hash=config.input_hash,tick=tick,
        mode=modes[s.mode],count=s.count,gain=gains[s.gain],listener=listeners[s.listener],
        factory=s.factory,playing=s.playing,audible_playback_verified=false}
    record.rumble_deferred=rumble_deferred or false
    record.requests=s.requests
    if s.scene then
        record.entity=s.scene.row.name;record.entity_metrics=s.scene.metrics
        record.entity_running=s.scene.running
    end
    write("geothermal-audio-controls.json",record)
    helpers.write_file("geothermal-audio-controls.jsonl",helpers.table_to_json(record).."\n",true)
    refresh()
end

---@param tick uint
local function enter_case(tick)
    local s=storage.geothermal_audio
    local spec=cases[s.case_index]
    s.mode=spec.scene and 5 or spec.death and 4 or 3;s.count=spec.count;s.gain=spec.gain;s.factory=spec.factory or false
    s.playing=true;s.started=tick;s.next_rumble=tick;s.next_pulse=tick;s.next_death=tick
    s.requests={rumble=0,pulse=0,death=0};s.request_gains={}
    s.products_before={}
    for i,machine in ipairs(s.machines) do s.products_before[i]=machine.products_finished end
    if spec.scene then
        for index,row in ipairs(prototypes.mod_data["geothermal-audio-review-audit"].data.scenes) do
            if row.name==spec.scene then select_scene(index,tick);break end
        end
        assert(s.scene and s.scene.row.name==spec.scene,"Missing audio scene")
    end
end

local function init()
    attest()
    local surface=game.create_surface("geothermal-audio-review",{width=160,height=160,autoplace_controls={}})
    surface.request_to_generate_chunks({0,0},3);surface.force_generate_chunk_requests()
    for _,entity in pairs(surface.find_entities()) do if entity.valid then entity.destroy() end end
    local tiles={}
    for x=-64,63 do for y=-64,63 do tiles[#tiles+1]={name="lab-dark-1",position={x,y}} end end
    surface.set_tiles(tiles);surface.always_day=true;surface.peaceful_mode=true
    local s={surface=surface,mode=rumble_deferred and 2 or 1,count=1,gain=1,listener=1,factory=false,playing=false,selected_scene=1,
        machines={},requests={rumble=0,pulse=0,death=0},request_gains={},results={}}
    storage.geothermal_audio=s
    -- Like the shipped processor previews, the masking factory needs an enabled
    -- recipe and a real power network, independent of the private force's research.
    game.forces.player.recipes["iron-gear-wheel"].enabled=true
    assert(surface.create_entity{name="substation",position={0,2},force="player"})
    local supply=assert(surface.create_entity{name="electric-energy-interface",position={0,-2},force="player"})
    supply.power_usage=0;supply.power_production=10000000;supply.electric_buffer_size=10000000
    for _,x in ipairs{-6,0,6} do
        local machine=assert(surface.create_entity{name="assembling-machine-3",position={x,6},force="player"})
        machine.set_recipe("iron-gear-wheel");machine.disabled_by_script=true
        assert(machine.get_recipe() and machine.get_recipe().name=="iron-gear-wheel")
        s.machines[#s.machines+1]=machine
    end
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true)
    end
    write("geothermal-audio-prototypes.json",prototypes.mod_data["geothermal-audio-review-audit"].data)
    if testing then
        death_checks.begin(game.tick)
        s.death_checks_due=game.tick+2
        s.case_index=1;enter_case(game.tick)
    end
    for _,player in pairs(game.players) do position_player(player) end
end

---@param tick uint
local function emit(tick)
    local s=storage.geothermal_audio
    if not s.playing then return end
    for _,spec in ipairs{{key="rumble",name="geological-rumble",period=300,mode=1},
        {key="pulse",name="mantle-pulse",period=360,mode=2}} do
        if not (rumble_deferred and spec.key=="rumble") and
            (s.mode==spec.mode or s.mode==3) and tick>=(s["next_"..spec.key] or tick) then
            s["next_"..spec.key]=tick+spec.period
            if gains[s.gain]>0 then
                for i=1,s.count do
                    s.surface.play_sound{path="ei-geothermal-"..spec.name,
                        position={(i-(s.count+1)/2)*6,-8},volume_modifier=gains[s.gain]}
                    s.requests[spec.key]=s.requests[spec.key]+1
                    s.request_gains[tostring(gains[s.gain])]=true
                end
            end
        end
    end
    if s.mode==4 and tick>=(s.next_death or tick) then
        s.next_death=tick+180
        for i=1,s.count do
            local body=assert(s.surface.create_entity{name="ei-mantle-bloom-root",position={(i-(s.count+1)/2)*8,-8},force="enemy"})
            assert(body.die("player"),"Native Bloom death failed")
            s.requests.death=s.requests.death+1
        end
    end
end

script.on_init(init)
script.on_event(defines.events.on_player_created,function(event)
    position_player(game.get_player(event.player_index))
    storage.geothermal_audio.listener_due=event.tick+60
end)
script.on_event(defines.events.on_gui_click,function(event)
    local element=event.element
    if not element or not element.valid or element.tags.parent_gui~=GUI then return end
    local s=storage.geothermal_audio
    local tags=element.tags
    if tags.mode then
        if rumble_deferred and (tags.mode==1 or tags.mode==3) then return end
        scenes.set_running(s.scene,false,event.tick)
        s.mode=tags.mode
        if s.mode==5 then select_scene(s.selected_scene,event.tick)
        else for _,player in pairs(game.connected_players) do position_player(player) end end
    elseif tags.action=="play" then
        s.playing=not s.playing
        if s.mode==5 then scenes.set_running(s.scene,s.playing,event.tick) end
    elseif tags.action=="count" then s.count=s.count%3+1
    elseif tags.action=="gain" then s.gain=s.gain%3+1
    elseif tags.action=="factory" then s.factory=not s.factory
    elseif tags.action=="reset" and s.mode==5 then select_scene(s.selected_scene,event.tick)
    elseif tags.action=="death" and s.mode==5 then scenes.kill(s.scene)
    elseif tags.action=="repair" or tags.action=="mine" then
        if s.mode==5 then start_interaction(game.get_player(event.player_index),tags.action) end
    elseif tags.action=="stop-interaction" then stop_interaction(game.get_player(event.player_index))
    elseif tags.action=="water-hit" and s.mode==5 then water_hit(game.get_player(event.player_index))
    elseif tags.action=="hit" and s.mode==5 and s.scene and s.scene.body.valid then
        local body=s.scene.body
        body.health=body.max_health
        body.damage(math.min(50,body.max_health/4),game.forces.player,"physical")
    elseif tags.action=="open" and s.mode==5 and s.scene and s.scene.body.valid then
        local player=game.get_player(event.player_index)
        local kind=s.scene.row.kind
        if kind=="assembling-machine" or kind=="generator" or kind=="fluid-turret" then
            if player.opened==s.scene.body then player.opened=nil else player.opened=s.scene.body end
        else player.print("This body has no ordinary entity GUI; interaction audio is not applicable here.") end
    elseif tags.action=="listener" then
        s.listener=s.listener%#listeners+1
        for _,player in pairs(game.connected_players) do position_player(player) end
    end
    -- Preserve in-flight tails; changing controls schedules a fresh next-tick request.
    s.next_rumble=event.tick+1;s.next_pulse=event.tick+1;s.next_death=event.tick+1
    record_controls(event.tick)
end)
script.on_event(defines.events.on_player_repaired_entity,function(event)
    local s=storage.geothermal_audio
    if s.scene and event.entity==s.scene.body then
        local metrics=s.scene.metrics
        metrics.repair_events=metrics.repair_events+1;metrics.repair_health_end=event.entity.health
        if metrics.repair_events==1 then record_controls(event.tick) end
    end
end)
script.on_event(defines.events.on_player_mined_entity,function(event)
    local s=storage.geothermal_audio
    if s.scene and event.entity==s.scene.body then
        s.scene.metrics.mined_events=s.scene.metrics.mined_events+1
        stop_interaction(game.get_player(event.player_index));record_controls(event.tick)
    end
end)
script.on_event(defines.events.on_gui_selection_state_changed,function(event)
    local element=event.element
    if not element or not element.valid or element.tags.parent_gui~=GUI or element.tags.action~="scene" then return end
    local s=storage.geothermal_audio
    s.selected_scene=element.selected_index
    if s.mode==5 then select_scene(s.selected_scene,event.tick) end
    record_controls(event.tick)
end)
script.on_event(defines.events.on_tick,function(event)
    local s=storage.geothermal_audio
    if s.death_checks_due and event.tick>=s.death_checks_due then
        s.death_checks=death_checks.finish();s.death_checks_due=nil
    end
    if s.listener_due and event.tick>=s.listener_due then
        s.listener_due=nil
        for _,player in pairs(game.connected_players) do position_player(player) end
    end
    for _,machine in ipairs(s.machines) do
        assert(machine.valid,"Factory fixture machine disappeared")
        machine.disabled_by_script=not s.factory
        if s.factory then
            if event.tick%30==0 then
                machine.get_output_inventory().clear()
                for _,ingredient in ipairs(machine.get_recipe().ingredients) do
                    assert(ingredient.type=="item","Factory recipe gained a fluid ingredient")
                    machine.insert{name=ingredient.name,count=ingredient.amount*20}
                end
            end
        end
    end
    if testing and s.case_index and cases[s.case_index].scene then
        local elapsed=event.tick-s.started
        if cases[s.case_index].interaction then
            local player=assert(game.get_player(1))
            if elapsed==60 then start_interaction(player,"repair") end
            if elapsed==240 then stop_interaction(player) end
            if elapsed==300 then start_interaction(player,"mine") end
            if elapsed==480 then water_hit(player) end
        elseif elapsed==480 and s.scene.row.kind~="unit" then scenes.set_running(s.scene,false,event.tick)
        elseif elapsed==600 then
            if s.scene.row.kind=="unit" then scenes.kill(s.scene) else scenes.set_running(s.scene,true,event.tick) end
        end
    end
    scenes.tick(s.scene,event.tick)
    if testing and s.case_index and event.tick-s.started>=720 then
        local spec=cases[s.case_index]
        local expected=spec.scene and {rumble=0,pulse=0,death=0} or spec.death and {rumble=0,pulse=0,death=4} or
            {rumble=spec.gain==3 and 0 or 3*spec.count,pulse=spec.gain==3 and 0 or 2*spec.count,death=0}
        local passed=true
        for key,value in pairs(expected) do passed=passed and s.requests[key]==value end
        local products,factory_states={},{}
        for i,machine in ipairs(s.machines) do
            products[i]=machine.products_finished-s.products_before[i]
            factory_states[i]={status=machine.status,energy=machine.energy,progress=machine.crafting_progress,
                recipe_enabled=machine.force.recipes["iron-gear-wheel"].enabled}
            passed=passed and (not spec.factory or products[i]>0)
        end
        local metrics
        if spec.scene then
            metrics={}
            for key,value in pairs(s.scene.metrics) do metrics[key]=value end
            local kind=s.scene.row.kind
            if spec.interaction then
                passed=passed and metrics.repair_events>0 and metrics.mined_events==1
                    and metrics.repair_health_end>metrics.repair_health_start and not s.scene.body.valid and metrics.water_hits==1
            elseif kind=="unit" then passed=passed and metrics.damage>0 and metrics.movement>0.1 and metrics.deaths==1
            else
                passed=passed and metrics.starts==2 and metrics.stops==1
                    and metrics.idle_samples>=60 and metrics.idle_product_changes==0
                    and metrics.idle_generation_peak==0 and metrics.idle_shooting_samples==0
                if kind=="fluid-turret" then passed=passed and metrics.damage>0 and metrics.damage_after_restart>0
                elseif kind=="generator" then passed=passed and metrics.generation_peak>0 and metrics.generation_after_restart>0
                elseif kind=="assembling-machine" then passed=passed and metrics.products>0 and metrics.craft_advances_after_restart>0 end
            end
            scenes.set_running(s.scene,false,event.tick)
        end
        s.results[#s.results+1]={case=s.case_index,requests=s.requests,expected=expected,
            request_gains=s.request_gains,products=products,factory_states=factory_states,
            passed=passed,scene=spec.scene,scene_metrics=metrics}
        s.case_index=s.case_index+1
        if s.case_index>#cases then
            for _,row in ipairs(s.results) do passed=passed and row.passed end
            for _,row in ipairs(assert(s.death_checks)) do passed=passed and row.passed end
            s.case_index=nil;s.playing=false;s.factory=false
            write("geothermal-audio-native.json",{run_id=config.run_id,input_hash=config.input_hash,
                engine_version=script.active_mods.base,complete=true,passed=passed,results=s.results,
                death_checks=s.death_checks,
                active_mods=script.active_mods,
                audible_playback_verified=false,production_owner_cadence_verified=false})
            script.finish_test(passed)
            return
        end
        enter_case(event.tick)
    end
    emit(event.tick)
end)
