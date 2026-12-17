-- Private bounded fit comparison: unchanged collision/ports, four uniform sizes,
-- eight chassis facings, stock caps, pipes, underground entrances and neighbors.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={},{},{}
local scales=config.parameters.fit_scales
local states={"capped","pipes","underground","removed","reconnected","neighbors","hidden"}
local index,next_tick,done=1,nil,false
local function step(tick)
    local player=game.players[1]
    if not player or done then return end
    if not next_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-fit",{width=320,height=192,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},6);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for variant=1,#scales do for facing=0,7 do
            local position={(facing-3.5)*32,(variant-2.5)*32};local tiles={}
            for x=position[1]-10,position[1]+10 do for y=position[2]-10,position[2]+10 do
                tiles[#tiles+1]={name="grass-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-fit-"..variant,
                position=position,direction=facing*2,force="player"})
            scenes[#scenes+1]={body=body,variant=variant,facing=facing,pipes={}}
        end end
        player.force.chart(surface,{{-160,-96},{160,96}})
        next_tick=tick+120;return
    end
    if tick<next_tick then return end
    local scene=scenes[math.floor((index-1)/#states)+1]
    if not scene then
        local passed=#frames==#scales*8*#states
        for _,check in ipairs(checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
            scope="Private uniform size preview with stock covers; no final sprite or muzzle acceptance"},false)
        done=true;return
    end
    local state=states[(index-1)%#states+1];local body=scene.body;local p=body.position
    if scene.prepared~=state then
        scene.prepared=state
        player.game_view_settings.hide_tall_entities=state=="hidden"
        for _,pipe in ipairs(scene.pipes) do if pipe.valid then pipe.destroy() end end
        scene.pipes={}
        if state~="capped" and state~="removed" then
            for storage_index=1,body.fluids_count do
                for _,connection in ipairs(body.get_fluid_box_pipe_connections(storage_index) or {}) do
                    local target=connection.target_position;local dx,dy=target.x-p.x,target.y-p.y
                    local direction=math.abs(dx)>math.abs(dy) and (dx>0 and defines.direction.west or defines.direction.east)
                        or (dy>0 and defines.direction.north or defines.direction.south)
                    local pipe=assert(body.surface.create_entity{name=state=="underground" and "pipe-to-ground" or "pipe",
                        position=target,direction=direction,force=body.force})
                    pipe.insert_fluid{name="ei-geothermal-sterilant",amount=10}
                    scene.pipes[#scene.pipes+1]=pipe
                end
            end
            checks[#checks+1]={name=index.."-two-ports",passed=#scene.pipes==2}
        end
        if state=="neighbors" then
            scene.neighbor_positions={};scene.neighbor_attempts={}
            for _,offset in ipairs{{-2,-2},{2,-2},{-2,2},{2,2},{0,-3},{0,3}} do
                local target={math.floor(p.x+offset[1]+.5),math.floor(p.y+offset[2]+.5)}
                local can=body.surface.can_place_entity{name="stone-furnace",position=target,force=body.force}
                scene.neighbor_attempts[#scene.neighbor_attempts+1]={position=target,legal=can}
                if can then
                    local neighbor=assert(body.surface.create_entity{name="stone-furnace",position=target,force=body.force})
                    scene.neighbor_positions[#scene.neighbor_positions+1]=neighbor.position
                end
            end
            checks[#checks+1]={name=index.."-legal-neighbors-present",passed=#scene.neighbor_positions>0,
                positions=scene.neighbor_positions,attempts=scene.neighbor_attempts}
        end
        next_tick=tick+20;return
    end
    local connected=0
    for storage_index=1,body.fluids_count do
        for _,connection in ipairs(body.get_fluid_box_pipe_connections(storage_index) or {}) do
            if connection.target and connection.target.valid then connected=connected+1 end
        end
    end
    checks[#checks+1]={name=index.."-native-connections",passed=connected==#scene.pipes,
        count=connected,expected=#scene.pipes}
    checks[#checks+1]={name=index.."-tall-mode",passed=player.game_view_settings.hide_tall_entities==(state=="hidden")}
    local path="geothermal-visual/fit-"..scene.variant.."-"..scene.facing.."-"..state..".png"
    game.take_screenshot{player=player,surface=body.surface,position={p.x,p.y-.5},resolution={640,640},
        zoom=2,path=path,show_gui=false,show_entity_info=false,daytime=0,anti_alias=true,force_render=true,
        hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,variant=scene.variant,factor=scales[scene.variant],facing=scene.facing,state=state,tick=tick,
        neighbor_positions=scene.neighbor_positions,neighbor_attempts=scene.neighbor_attempts}
    index=index+1;next_tick=tick+1
end
remote.add_interface("esir-geothermal-visual",{step=step})
