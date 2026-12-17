-- Execute the same exact scene fixture as headless acceptance, then photograph
-- each native simulation at its authored camera. No player-world state is used.
local config=require("__esir-qc-native-tests__.fixture-config")
local suite=require("__esir-qc-native-tests__.native-suite")
local start,report,next_tick,index,night,complete=nil,nil,nil,1,false,false
local frames={}
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not start then
        start=tick
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        player.game_view_settings.show_entity_info=false
    end
    local result=suite.poll(tick)
    if result.complete then report=result;next_tick=tick+30 end
    if not report or tick<next_tick then return end
    local scene=suite.inspect_scenes()[index]
    if not scene then
        local passed=#frames==62
        for _,check in ipairs(report.checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=report.checks,
            scope="Exact 31 native Factoriopedia scene contents, day/night at authored cameras; encyclopedia window excluded"},false)
        complete=true;return
    end
    local camera=scene.camera
    local path="geothermal-visual/scene-"..scene.row.name..(night and "-night.png" or "-day.png")
    player.teleport(camera.camera_position or {0,0},scene.surface)
    game.take_screenshot{player=player,surface=scene.surface,position=camera.camera_position or {0,0},
        resolution={800,640},zoom=camera.camera_zoom,path=path,show_gui=false,show_entity_info=false,
        daytime=night and 0.5 or 0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,entity=scene.row.name,night=night,camera=camera}
    if night then index=index+1 end
    night=not night;next_tick=tick+20
end
remote.add_interface("esir-geothermal-visual",{step=step})
