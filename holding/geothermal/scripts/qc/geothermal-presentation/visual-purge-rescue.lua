-- Private native rescue witness. Contact is explicitly prepared through the
-- Bloom owner. The supplied cannon must destroy the real registered cocoon.
-- Original machine identity, recipe, inventory and flags survive the attack.
local config=require("__esir-qc-native-tests__.fixture-config")
local bloom=require("scripts/control/mantle-bloom")
local balance=require("lib/geothermal-config")
local frames,checks={},{}
local state={trace={},damage={}}
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end
---@param event EventData.on_entity_damaged
local function damaged(event)
    if not state.turret or not ei_lib.entity_check(event.cause) or event.cause~=state.turret then return end
    local id=ei_lib.get_entity_unit_number(event.entity)
    if not id or (id~=state.cocoon_id and id~=state.patch_id and id~=state.control_id) then return end
    local samples=state.damage[id] or {}
    samples[#samples+1]={tick=event.tick,original=event.original_damage_amount,final=event.final_damage_amount,
        health=event.final_health,cause=event.cause.unit_number}
    state.damage[id]=samples
end
local function capture(phase,tick)
    local path="geothermal-visual/purge-rescue-"..phase..".png"
    game.take_screenshot{player=game.players[1],surface=state.surface,position={-3,0},
        resolution={800,640},zoom=1.5,path=path,show_gui=false,show_entity_info=false,
        daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    local entry=bloom.state().encasements[state.identity]
    frames[#frames+1]={path=path,kind="native-rescue",phase=phase,tick=tick,
        machine_id=state.identity,machine_valid=state.machine.valid,
        encased=entry~=nil,cocoon_valid=state.cocoon.valid,
        first_impact_tick=state.first_impact,rescued_tick=state.rescued,
        supplied_sterilant=state.supplied,remaining_sterilant=state.turret.get_fluid_count("ei-geothermal-sterilant")}
end
---@param tick MapTick
local function step(tick)
    if state.complete or not game.players[1] or tick<balance.contact_ticks then return end
    if not state.start then
        state.start=tick
        local player=game.players[1]
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        -- Use the initialized Nauvis surface. Generic surfaces deliberately
        -- remain protected by the terrain owner and cannot admit a colony.
        local surface=player.surface
        assert(surface.planet and surface.planet.name=="nauvis")
        state.surface=surface
        surface.request_to_generate_chunks({0,0},3);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-64,-64},{64,64}}}) do entity.destroy() end
        surface.destroy_decoratives{area={{-64,-64},{64,64}}}
        local tiles={}
        for x=-48,48 do for y=-32,32 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
        surface.set_tiles(tiles)
        player.force.chart(surface,{{-64,-64},{64,64}})
        player.teleport({-3,0},surface)
        local machine=assert(surface.create_entity{name="assembling-machine-2",position={0,0},force="player"})
        state.machine=machine;state.identity=machine.unit_number
        machine.set_recipe("iron-gear-wheel")
        machine.get_inventory(defines.inventory.crafter_input).insert{name="iron-plate",count=20}
        state.recipe=machine.get_recipe().name
        state.items=machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")
        state.quality=machine.quality.name;state.machine_health=machine.health
        state.disabled=machine.disabled_by_script;state.minable=machine.minable_flag
        -- Root is outside cannon range. One owned contact patch beside the
        -- assembler prepares the rescue case without waiting for random spread.
        local colony=assert(bloom.release(surface,{x=30,y=0},game.forces.player,tick,24e6))
        local patch=assert(bloom.qc.spawn(colony,"blight",{x=1.5,y=.5},1,tick))
        state.patch_id=patch.unit_number
        local key="1:0"
        colony.cell_order[#colony.cell_order+1]=key
        colony.cells[key]={entity=patch,root=next(colony.roots),index=#colony.cell_order}
        colony.occupied=colony.occupied+1
        bloom.state().members[patch.unit_number].cell=key
        bloom.contact(machine,colony,tick)
        bloom.state().encasements[state.identity].started=tick-balance.contact_ticks
        bloom.contact(machine,colony,tick)
        local entry=assert(bloom.state().encasements[state.identity])
        state.cocoon=assert(entry.cocoon)
        state.cocoon_id=state.cocoon.unit_number
        state.control=assert(surface.create_entity{name="ei-mantle-bloom-node",position={3,0},force=balance.force_name})
        state.control_id=state.control.unit_number
        state.neutral=assert(surface.create_entity{name="steel-chest",position={2.5,2.5},force="neutral"})
        state.neutral_health=state.neutral.health
        check("prepared-real-cocoon",state.cocoon.valid and machine.disabled_by_script and not machine.minable_flag)
        state.cocoon_health=state.cocoon.health
        state.turret=assert(surface.create_entity{name="ei-geothermal-purge-turret",position={-9,0},
            direction=defines.direction.east,force="player"})
        local root=bloom.state().members[next(colony.roots)].entity
        local dx,dy=root.position.x-state.turret.position.x,root.position.y-state.turret.position.y
        check("root-outside-cannon-range",dx*dx+dy*dy>state.turret.prototype.attack_parameters.range^2)
        state.supplied=0
        capture("encased",tick)
        return
    end
    if tick==state.start+1 then
        state.supplied=state.turret.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        check("accepted-native-sterilant",state.supplied>0,state.supplied)
    end
    if (tick-state.start)%60==0 then
        local target=state.turret.shooting_target
        local nearest=state.surface.find_nearest_enemy{position=state.turret.position,
            max_distance=18,force=state.turret.force}
        local fluid={}
        for index=1,state.turret.fluids_count do fluid[index]=state.turret.get_fluid(index) or false end
        state.trace[#state.trace+1]={tick=tick,status=state.turret.status,active=state.turret.active,
            disabled=state.turret.disabled_by_script,fluid=fluid,orientation=state.turret.orientation,
            target=target and target.valid and {name=target.name,id=target.unit_number,position=target.position},
            nearest=nearest and {name=nearest.name,id=nearest.unit_number,position=nearest.position},
            cocoon_valid=state.cocoon.valid,cocoon_health=state.cocoon.valid and state.cocoon.health,
            cocoon_position=state.cocoon.valid and state.cocoon.position,
            cocoon_force=state.cocoon.valid and state.cocoon.force.name,
            cocoon_destructible=state.cocoon.valid and state.cocoon.destructible,
            cocoon_bounds=state.cocoon.valid and state.cocoon.bounding_box,
            military=state.cocoon.valid and state.cocoon.is_military_target,
            hostile=state.cocoon.valid and state.turret.force.is_enemy(state.cocoon.force),
            friend=state.cocoon.valid and state.turret.force.get_friend(state.cocoon.force),
            cease_fire=state.cocoon.valid and state.turret.force.get_cease_fire(state.cocoon.force),
            reverse_friend=state.cocoon.valid and state.cocoon.force.get_friend(state.turret.force),
            reverse_cease_fire=state.cocoon.valid and state.cocoon.force.get_cease_fire(state.turret.force)}
    end
    if not state.rescued and tick-state.start>=1800 then
        helpers.write_file("purge-rescue-failure.json",helpers.table_to_json{
            checks=checks,trace=state.trace,damage=state.damage,supplied=state.supplied},false)
        error("Native purge rescue did not complete within 30 seconds: "..helpers.table_to_json(state.trace[#state.trace]))
    end
    if state.cocoon.valid and state.cocoon.health<state.cocoon_health and not state.first_impact then
        state.first_impact=tick
        capture("first-impact",tick)
    end
    if not state.cocoon.valid and not state.rescued then
        local death=bloom.qc.deaths[state.cocoon_id]
        check("observed-cannon-cocoon-death",death and death.cause_id==state.turret.unit_number,death)
        state.death=death
        if not state.first_impact then
            state.first_impact=death and death.tick or tick
            capture("first-impact",tick)
        end
        state.rescued=tick
        check("cannon-destroyed-cocoon",state.turret.get_fluid_count("ei-geothermal-sterilant")<state.supplied)
        check("encasement-owner-released",bloom.state().encasements[state.identity]==nil)
        check("same-native-machine",state.machine.valid and state.machine.unit_number==state.identity)
        check("friendly-machine-undamaged",state.machine.health==state.machine_health)
        check("neutral-witness-undamaged",state.neutral.valid and state.neutral.health==state.neutral_health)
        local cocoon_hits=state.damage[state.cocoon_id] or {}
        local blight_hits=state.damage[state.patch_id] or {}
        local control_hits=state.damage[state.control_id] or {}
        check("collisionless-blight-hit",#blight_hits>0)
        check("ordinary-hostile-control-hit",#control_hits>0)
        check("single-area-damage-parity",#cocoon_hits>0 and #blight_hits>0 and #control_hits>0
            and cocoon_hits[1].original==control_hits[1].original
            and blight_hits[1].original==control_hits[1].original
            and cocoon_hits[1].final==control_hits[1].final
            and blight_hits[1].final==control_hits[1].final,state.damage)
        check("recipe-and-quality-preserved",state.machine.get_recipe().name==state.recipe
            and state.machine.quality.name==state.quality)
        check("inventory-preserved",state.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==state.items)
        check("original-operation-flags",state.machine.disabled_by_script==state.disabled
            and state.machine.minable_flag==state.minable)
        capture("rescued",tick)
        for index=1,state.turret.fluids_count do state.turret.remove_fluid(index,10000) end
    end
    if state.first_impact and tick==state.first_impact+14 then capture("peak",tick) end
    if state.rescued and tick==state.rescued+120 then
        capture("cleared",tick)
        check("rescued-machine-stays-free",bloom.state().encasements[state.identity]==nil)
        local passed=#frames==5
        for _,entry in ipairs(checks) do passed=passed and entry.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,death=state.death,trace=state.trace,
            damage=state.damage,
            preparation="Owner-created colony/contact with an accelerated contact clock; native cannon damage and rescue",
            scope="Native foam over an ordinary assembler and registered cocoon rescue"},false)
        state.complete=true
    end
end
remote.add_interface("esir-geothermal-visual",{step=step,damaged=damaged})
