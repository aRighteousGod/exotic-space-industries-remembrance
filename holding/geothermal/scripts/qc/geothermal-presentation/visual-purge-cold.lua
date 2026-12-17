-- Actual Aquilo heating states. FreezableEntity capability alone does not make
-- a zero-heating-demand cannon freeze; record demand separately from its pipes.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={}, {}, {}
local state={index=1,phase="cold"}
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end
---@param tick MapTick
local function step(tick)
    if state.complete or not game.players[1] then return end
    if not state.ready then
        local player=game.players[1]
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=assert(game.planets.aquilo).create_surface()
        surface.request_to_generate_chunks({48,0},4);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-12,-12},{108,36}}}) do entity.destroy() end
        surface.destroy_decoratives{area={{-12,-12},{108,36}}}
        local tiles={}
        for x=-12,108 do for y=-12,36 do tiles[#tiles+1]={name="snow-flat",position={x,y}} end end
        surface.set_tiles(tiles);player.force.chart(surface,{{-12,-12},{108,36}})
        for connected=0,1 do for facing=0,7 do
            local body=assert(surface.create_entity{name="ei-geothermal-purge-turret",position={facing*12,connected*20},
                direction=facing*2,force="player"})
            local scene={body=body,pipes={},connected=connected==1,facing=facing}
            if connected==1 then
                for storage_index=1,body.fluids_count do
                    for _,connection in ipairs(body.get_fluid_box_pipe_connections(storage_index) or {}) do
                        scene.pipes[#scene.pipes+1]=assert(surface.create_entity{name="pipe",position=connection.target_position,force="player"})
                    end
                end
                check("cold-"..facing.."-two-native-pipes",#scene.pipes==2,#scene.pipes)
            end
            scenes[#scenes+1]=scene
        end end
        state.ready=tick+300
        return
    end
    if tick<state.ready then return end
    local scene=scenes[state.index]
    if not scene then
        if state.phase=="cold" then
            for _,entry in ipairs(scenes) do
                local heater=assert(entry.body.surface.create_entity{name="esir-qc-purge-heater",position=entry.body.position,force="player"})
                heater.set_heat_setting{mode="exactly",temperature=200}
                for _,pipe in ipairs(entry.pipes) do
                    local pipe_heater=assert(pipe.surface.create_entity{name="esir-qc-purge-heater",position=pipe.position,force="player"})
                    pipe_heater.set_heat_setting{mode="exactly",temperature=200}
                end
            end
            state.phase="warm";state.index=1;state.ready=tick+300
            return
        end
        local passed=#frames==32
        for _,entry in ipairs(checks) do passed=passed and entry.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
            scope="Actual Aquilo cold/thawed conditions for8 facings; body freezing applicability recorded without prototype changes"},false)
        state.complete=true;return
    end
    local body=scene.body
    local cold=state.phase=="cold"
    local path="geothermal-visual/purge-"..state.phase.."-"..scene.facing..(scene.connected and "-pipes.png" or "-capped.png")
    game.players[1].teleport(body.position,body.surface)
    game.take_screenshot{player=game.players[1],surface=body.surface,position={body.position.x,body.position.y-.5},
        resolution={640,640},zoom=2,path=path,show_gui=false,show_entity_info=false,daytime=0,
        anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    local pipes={}
    for _,pipe in ipairs(scene.pipes) do
        pipes[#pipes+1]={position=pipe.position,freezable=pipe.is_freezable,frozen=pipe.frozen}
        check(path.."-pipe-"..#pipes.."-actual-state",pipe.is_freezable and pipe.frozen==cold,pipes[#pipes])
    end
    local heating_energy=body.prototype.heating_energy
    local requires_heat=body.is_freezable and heating_energy>0
    check(path.."-body-actual-state",body.frozen==(requires_heat and cold),
        {freezable=body.is_freezable,heating_energy=heating_energy,requires_heat=requires_heat,frozen=body.frozen})
    frames[#frames+1]={path=path,kind="native-cold",phase=state.phase,facing=scene.facing,connected=scene.connected,
        body_freezable=body.is_freezable,body_heating_energy=heating_energy,
        body_requires_heat=requires_heat,body_frozen=body.frozen,pipes=pipes,tick=tick}
    state.index=state.index+1;state.ready=tick+2
end
remote.add_interface("esir-geothermal-visual",{step=step})
