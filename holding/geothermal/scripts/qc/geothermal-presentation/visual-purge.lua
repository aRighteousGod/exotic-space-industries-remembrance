-- Private appearance evidence: eight chassis facings and catalogue aim samples,
-- two ownership colors, six terrain artworks, day/night and optional legacy motion.
-- This fixture is not a natural planetary progression or player-world operation.
local config=require("__esir-qc-native-tests__.fixture-config")
local geothermal_config=require("__exotic-space-industries-remembrance__.lib.geothermal-config")
local aim_count=config.parameters.purge_head_directions or 16
local idle_motion=config.parameters.purge_idle_motion~=false
local connector_states=config.parameters.connector_matrix
    and {"capped","pipes","underground","removed","reconnected","neighbors"}
    or {"capped","pipes","neighbors"}
local terrain={"grass-1","volcanic-ash-dark","fulgoran-dunes","lowland-olive-blubber","snow-flat","ei-gaia-grass-1"}
local scenes,frames,checks={}, {}, {}
local index,next_tick,night,complete=1,nil,false,false
local pulse=0
local foam_sample,foam_ready,guide=0,nil,nil
local playback,playback_ready=0,false
local playback_impact,playback_restart_impact,playback_last_damage_tick
local footprint_sample,footprint_start,footprint_target,footprint_position=0,nil,nil,nil
local footprints=config.parameters.foam_footprints or {}
local footprint_variant=1
local footprint_total=0
for _,variant in ipairs(footprints) do footprint_total=footprint_total+#variant.ages end
local function check(name,value,detail) checks[#checks+1]={name=name,passed=not not value,detail=detail} end
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not next_tick then
        if config.parameters.foam_matrix or config.parameters.foam_playback then
            assert(prototypes.entity["foam-library-impact-30-ei-geothermal-sterilant-stream"],"Foam capture requires the authored effect")
        end
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false;player.game_view_settings.show_entity_info=false
        local surface=game.create_surface("geothermal-purge-visual",{width=320,height=512,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},9);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        local blue=game.create_force("geothermal-purge-blue");blue.custom_color={r=.1,g=.55,b=1,a=1}
        local amber=game.create_force("geothermal-purge-amber");amber.custom_color={r=1,g=.45,b=.05,a=1}
        blue.set_friend(amber,true);amber.set_friend(blue,true)
        for scene_index=1,config.parameters.foam_footprints_only and 8 or 8+aim_count do
            local working=scene_index>8;local pose=working and scene_index-9 or scene_index-1
            local facing=working and math.floor(pose/(aim_count/8)) or pose
            local position={x=(pose%8-3.5)*32,y=(working and 0 or -96)+math.floor(pose/8)*32}
            local tile=terrain[(scene_index-1)%#terrain+1];local tiles={}
            for x=position.x-14,position.x+14 do for y=position.y-14,position.y+14 do
                tiles[#tiles+1]={name=tile,position={x,y}}
            end end
            surface.set_tiles(tiles)
            local force=scene_index%2==0 and blue or amber
            local body=assert(surface.create_entity{name="ei-geothermal-purge-turret",position=position,
                direction=facing*2,force=force})
            position=body.position
            body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
            local scene={body=body,working=working,facing=facing,pose=pose,tile=tile,color=force.name}
            if working then
                -- Visit every projected artwork heading once, matching the
                -- accepted nozzle-calibration fixture's inverse projection.
                local yaw=pose*math.pi*2/aim_count
                local angle=math.atan2(math.sin(yaw)*math.sqrt(2),math.cos(yaw))%(2*math.pi)
                scene.angle=angle
                scene.target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                    position={position.x+math.sin(angle)*9,position.y-math.cos(angle)*9},snap_to_grid=false})
            end
            scenes[#scenes+1]=scene
        end
        player.force.chart(surface,{{-160,-256},{160,256}})
        if config.parameters.foam_footprints_only then index=#scenes+1 end
        next_tick=tick+180;return
    end
    for _,scene in ipairs(scenes) do
        if scene.target and scene.target.valid then
            scene.damage=(scene.damage or 0)+math.max(0,scene.target.max_health-scene.target.health)
            scene.target.health=scene.target.max_health
            if not scene.playback_control then scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
        end
    end
    if tick<next_tick then return end
    -- Screenshot requests resolve after this callback. Never construct the next
    -- state in the callback that queued the previous state's night capture.
    local pending=scenes[index]
    if pending and pending.advance_after_capture then
        pending.advance_after_capture=nil
        local body=pending.body;local position=body.position
        local phase=pending.connector_phase or 1
        if not pending.working and phase<#connector_states then
            pending.connector_phase=phase+1
            local state=connector_states[pending.connector_phase]
            for _,pipe in ipairs(pending.pipes or {}) do if pipe.valid then pipe.destroy() end end
            pending.pipes={};pending.pipe_kind=state~="removed" and (state=="underground" and "pipe-to-ground" or "pipe") or nil
            if pending.pipe_kind then
            for storage_index=1,body.fluids_count do
                for _,connection in ipairs(body.get_fluid_box_pipe_connections(storage_index) or {}) do
                    local target=connection.target_position
                    local dx,dy=target.x-position.x,target.y-position.y
                    local direction=math.abs(dx)>math.abs(dy) and (dx>0 and defines.direction.west or defines.direction.east)
                        or (dy>0 and defines.direction.north or defines.direction.south)
                    check("purge-"..index.."-"..state.."-pipe-placement-"..#pending.pipes,
                        body.surface.can_place_entity{name=pending.pipe_kind,position=target,
                            direction=direction,force=body.force})
                    local pipe=assert(body.surface.create_entity{name=pending.pipe_kind,position=target,
                        direction=direction,force=body.force})
                    pipe.insert_fluid{name="ei-geothermal-sterilant",amount=10}
                    pending.pipes[#pending.pipes+1]=pipe
                end
            end
            check("purge-"..index.."-"..state.."-two-exterior-ports",#pending.pipes==2,#pending.pipes)
            end
            if state=="neighbors" then
            pending.neighbors={}
            for _,offset in ipairs{{0,-3},{0,3}} do
                local p,can
                -- Furnaces use an integer-centered grid. Diagonal turret ports
                -- and full-base collision can occupy the nearest candidates,
                -- so select the closest legal grid position on this axis.
                for distance=math.abs(offset[2]),6 do
                    p={math.floor(position.x+.5),math.floor(position.y+(offset[2]<0 and -distance or distance)+.5)}
                    can=body.surface.can_place_entity{name="stone-furnace",position=p,force=body.force}
                    if can then break end
                end
                check("purge-"..index.."-neighbor-placement-"..offset[2],can)
                if can then pending.neighbors[#pending.neighbors+1]=body.surface.create_entity{
                    name="stone-furnace",position=p,force=body.force} end
            end
            end
        else index=index+1 end
        next_tick=tick+20;return
    end
    if guide then guide.destroy();guide=nil end
    local scene=scenes[index]
    if not scene then
        -- Isolated exact-atlas bursts identify every variation. The separate
        -- firing matrix still owns transport, random selection and combat.
        if footprint_variant<=#footprints then
            local variant=footprints[footprint_variant]
            local age=variant.ages[footprint_sample+1]
            local body=scenes[variant.index].body
            local centre={x=body.position.x,y=body.position.y+7}
            if not footprint_start then
                if not footprint_target then
                    footprint_target=assert(body.surface.create_entity{name="assembling-machine-2",
                        position=centre,force=body.force,create_build_effect_smoke=false})
                end
                centre=footprint_target.position
                -- Source-facing explosions require a native target even in this
                -- isolated atlas review. The idle turret supplies the incoming
                -- bearing while the effect stays exactly on the witness centre.
                local effect=assert(body.surface.create_entity{name="esir-qc-purge-footprint-"..variant.index,
                    position=centre,target=body,snap_to_grid=false})
                footprint_position=effect.position
                check("footprint-"..variant.index.."-exact-impact-position",
                    footprint_position.x==centre.x and footprint_position.y==centre.y)
                footprint_start=tick;next_tick=tick+14;return
            end
            centre=footprint_target.position
            local diagnostic=age==15 or age==33
            local phase=age<=15 and "peak" or age>=32 and "collapse" or "transition-"..age
            if diagnostic then guide=rendering.draw_circle{color={r=.2,g=.8,b=1,a=1},
                radius=geothermal_config.purge_radius,width=2,filled=false,target=centre,
                surface=body.surface,draw_on_ground=true} end
            local path="geothermal-visual/purge-footprint-"..variant.index.."-"..phase
                ..(diagnostic and "-diagnostic.png" or "-clean.png")
            game.take_screenshot{player=player,surface=body.surface,position=centre,resolution={800,640},
                zoom=2,path=path,show_gui=false,show_entity_info=false,daytime=0,
                anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            check(path.."-native-age",tick-footprint_start==age)
            frames[#frames+1]={path=path,kind="isolated-footprint",variant={index=variant.index,
                body=variant.body,body_sha256=variant.body_sha256,scale=variant.scale,shift=variant.shift},phase=phase,
                debug_radius=diagnostic,guide_radius=diagnostic and guide.radius or nil,
                config_radius=geothermal_config.purge_radius,target_position=centre,
                effect_position=footprint_position,
                tick=tick,first_impact_tick=footprint_start,impact_age=tick-footprint_start}
            footprint_sample=footprint_sample+1
            if footprint_sample==#variant.ages then
                -- Leave the witness machine in its private scene through capture.
                footprint_start=nil;next_tick=tick+60
                footprint_target=nil;footprint_position=nil
                footprint_variant=footprint_variant+1;footprint_sample=0
            else next_tick=footprint_start+variant.ages[footprint_sample+1] end
            return
        end
        if config.parameters.foam_matrix and foam_sample<64 then
            local pair=math.floor(foam_sample/2)
            local target_scene=scenes[9+(pair%16)*(aim_count/16)]
            local distance=pair<16 and 4 or 16
            local body=target_scene.body;local angle=target_scene.angle
            if not foam_ready then
                -- The64-view atlas selects every fourth scene here. Assign the
                -- terrain independently so near/far coverage still visits all6.
                -- Paint the full far-impact camera, beyond the initial14-tile patch.
                target_scene.tile=terrain[(pair%16)%#terrain+1]
                local tiles={}
                for x=math.floor(body.position.x)-22,math.floor(body.position.x)+22 do
                    for y=math.floor(body.position.y)-22,math.floor(body.position.y)+22 do
                        tiles[#tiles+1]={name=target_scene.tile,position={x,y}}
                    end
                end
                body.surface.set_tiles(tiles)
                target_scene.playback_control=true
                for storage_index=1,body.fluids_count do body.remove_fluid(storage_index,10000) end
                -- Omit the surface argument: stationary targets only support
                -- same-surface teleportation, even when the supplied surface matches.
                assert(target_scene.target.teleport({body.position.x+math.sin(angle)*distance,
                    body.position.y-math.cos(angle)*distance},nil,false,false),"Foam target reposition failed")
                foam_ready="clearing";next_tick=tick+120;return
            elseif foam_ready=="clearing" then
                target_scene.damage_at_reposition=target_scene.damage or 0
                target_scene.foam_fire_tick=tick
                body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
                foam_ready="await-impact";next_tick=tick+1;return
            elseif foam_ready=="await-impact" then
                assert(tick-target_scene.foam_fire_tick<240,"No first impact in foam witness")
                if (target_scene.damage or 0)<=target_scene.damage_at_reposition then next_tick=tick+1;return end
                target_scene.foam_impact_tick=tick
                -- Capture the connected spread while the one-shot burst is
                -- actually visible. A steady-state circle proves no splash bound.
                foam_ready="peak";next_tick=tick+14;return
            end
            local debug_view=foam_sample%2==1;local target=target_scene.target.position
            local centre=debug_view and target or {x=(target.x+body.position.x)/2,y=(target.y+body.position.y)/2}
            if debug_view then guide=rendering.draw_circle{color={r=.2,g=.8,b=1,a=1},radius=geothermal_config.purge_radius,width=2,
                filled=false,target=target,surface=body.surface,draw_on_ground=true} end
            local path="geothermal-visual/purge-foam-"..pair..(debug_view and "-radius.png" or "-clean.png")
            game.take_screenshot{player=player,surface=body.surface,position=centre,resolution={800,640},
                zoom=debug_view and 2 or .85,path=path,show_gui=false,show_entity_info=false,daytime=0,
                anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            check(path.."-native-target",body.shooting_target==target_scene.target
                and (target_scene.damage or 0)>(target_scene.damage_at_reposition or 0))
            frames[#frames+1]={path=path,kind="foam",pose=target_scene.pose,distance=distance,
                debug_radius=debug_view,config_radius=geothermal_config.purge_radius,
                guide_radius=debug_view and guide.radius or nil,tile=target_scene.tile,tick=tick,
                first_impact_tick=target_scene.foam_impact_tick,impact_age=tick-target_scene.foam_impact_tick}
            foam_sample=foam_sample+1
            if debug_view then foam_ready=nil;target_scene.playback_control=false end
            next_tick=tick+1;return
        end
        if config.parameters.foam_playback and playback<264 then
            local target_scene=scenes[9+2*(aim_count/16)]
            local body=target_scene.body
            if not playback_ready then
                target_scene.playback_control=true
                for storage_index=1,body.fluids_count do body.remove_fluid(storage_index,10000) end
                local angle=target_scene.angle
                assert(target_scene.target.teleport({body.position.x+math.sin(angle)*9,
                    body.position.y-math.cos(angle)*9},nil,false,false),"Playback target reposition failed")
                playback_ready=true;next_tick=tick+180;return
            end
            if playback==0 or playback==168 then
                target_scene.playback_damage_baseline=target_scene.damage or 0
                target_scene.playback_last_damage=target_scene.damage or 0
                body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
            end
            local damage=target_scene.damage or 0
            if damage>(target_scene.playback_last_damage or damage) then
                playback_last_damage_tick=tick
                if playback<120 then playback_impact=playback_impact or tick
                elseif playback>=168 and playback<216 then playback_restart_impact=playback_restart_impact or tick end
            end
            target_scene.playback_last_damage=damage
            if playback==120 or playback==216 then
                for storage_index=1,body.fluids_count do body.remove_fluid(storage_index,10000) end
            end
            if playback==119 then
                check("playback-sustained-after-impact",playback_impact and tick-playback_impact>=180
                    and playback_last_damage_tick and tick-playback_last_damage_tick<=6
                    and body.shooting_target==target_scene.target,
                    {first_impact=playback_impact,last_damage_tick=playback_last_damage_tick,tick=tick})
            elseif playback==167 or playback==263 then
                check("playback-quiet-tail-"..playback,playback_last_damage_tick and tick-playback_last_damage_tick>=30,
                    {last_damage_tick=playback_last_damage_tick,tick=tick})
                check("playback-empty-buffer-"..playback,body.get_fluid_count("ei-geothermal-sterilant")==0)
            elseif playback==215 then
                check("playback-restart-impact",playback_restart_impact and damage>target_scene.playback_damage_baseline,
                    {impact=playback_restart_impact,damage=damage,baseline=target_scene.playback_damage_baseline})
            end
            local phase=playback<48 and "startup" or playback<120 and "sustained" or playback<168 and "starvation-tail"
                or playback<216 and "restart" or "final-tail"
            local target=target_scene.target.position
            local path="geothermal-visual/purge-playback-"..string.format("%03d",playback)..".png"
            game.take_screenshot{player=player,surface=body.surface,
                position={(target.x+body.position.x)/2,(target.y+body.position.y)/2},
                resolution={800,640},zoom=.85,path=path,show_gui=false,show_entity_info=false,
                daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            frames[#frames+1]={path=path,kind="foam-playback",sample=playback,tick=tick,
                fluid=body.get_fluid_count("ei-geothermal-sterilant"),damage=damage,phase=phase,
                first_impact_tick=playback_impact,restart_impact_tick=playback_restart_impact,
                initial_impact_age=playback_impact and tick-playback_impact,
                restart_impact_age=playback_restart_impact and tick-playback_restart_impact}
            if playback>=72 and playback<80 then
                local night_path="geothermal-visual/purge-playback-night-"..string.format("%03d",playback)..".png"
                game.take_screenshot{player=player,surface=body.surface,
                    position={(target.x+body.position.x)/2,(target.y+body.position.y)/2},
                    resolution={800,640},zoom=.85,path=night_path,show_gui=false,show_entity_info=false,
                    daytime=.5,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
                frames[#frames+1]={path=night_path,kind="foam-playback-night",sample=playback,tick=tick,phase=phase}
            end
            -- Additional sustained supply lasts 216 ticks after startup. Keep
            -- real native consumption; fixture replenishment is preparation.
            if playback<120 or playback>=168 and playback<216 then
                body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
            end
            local interval=(playback<48 or playback>=168 and playback<216) and 2 or 3
            playback=playback+1;next_tick=tick+interval;return
        end
        if idle_motion and not config.parameters.foam_footprints_only and pulse<33 then
            local body=scenes[5].body;local position=body.position
            local path="geothermal-visual/purge-idle-cycle-"..pulse..".png"
            game.take_screenshot{player=player,surface=body.surface,position={position.x,position.y-.6},
                resolution={480,480},zoom=3,path=path,show_gui=false,show_entity_info=false,daytime=0,
                anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            frames[#frames+1]={path=path,kind="idle-cycle",sample=pulse,tick=tick}
            check(path.."-no-target",body.shooting_target==nil)
            pulse=pulse+1;next_tick=tick+1;return
        end
        local expected=config.parameters.foam_footprints_only and footprint_total
            or (#connector_states*16+aim_count*2+(idle_motion and 33 or 0)
                +(config.parameters.foam_matrix and 64 or 0)+(config.parameters.foam_playback and 272 or 0)+footprint_total)
        local passed=#frames==expected
        for _,row in ipairs(checks) do passed=passed and row.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
            scope="Purge native composition and idle-cycle captures; not physical input or natural planetary operation"},false)
        complete=true;return
    end
    local body=scene.body;local position=body.position
    local state=connector_states[scene.connector_phase or 1]
    local path="geothermal-visual/purge-"..index..(state~="capped" and "-"..state or "")..(night and "-night.png" or "-day.png")
    player.teleport(position,body.surface)
    game.take_screenshot{player=player,surface=body.surface,position={position.x,position.y-.5},
        resolution={640,640},zoom=2,path=path,show_gui=false,show_entity_info=false,
        daytime=night and .5 or 0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    check(path.."-body-and-facing",body.valid and body.direction==scene.facing*2)
    check(path.."-native-target",scene.working and body.shooting_target==scene.target and (scene.damage or 0)>0
        or not scene.working and body.shooting_target==nil,{orientation=body.orientation,damage=scene.damage})
    local observed_head
    if scene.working then
        local angle=body.orientation*math.pi*2
        observed_head=math.floor((math.atan2(math.sin(angle)/math.sqrt(2),math.cos(angle))%(2*math.pi))
            *aim_count/(2*math.pi)+.5)%aim_count
        check(path.."-exact-authored-heading",observed_head==scene.pose,
            {expected=scene.pose,observed=observed_head})
    end
    if not scene.working then
        local connected=0
        for storage_index=1,body.fluids_count do
            for _,connection in ipairs(body.get_fluid_box_pipe_connections(storage_index) or {}) do
                if connection.target and connection.target.valid then
                    connected=connected+1
                    check(path.."-expected-connector",connection.target.name==scene.pipe_kind)
                end
            end
        end
        check(path.."-native-connections",connected==(scene.pipe_kind and 2 or 0),connected)
    end
    local neighbor_positions={}
    for _,neighbor in ipairs(scene.neighbors or {}) do neighbor_positions[#neighbor_positions+1]=neighbor.position end
    frames[#frames+1]={path=path,kind=scene.working and "firing" or "idle",facing=scene.facing,pose=scene.pose,
        tile=scene.tile,color=scene.color,night=night,pipes=scene.pipe_kind~=nil,connector_state=state,
        body_position=position,bounding_box=body.bounding_box,selection_box=body.selection_box,
        neighbor_positions=neighbor_positions,orientation=body.orientation,
        observed_head_frame=observed_head,tick=tick}
    if night then scene.advance_after_capture=true end
    night=not night;next_tick=tick+20
end
remote.add_interface("esir-geothermal-visual",{step=step})
