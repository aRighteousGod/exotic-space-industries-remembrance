-- Private continuous aiming witness. A native commanded unit crosses north,
-- including the head atlas wrap, while the supplied turret tracks and fires.
-- Fixture healing maintains the target; movement and aiming stay native.
local config=require("__esir-qc-native-tests__.fixture-config")
local frames,checks,launches={}, {}, {}
local state={damage=0,supplied=0,removed=0,sample=0,heads={},maximum_displacement=0,cosmetic_counts={initial=0,recurring=0}}
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end
---@param event EventData.on_script_trigger_effect
local function observe(event)
    local role=string.match(event.effect_id,"^esir%-qc%-purge%-moving%-(%a+)$")
    if role=="initial" or role=="recurring" then
        state.cosmetic_counts[role]=state.cosmetic_counts[role]+1
        return
    end
    if event.effect_id~="esir-qc-purge-moving-launch" or not ei_lib.entity_check(event.source_entity)
        or not event.source_position then return end
    launches[#launches+1]={tick=event.tick,position=event.source_position,
        orientation=event.source_entity.orientation,target=state.target and state.target.valid and state.target.position or nil}
end
---@param tick MapTick
local function step(tick)
    if state.complete or not game.players[1] then return end
    if not state.start then
        state.start=tick
        local player=game.players[1]
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-native-moving",{width=96,height=96,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        state.surface=surface
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        local tiles={}
        for x=-32,32 do for y=-32,32 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
        surface.set_tiles(tiles);player.force.chart(surface,{{-48,-48},{48,48}})
        player.teleport({0,-5},surface)
        state.turret=assert(surface.create_entity{name="ei-geothermal-purge-turret",position={0,0},force="player",
            direction=defines.direction.north})
        state.target=assert(surface.create_entity{name="ei-mantle-bloom-carrier",position={-4,-10},force="enemy"})
        state.waypoint=4
        state.target.commandable.set_command{type=defines.command.go_to_location,destination={4,-10},
            radius=.25,distraction=defines.distraction.none}
        state.first_position=state.target.position
        state.next_capture=tick+60
        return
    end
    assert(state.target.valid,"Moving target died before fixture healing")
    local damage=state.target.max_health-state.target.health
    state.damage=state.damage+damage
    if damage>0 then state.last_damage=tick end
    state.target.health=state.target.max_health
    if state.sample<96 then
        state.supplied=state.supplied+state.turret.insert_fluid{name="ei-geothermal-sterilant",amount=100}
    else
        for index=1,state.turret.fluids_count do
            local removed=state.turret.remove_fluid(index,10000)
            state.removed=state.removed+(removed and removed.amount or 0)
        end
    end
    local position=state.target.position
    state.maximum_displacement=math.max(state.maximum_displacement,math.abs(position.x-state.first_position.x))
    if math.abs(position.x-state.waypoint)<.35 then
        state.waypoint=-state.waypoint
        state.target.commandable.set_command{type=defines.command.go_to_location,
            destination={state.waypoint,-10},radius=.25,distraction=defines.distraction.none}
    end
    local angle=state.turret.orientation*math.pi*2
    local head=math.floor((math.atan2(math.sin(angle)/math.sqrt(2),math.cos(angle))%(2*math.pi))*64/(2*math.pi)+.5)%64
    state.heads[head]=true
    if tick<state.next_capture then return end
    local path="geothermal-visual/purge-moving-"..string.format("%03d",state.sample)..".png"
    game.take_screenshot{player=game.players[1],surface=state.surface,position={0,-5},resolution={800,640},
        zoom=1.2,path=path,show_gui=false,show_entity_info=false,daytime=0,
        anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,kind="foam-moving",sample=state.sample,tick=tick,
        phase=state.sample<96 and "firing" or "clearing",
        position=position,orientation=state.turret.orientation,head_frame=head,damage=state.damage,
        supplied=state.supplied,removed=state.removed,remaining=state.turret.get_fluid_count("ei-geothermal-sterilant"),
        latest_launch=launches[#launches],cosmetic_counts=table.deepcopy(state.cosmetic_counts)}
    if state.sample<96 then check(path.."-native-tracking",state.turret.shooting_target==state.target) end
    state.sample=state.sample+1;state.next_capture=tick+4
    if state.sample==128 then
        check("real-commanded-movement",state.maximum_displacement>.5,state.maximum_displacement)
        check("atlas-wrap-observed",state.heads[63] and state.heads[0] and state.heads[1])
        check("multiple-native-heads",table_size(state.heads)>=6,table_size(state.heads))
        check("native-stream-hit-moving-target",state.damage>0,state.damage)
        check("native-launch-events",#launches>0,#launches)
        check("native-fluid-debit",state.supplied-state.removed-state.turret.get_fluid_count("ei-geothermal-sterilant")>0)
        check("native-clearing-tail",state.last_damage and tick-state.last_damage>=60
            and state.turret.get_fluid_count("ei-geothermal-sterilant")==0)
        check("native-initial-and-recurring-births",state.cosmetic_counts.initial>0 and state.cosmetic_counts.recurring>0)
        local passed=#frames==128
        for _,entry in ipairs(checks) do passed=passed and entry.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,launches=launches,
            cosmetic_counts=state.cosmetic_counts,
            scope="Native commanded unit, continuous aiming across atlas wrap and real stream hits; fixture supplies and heals"},false)
        state.complete=true
    end
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
