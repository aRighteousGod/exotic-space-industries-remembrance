-- Private graphical fixture. Native surfaces, fluid connections and crafting
-- supply the rendered evidence. Fixture heat interfaces support Aquilo warming.
local geothermal = require("scripts/control/geothermal")
local prefix = "ei-geothermal-"
local fixture_config = require("__esir-qc-native-tests__.fixture-config")
local terrain = {
    nauvis="grass-1", vulcanus="volcanic-ash-dark", fulgora="fulgoran-dunes",
    gleba="lowland-olive-blubber", aquilo="snow-flat", gaia="ei-gaia-grass-1",
}
local planets = {"nauvis","vulcanus","fulgora","gleba","aquilo","gaia"}
local asset = fixture_config.parameters.asset
local rig = asset=="boring-rig"
local modes=fixture_config.parameters.connector_matrix and {"regular","capped","underground"} or {"regular"}

local function external_connection(entity)
    for _,connection in ipairs(entity.get_fluid_box_pipe_connections(1)) do
        local target=connection.target_position
        if target and math.abs(target.x-entity.position.x)+math.abs(target.y-entity.position.y)>1 then
            return connection
        end
    end
    error("Missing external native pipe connection")
end

local function setup(player,tick)
    local fixture = {start=tick, scenes={}, frames={}, checks={}, player=player.index,
        scene_index=1,phase="position",next_tick=tick+120}
    storage.ei.geothermal_visual_qc = fixture
    player.set_controller{type=defines.controllers.god}
    game.tick_paused=false
    log("geothermal-visual: preparing native scenes")
    player.force.technologies[prefix.."geophysical-surveying"].researched = true
    player.force.technologies[prefix.."exploratory-boring"].researched = true
    for _,planet_name in ipairs(planets) do
        local surface = game.planets[planet_name].surface or game.planets[planet_name].create_surface()
        local origin = {x=2048,y=2048}
        surface.request_to_generate_chunks(origin,1)
        surface.force_generate_chunk_requests()
        local half_width,half_height=rig and 30 or 20,rig and 18 or 12
        local area = {{origin.x-half_width,origin.y-half_height},{origin.x+half_width,origin.y+half_height}}
        for _,entity in ipairs(surface.find_entities_filtered{area=area,
            type={"tree","resource","cliff","simple-entity","unit","unit-spawner","turret"}}) do
            entity.destroy()
        end
        assert(prototypes.tile[terrain[planet_name]],"Missing native terrain "..terrain[planet_name])
        local tiles = {}
        for x=origin.x-half_width,origin.x+half_width do
            for y=origin.y-half_height,origin.y+half_height do tiles[#tiles+1]={name=terrain[planet_name],position={x,y}} end
        end
        surface.set_tiles(tiles)
        surface.freeze_daytime = true
        surface.daytime = 0
        local scene = {planet=planet_name,surface=surface,origin=origin,entities={},mode=1}
        for index,direction in ipairs{defines.direction.north,defines.direction.east,defines.direction.south,defines.direction.west} do
            for row=1,2 do
                local spacing=rig and 12 or 6
                local entity = assert(surface.create_entity{name=prefix..asset,
                    position={origin.x+(index-2.5)*spacing,origin.y+(row==1 and -1 or 1)*(rig and 8 or 4)},
                    force=player.force,direction=direction,raise_built=true})
                local installation = assert(geothermal.geology.state().installations[entity.unit_number])
                local connection = external_connection(entity)
                local pipe = assert(surface.create_entity{name="pipe",position=connection.target_position,force=player.force})
                pipe.set_fluid(1,{name="ei-drill-fluid",amount=1000})
                entity.set_fluid(1,{name="ei-drill-fluid",amount=1000})
                if planet_name=="aquilo" then
                    local heat = assert(surface.create_entity{name="heat-interface",position=entity.position,force=player.force})
                    heat.temperature=500
                    heat.set_heat_setting{mode="add",temperature=500}
                end
                if row==1 then
                    if rig then
                        local inventory=entity.get_inventory(defines.inventory.crafter_input)
                        inventory.insert{name=prefix.."basic-casing",count=1}
                        inventory.insert{name=prefix.."cutting-head",count=1}
                    else assert(geothermal.wells.start_survey(installation,tick)) end
                end
                scene.entities[#scene.entities+1]={entity=entity,pipe=pipe,working=row==1,installation=installation,
                    pipe_position=connection.target_position}
            end
        end
        fixture.scenes[#fixture.scenes+1]=scene
        player.force.chart(surface,area)
        log("geothermal-visual: prepared "..planet_name)
    end
    player.teleport(fixture.scenes[1].origin,fixture.scenes[1].surface)
    player.game_view_settings.show_controller_gui=false
    player.game_view_settings.show_entity_info=false
end

local function step(tick)
    local player = game.players[1]
    if not player then return end
    local fixture = storage.ei.geothermal_visual_qc
    if not fixture then setup(player,tick) return end
    if fixture.complete or tick<fixture.next_tick then return end
    local scene = fixture.scenes[fixture.scene_index]
    if scene and fixture.phase=="position" then
        player.teleport(scene.origin,scene.surface)
        fixture.phase="day"
        fixture.next_tick=tick+60
        log("geothermal-visual: positioned "..scene.planet)
    elseif scene then
        local night = fixture.phase=="night"
        local mode=modes[scene.mode]
        local path = "geothermal-visual/"..scene.planet..(#modes>1 and "-"..mode or "")..(night and "-night.png" or "-day.png")
        game.take_screenshot{player=player,surface=scene.surface,position=scene.origin,
            resolution=rig and {2304,1280} or {1536,896},zoom=rig and 1.25 or 1.5,
            path=path,show_gui=false,show_entity_info=false,daytime=night and 0.5 or 0,
            anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
        fixture.frames[#fixture.frames+1]={path=path,planet=scene.planet,night=night,mode=mode,
            directions={"north","east","south","west"},rows=mode=="regular" and {"working","idle"} or {"disabled","disabled"}}
        for _,entry in ipairs(scene.entities) do
            local connection = external_connection(entry.entity)
            local connected = mode=="capped" and connection.target==nil or mode~="capped" and connection.target==entry.pipe
            fixture.checks[#fixture.checks+1]={name=scene.planet.."-"..mode.."-port",passed=connected}
            assert(connected,"Native geothermal fuel pipe is disconnected")
            local machine=rig and entry.installation.worker or entry.entity
            local working=machine.is_crafting()==entry.working
            fixture.checks[#fixture.checks+1]={name=scene.planet.."-native-working-state",passed=working}
            assert(working,"Native working state disagrees with the rendered row")
        end
        log("geothermal-visual: captured "..path)
        fixture.next_tick=tick+60
        fixture.phase=night and "position" or "night"
        if night then
            if scene.mode<#modes then
                scene.mode=scene.mode+1
                for _,entry in ipairs(scene.entities) do
                    if entry.pipe and entry.pipe.valid then entry.pipe.destroy() end
                    entry.pipe=nil;entry.working=false;entry.installation.enabled=false
                    local machine=rig and entry.installation.worker or entry.entity
                    machine.disabled_by_script=true
                    if modes[scene.mode]=="underground" then
                        entry.pipe=assert(scene.surface.create_entity{name="pipe-to-ground",position=entry.pipe_position,
                            direction=(entry.entity.direction+defines.direction.south)%16,force=player.force})
                    end
                end
            else fixture.scene_index=fixture.scene_index+1 end
        end
    else
        local passed = #fixture.frames==12*#modes
        for _,check in ipairs(fixture.checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{
            passed=passed,run_id=fixture_config.run_id,input_hash=fixture_config.input_hash,
            engine=script.active_mods.base,frames=fixture.frames,checks=fixture.checks,
            scope=asset..", four directions, native connected pipes and working states, day/night, six planetary terrains",
        },false)
        fixture.complete=true
    end
end

remote.add_interface("esir-geothermal-visual",{step=step})
