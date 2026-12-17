-- Four facings, two real circuits, native pipe/cap/underground joins.
-- Base-only candidate: valve/pump animation is deliberately outside this review.
local config=require("__esir-qc-native-tests__.fixture-config")
local name="ei-geothermal-quench-assembly"
local modes={"regular","capped","underground"}
local directions={defines.direction.north,defines.direction.east,defines.direction.south,defines.direction.west}
local function check(f,label,passed,details)
    f.checks[#f.checks+1]={name=label,passed=not not passed,details=details}
    assert(passed,label)
end
local function step(tick)
    local player=game.players[1];if not player then return end
    local f=storage.ei.quench_connector_visual
    if not f then
        local surface=game.surfaces[1]
        local center={x=2048.5,y=2048.5}
        surface.request_to_generate_chunks(center,2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{2020,2020},{2077,2077}}}) do
            if entity.type~="character" then entity.destroy() end
        end
        local tiles={}
        for x=2020,2077 do for y=2020,2077 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
        surface.set_tiles(tiles);surface.freeze_daytime=true;surface.daytime=0
        f={surface=surface,center=center,entities={},checks={},frames={},phase=1,debug=false,next_tick=tick+120}
        storage.ei.quench_connector_visual=f
        player.set_controller{type=defines.controllers.god};player.teleport(center,surface)
        player.game_view_settings.show_controller_gui=false
        player.game_view_settings.show_entity_info=false
        game.tick_paused=false
        for index,direction in ipairs(directions) do
            local position={center.x+((index-1)%2-.5)*10,center.y+(math.floor((index-1)/2)-.5)*9}
            local entity=assert(surface.create_entity{name=name,position=position,direction=direction,force=player.force})
            entity.disabled_by_script=true;entity.destructible=false
            local entry={entity=entity,pipes={},ports={}}
            for fluid=1,2 do
                local connections=entity.get_fluid_box_pipe_connections(fluid)
                check(f,index.."-one-connection-"..fluid,#connections==1)
                entry.ports[fluid]={target=connections[1].target_position,
                    pipe_direction=(direction+(fluid==1 and 8 or 0))%16}
            end
            -- Factorio compacts unused prototype boxes out of the live entity.
            -- The data fixture checks their empty connections before compaction.
            check(f,index.."-two-native-buffers",#entity.fluidbox==2)
            local box=entity.bounding_box
            local width,height=box.right_bottom.x-box.left_top.x,box.right_bottom.y-box.left_top.y
            local even=index%2==0
            check(f,index.."-compact-collision",math.abs(width-(even and 2.7 or 4.7))<0.02
                and math.abs(height-(even and 4.7 or 2.7))<0.02,{width=width,height=height})
            f.entities[#f.entities+1]=entry
        end
        return
    end
    if f.complete or tick<f.next_tick then return end
    if f.pending_transition then
        -- Screenshot work is deferred by the engine; mutate guides on a later
        -- tick so the clean/debug pair actually differs at capture time.
        if not f.debug then
            f.guides={}
            for _,entry in ipairs(f.entities) do
                local box=entry.entity.bounding_box
                f.guides[#f.guides+1]=rendering.draw_rectangle{surface=f.surface,left_top=box.left_top,right_bottom=box.right_bottom,
                    color={1,.8,.1},width=1,filled=false}
                for _,port in ipairs(entry.ports) do
                    f.guides[#f.guides+1]=rendering.draw_circle{surface=f.surface,target=port.target,radius=.12,color={.1,1,.2},width=2,filled=false}
                end
            end
            f.debug=true
        else
            for _,guide in ipairs(f.guides) do guide.destroy() end
            f.debug=false;f.ready=false;f.phase=f.phase+1
        end
        f.pending_transition=false;f.next_tick=tick+60;return
    end
    local mode=modes[f.phase]
    if not mode then
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=true,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=f.frames,checks=f.checks,
            scope="Compact quench base only: four facings, two circuits, connected/capped/underground joins; clean/debug pairs. No motion or frozen appearance acceptance."},false)
        f.complete=true;return
    end
    if not f.ready then
        for _,entry in ipairs(f.entities) do
            for _,pipe in ipairs(entry.pipes) do if pipe.valid then pipe.destroy() end end
            entry.pipes={}
            if mode~="capped" then
                for fluid,port in ipairs(entry.ports) do
                    entry.pipes[fluid]=assert(f.surface.create_entity{name=mode=="regular" and "pipe" or "pipe-to-ground",
                        position=port.target,direction=port.pipe_direction,force=player.force})
                end
            end
        end
        f.ready=true;f.next_tick=tick+60;return
    end
    for index,entry in ipairs(f.entities) do
        for fluid=1,2 do
            local connection=entry.entity.get_fluid_box_pipe_connections(fluid)[1]
            check(f,mode.."-"..index.."-native-join-"..fluid,
                mode=="capped" and connection.target==nil or mode~="capped" and connection.target==entry.pipes[fluid])
        end
    end
    local path="geothermal-visual/quench-"..mode..(f.debug and "-debug.png" or "-clean.png")
    game.take_screenshot{player=player,surface=f.surface,position=f.center,resolution={1536,1408},zoom=2,
        path=path,show_gui=false,show_entity_info=false,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    f.frames[#f.frames+1]={path=path,mode=mode,debug=f.debug,directions=4,base_only=true}
    f.pending_transition=true
    f.next_tick=tick+60
end
remote.add_interface("esir-geothermal-visual",{step=step})

