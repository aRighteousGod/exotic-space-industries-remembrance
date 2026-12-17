-- Distinct native frames witness animation, including disabled-by-script state.
local config=require("__esir-qc-native-tests__.fixture-config")
local bodies,frames,checks,start={}, {}, {}, nil
local modes={"crafting","no-recipe","disabled"}
local finished=false
local function step(tick)
    local player=game.players[1]
    if not player or finished then return end
    if not start then
        start=tick
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=player.surface
        surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-16,-16},{16,16}}}) do entity.destroy() end
        local tiles={}
        for x=-16,16 do for y=-16,16 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles);surface.destroy_decoratives{area={{-16,-16},{16,16}}}
        for index=1,2 do bodies[index]=surface.create_entity{name="esir-geothermal-animation-probe-"..index,position={(index-1)*5,0},force="player"} end
    end
    local elapsed=tick-start
    local phase=math.floor(elapsed/120)+1
    if phase>3 then
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=true,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
            scope="Native animation clock probe; pixel comparison required"},false)
        finished=true;return
    end
    local offset=elapsed%120
    if offset==0 then
        for _,body in ipairs(bodies) do
            body.disabled_by_script=false
            if phase==2 then body.set_recipe(nil) else body.set_recipe("esir-geothermal-animation-probe") end
            body.disabled_by_script=phase==3
        end
    end
    if offset==25 or offset==42 or offset==63 then
        for index,body in ipairs(bodies) do
            local path="geothermal-visual/clock-"..index.."-"..modes[phase].."-"..offset..".png"
            game.take_screenshot{player=player,surface=body.surface,position=body.position,resolution={160,160},zoom=2,
                path=path,show_gui=false,show_entity_info=false,daytime=0,anti_alias=false,force_render=true,hide_clouds=true,hide_fog=true}
            frames[#frames+1]={path=path,tick=tick,phase=modes[phase],constant_speed=index==2,
                disabled_by_script=body.disabled_by_script,status=body.status,recipe=body.get_recipe() and body.get_recipe().name,
                crafting_progress=body.crafting_progress}
        end
    end
end
remote.add_interface("esir-geothermal-visual",{step=step})
