-- Private eight-bearing native comparison; no production scheduling or state.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks,creations={},{},{},{}
local trace=config.parameters.foam_orientation_trace
local ages=trace and {7,15} or {1,3,7,15,45,95}
local start_tick,round_start,done
local round=1
local observations={}
local arrivals={}
local pending_orientation={}

local function entity_info(entity)
    if not ei_lib.entity_check(entity) then return nil end
    return {name=entity.name,type=entity.type,orientation=entity.orientation,
        position={x=entity.position.x,y=entity.position.y}}
end

---@param event EventData.on_script_trigger_effect
local function observe(event)
    local arrival_mode,arrival_role=string.match(event.effect_id,"^esir%-qc%-purge%-arrival%-(%d+)%-(%a+)$")
    if arrival_mode then
        arrivals[#arrivals+1]={mode=tonumber(arrival_mode),role=arrival_role,tick=event.tick,round=round,
            source_position=event.source_position,target_position=event.target_position,
            source=entity_info(event.source_entity),target=entity_info(event.target_entity),
            cause=entity_info(event.cause_entity)}
        return
    end
    local mode,role=string.match(event.effect_id,"^esir%-qc%-purge%-oriented%-(%d+)%-(%a+)$")
    if not mode then return end
    mode=tonumber(mode)
    -- Creation effects expose the new explosion entity; native2.1.24 may omit
    -- both positional fields. Never substitute the turret/struck body here.
    local entity=ei_lib.get_valid_entity(event.target_entity)
    if not entity or entity.name~=event.effect_id then entity=ei_lib.get_valid_entity(event.source_entity) end
    assert(entity and entity.type=="explosion" and entity.name==event.effect_id,
        "Creation observer must identify the new private explosion")
    local position=entity.position
    local scene
    for _,candidate in ipairs(scenes) do
        if candidate.mode==mode and math.abs(candidate.target.position.x-position.x)<1
            and math.abs(candidate.target.position.y-position.y)<1 then scene=candidate;break end
    end
    assert(scene,"Unmapped scripted landing observation")
    local before=entity.orientation
    scene.observed[role]=scene.observed[role]+1
    if role=="initial" and not scene.first_impact then scene.first_impact=event.tick end
    observations[#observations+1]={mode=mode,role=role,heading=scene.heading,round=round,tick=event.tick,
        position=position,orientation=entity.orientation,orientation_before=before,
        orientation_source="native-creation",
        source=entity_info(event.source_entity),target=entity_info(event.target_entity)}
    if trace then pending_orientation[#pending_orientation+1]={entity=entity,row=observations[#observations]} end
end

---@param event EventData.on_trigger_created_entity
local function created(event)
    if not ei_lib.entity_check(event.entity) then return end
    local mode,role=string.match(event.entity.name,"^esir%-qc%-purge%-oriented%-(%d+)%-(%a+)$")
    if not mode then return end
    mode=tonumber(mode)
    local position=event.entity.position
    local scene
    for _,candidate in ipairs(scenes) do
        if candidate.mode==mode and math.abs(candidate.target.position.x-position.x)<1
            and math.abs(candidate.target.position.y-position.y)<1 then scene=candidate;break end
    end
    assert(scene,"Unmapped native landing creation")
    scene.counts[role]=scene.counts[role]+1
    if role=="initial" and not scene.first_impact then scene.first_impact=event.tick end
    local source=ei_lib.get_valid_entity(event.source)
    creations[#creations+1]={mode=mode,role=role,heading=scene.heading,round=round,tick=event.tick,
        position={x=position.x,y=position.y},orientation=event.entity.orientation,
        source=source and {name=source.name,type=source.type,orientation=source.orientation,
            position={x=source.position.x,y=source.position.y}},
        expected_incoming=scene.heading/8}
end

---@param tick uint64
local function step(tick)
    local player=game.players[1]
    if not player or done then return end
    for index=#pending_orientation,1,-1 do
        local pending=pending_orientation[index]
        if tick>pending.row.tick then
            pending.row.after_creation_tick=tick
            pending.row.after_creation_entity=entity_info(pending.entity)
            table.remove(pending_orientation,index)
        end
    end
    if not start_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false;player.game_view_settings.show_entity_info=false
        local surface=game.create_surface("geothermal-purge-orientation",{width=512,height=256,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},9);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for mode=1,3 do for heading=0,7 do
            local position={x=(heading-3.5)*48,y=(mode-2)*64}
            local tiles={}
            for x=position.x-20,position.x+20 do for y=position.y-20,position.y+20 do
                tiles[#tiles+1]={name="grass-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-oriented-"..mode,
                position=position,direction=heading*2,force=player.force})
            position=body.position
            local yaw=heading*math.pi/4
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={position.x+math.sin(yaw)*10,position.y-math.cos(yaw)*10},snap_to_grid=false})
            scenes[#scenes+1]={mode=mode,heading=heading,body=body,target=target,sample=1,
                counts={initial=0,recurring=0},observed={initial=0,recurring=0},damage=0}
        end end
        player.force.chart(surface,{{-256,-128},{256,128}})
        start_tick=tick;round_start=tick+30;return
    end
    local all_captured=true
    for _,scene in ipairs(scenes) do
        local body,target=scene.body,scene.target
        assert(ei_lib.entity_check(body) and ei_lib.entity_check(target),"Orientation fixture lost an entity")
        scene.damage=scene.damage+math.max(0,target.max_health-target.health)
        target.health=target.max_health
        -- Retain a longer native supply window after the selected pictures so
        -- each bearing exercises the probabilistic recurring cosmetic action.
        local firing=tick>=round_start and (not scene.first_impact or tick-scene.first_impact<=220)
        if firing then body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        else for index=1,body.fluids_count do body.remove_fluid(index,10000) end end
        if scene.sample<=#ages then
            all_captured=false
            if tick-round_start>=500 then
                local states={}
                for _,candidate in ipairs(scenes) do
                    states[#states+1]={mode=candidate.mode,heading=candidate.heading,damage=candidate.damage,
                        counts=candidate.counts,observed=candidate.observed,first_impact=candidate.first_impact,
                        status=candidate.body.status,active=candidate.body.active,
                        target=entity_info(candidate.body.shooting_target),fluid=candidate.body.get_fluid_contents()}
                end
                log("ESIR_ORIENTATION_TIMEOUT "..helpers.table_to_json{states=states,creations=creations,observations=observations})
                error("Orientation fixture did not reach every impact; state retained in log")
            end
            if scene.first_impact then
                local age=tick-scene.first_impact
                assert(age<=ages[scene.sample],"Missed exact native impact age")
                if age==ages[scene.sample] then
                    local p,t=body.position,target.position
                    local path=string.format("geothermal-visual/orientation-%d-%d-%d-%03d.png",scene.mode,scene.heading,round,age)
                    local dimensions=trace and {800,800} or {1200,1200}
                    local zoom=trace and .75 or 1
                    game.take_screenshot{player=player,surface=body.surface,position={(p.x+t.x)/2,(p.y+t.y)/2},
                        resolution=dimensions,zoom=zoom,path=path,show_gui=false,show_entity_info=false,
                        daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
                    frames[#frames+1]={path=path,kind="orientation",mode=scene.mode,heading=scene.heading,
                        round=round,sample=scene.sample-1,tick=tick,first_impact_tick=scene.first_impact,
                        impact_age=age,source_position={x=p.x,y=p.y},target_position={x=t.x,y=t.y},
                        expected_incoming=scene.heading/8,counts=table.deepcopy(scene.counts)}
                    frames[#frames].resolution=dimensions;frames[#frames].zoom=zoom
                    checks[#checks+1]={name=path.."-native-target-and-age",passed=body.shooting_target==target
                        and scene.damage>0 and age==ages[scene.sample]}
                    scene.sample=scene.sample+1
                end
            end
        end
    end
    if not all_captured then return end
    for _,scene in ipairs(scenes) do
        if tick-scene.first_impact<340 then return end
    end
    for _,scene in ipairs(scenes) do
        checks[#checks+1]={name=string.format("mode-%d-heading-%d-round-%d-arrivals",scene.mode,scene.heading,round),
            passed=scene.observed.initial>0 and scene.observed.recurring>0,
            counts=table.deepcopy(scene.counts),observed=table.deepcopy(scene.observed)}
    end
    if round==1 then
        round=2;round_start=tick+30
        for _,scene in ipairs(scenes) do
            scene.sample=1;scene.first_impact=nil;scene.counts={initial=0,recurring=0}
            scene.observed={initial=0,recurring=0};scene.damage=0
        end
        return
    end
    local passed=#frames==3*8*2*#ages
    for _,check in ipairs(checks) do passed=passed and check.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
        input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
        creations=creations,observations=observations,arrivals=arrivals,diagnostic_axis=trace,
        modes={{rotate=false,correct_rotation=false,rotate_shift=false},
            {rotate=true,correct_rotation=false,rotate_shift=true},
            {rotate=true,correct_rotation=true,rotate_shift=true}},
        scope="Private native incoming-orientation comparison: eight bearings, two bursts, first/recurring observations; appearance and orientation acceptance require frame review"},false)
    done=true
end
remote.add_interface("esir-geothermal-visual",{step=step,created=created,observe=observe})
