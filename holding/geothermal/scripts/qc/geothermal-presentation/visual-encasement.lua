-- Private staged-art composition over intact native machines. No live colony or
-- rescue clock is created: these snapshots judge layering and stage recognition.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={}, {}, {}
local index,next_tick,night,complete=1,nil,false,false
local pulse_sample=0
local pulse_start,camera_pending=nil,false
local clarity=config.parameters.encasement_clarity==true
---@param player LuaPlayer
---@param scene table
---@param is_night boolean
local function warm_camera(player,scene,is_night)
    local position=scene.machine.position
    player.teleport({position.x,position.y-.6},scene.machine.surface)
    player.zoom=scene.band==5 and 1.25 or 2
    scene.machine.surface.always_day=false
    scene.machine.surface.daytime=is_night and .5 or 0
    scene.machine.surface.freeze_daytime=true
end
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not next_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=player.surface
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-48,-48},{48,48}}}) do entity.destroy() end
        local tiles={}
        for x=-48,48 do for y=-48,48 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles);surface.destroy_decoratives{area={{-48,-48},{48,48}}}
        for band,name in ipairs{"steel-chest","stone-furnace","assembling-machine-1","ei-geothermal-exchanger","ei-geothermal-abyssal-boring-rig"} do
            for stage=1,4 do
                local position={(stage-2.5)*18,(band-3)*16}
                local machine=surface.create_entity{name=name,position=position,force="player"}
                if machine.is_updatable then machine.disabled_by_script=true end
                local cocoon=surface.create_entity{name="ei-mantle-bloom-cocoon",position=machine.position,force="enemy",snap_to_grid=false}
                cocoon.graphics_variation=(band-1)*4+stage
                scenes[#scenes+1]={machine=machine,cocoon=cocoon,band=band,stage=stage}
            end
        end
        if clarity then
            index=4 -- Final stage only; reuse the existing full stage inventory.
            warm_camera(player,scenes[index],false)
        end
        next_tick=tick+(clarity and 360 or 30);return
    end
    if tick<next_tick then return end
    if camera_pending then
        warm_camera(player,scenes[index] or scenes[12],night)
        camera_pending=false;next_tick=tick+(night and 180 or 360)
        return
    end
    local scene=scenes[index]
    if not scene then
        if config.parameters.upper_motion_check and pulse_sample<33 then
            local target=scenes[12] -- 3-tile upper pilot, final rescue stage.
            local position=target.machine.position
            local surface=target.machine.surface
            pulse_start=pulse_start or tick
            local path="geothermal-visual/encasement-motion-"..pulse_sample..".png"
            game.take_screenshot{player=player,surface=target.machine.surface,position={position.x,position.y-.6},
                resolution={640,640},zoom=2,path=path,show_gui=false,show_entity_info=false,daytime=0,
                anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            checks[#checks+1]={name=path.."-intact-stage-and-deadline-free-scene",passed=target.machine.valid
                and target.cocoon.valid and target.cocoon.graphics_variation==12}
            checks[#checks+1]={name=path.."-ten-tick-sampling",passed=tick-pulse_start==pulse_sample*10}
            if clarity then
                checks[#checks+1]={name=path.."-actual-daylight",passed=surface.freeze_daytime
                    and surface.daytime==0 and surface.darkness<.1}
            end
            -- Samples span one complete cycle; sample zero is not an atlas-phase claim.
            frames[#frames+1]={path=path,band=3,stage=4,pulse_sample=pulse_sample,tick=tick,zoom=2,
                elapsed_ticks=tick-pulse_start,daytime=surface.daytime,darkness=surface.darkness,
                always_day=surface.always_day,freeze_daytime=surface.freeze_daytime,
                camera={x=position.x,y=position.y-.6},fixed_camera_warmup=clarity and 360 or 0}
            game.set_wait_for_screenshots_to_finish()
            pulse_sample=pulse_sample+1;next_tick=tick+10;return
        end
        local expected=(clarity and 10 or 40)+(config.parameters.upper_motion_check and 33 or 0)
        local passed=#frames==expected
        for _,check in ipairs(checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
            scope=clarity and (config.parameters.upper_motion_check
                and "Staged encasement: final stages across five sizes and a full pulse after fixed-camera warmup; behavior excluded"
                or "Staged encasement: final stages across five sizes, day/night after fixed-camera warmup; retained pulse review reused")
                or "Staged encasement: all four stages over five native machine sizes, day/night; behavior excluded"},false)
        complete=true;return
    end
    local path="geothermal-visual/encasement-"..scene.band.."-"..scene.stage..(night and "-night.png" or "-day.png")
    local position=scene.machine.position
    local surface=scene.machine.surface
    if clarity then
        -- Frozen noon reports always_day=true in the native fixture; night must not.
        checks[#checks+1]={name=path.."-actual-lighting",passed=(not night or not surface.always_day)
            and surface.freeze_daytime and surface.daytime==(night and .5 or 0)
            and (night and surface.darkness>.5 or not night and surface.darkness<.1)}
    end
    game.take_screenshot{player=player,surface=scene.machine.surface,position={position.x,position.y-.6},
        resolution={640,640},zoom=scene.band==5 and 1.25 or 2,path=path,show_gui=false,show_entity_info=false,daytime=night and .5 or 0,
        anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    checks[#checks+1]={name=path.."-intact-and-stage",passed=scene.machine.valid and scene.cocoon.valid
        and scene.cocoon.graphics_variation==(scene.band-1)*4+scene.stage
        and scene.cocoon.position.x==scene.machine.position.x and scene.cocoon.position.y==scene.machine.position.y}
    frames[#frames+1]={path=path,band=scene.band,stage=scene.stage,night=night,machine=scene.machine.name,
        tick=tick,zoom=scene.band==5 and 1.25 or 2,camera={x=position.x,y=position.y-.6},
        daytime=surface.daytime,darkness=surface.darkness,always_day=surface.always_day,
        freeze_daytime=surface.freeze_daytime,
        fixed_camera_warmup=clarity and (night and 180 or 360) or 0,
        selection_box=scene.machine.selection_box,machine_position=scene.machine.position,cocoon_position=scene.cocoon.position}
    game.set_wait_for_screenshots_to_finish()
    if night then index=index+(clarity and 4 or 1) end
    night=not night
    if clarity then
        -- Leave the queued capture's world and camera intact through this update.
        camera_pending=scenes[index]~=nil or config.parameters.upper_motion_check
        next_tick=tick+1
    else
        next_tick=tick+15
    end
end
remote.add_interface("esir-geothermal-visual",{step=step})
