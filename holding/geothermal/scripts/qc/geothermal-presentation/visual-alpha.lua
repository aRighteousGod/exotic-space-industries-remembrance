-- Alpha integration capture: all canonical families, six terrains, day/night.
-- This verifies usable shipped sprites; connector/animation polish is deferred.
local config=require("__esir-qc-native-tests__.fixture-config")
local terrain={nauvis="grass-1",vulcanus="volcanic-ash-dark",fulgora="fulgoran-dunes",
    gleba="lowland-olive-blubber",aquilo="snow-flat",gaia="ei-gaia-grass-1"}
local names={"survey-station","boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig",
    "production-wellhead","reinjection-wellhead","sealed-loop-head","heat-export-head","exchanger",
    "binary-turbine","condensing-turbine","service-skid","relief-stack","vent-collector","containment-pylon",
    "quench-assembly","anomalous-separator","anomalous-converter","cultivation-vessel","sterile-barrier","purge-turret"}
local function step(tick)
    local player=game.players[1];if not player then return end
    local f=storage.ei.geothermal_alpha_visual
    if not f then
        f={scenes={},frames={},checks={},index=1,phase="position",next_tick=tick+120}
        storage.ei.geothermal_alpha_visual=f
        player.set_controller{type=defines.controllers.god};game.tick_paused=false
        local catalogue={}
        for _,name in ipairs(names) do catalogue[#catalogue+1]="ei-geothermal-"..name end
        for _,name in ipairs{"root","node","siphon","brood-loom","furnace","cocoon","blight","scavenger","carrier"} do
            catalogue[#catalogue+1]="ei-mantle-bloom-"..name
        end
        for _,name in ipairs{"nauvis","vulcanus","fulgora","gleba","aquilo","gaia"} do
            local surface=game.planets[name].surface or game.planets[name].create_surface()
            local origin={x=2048,y=2048};local area={{2006,2006},{2090,2090}}
            surface.request_to_generate_chunks(origin,3);surface.force_generate_chunk_requests()
            for _,entity in ipairs(surface.find_entities_filtered{area=area}) do
                if entity.type~="character" then entity.destroy() end
            end
            local tiles={};for x=2006,2090 do for y=2006,2090 do tiles[#tiles+1]={name=terrain[name],position={x,y}} end end
            surface.set_tiles(tiles);surface.freeze_daytime=true;surface.daytime=0
            local scene={planet=name,surface=surface,origin=origin,entities={}}
            for i,prototype in ipairs(catalogue) do
                local position={x=origin.x+((i-1)%6-2.5)*12,y=origin.y+(math.floor((i-1)/6)-2.5)*12}
                local entity=assert(surface.create_entity{name=prototype,position=position,force=player.force,
                    direction=({defines.direction.north,defines.direction.east,defines.direction.south,defines.direction.west})[(i-1)%4+1]})
                if entity.is_updatable then entity.disabled_by_script=true end
                entity.destructible=false
                scene.entities[#scene.entities+1]=entity
                rendering.draw_text{text=entity.localised_name,surface=surface,target={position.x,position.y+5},
                    color={1,1,1},scale=0.65,alignment="center"}
            end
            f.scenes[#f.scenes+1]=scene;player.force.chart(surface,area)
        end
        player.game_view_settings.show_controller_gui=false
        player.game_view_settings.show_entity_info=false
        return
    end
    if f.complete or tick<f.next_tick then return end
    local scene=f.scenes[f.index]
    if not scene then
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=#f.frames==12,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=f.frames,checks=f.checks,
            scope="Alpha canonical sprites on six terrains, day/night; representative facings, idle native placeholders; pipe polish deferred"},false)
        f.complete=true;return
    end
    if f.phase=="position" then
        player.teleport(scene.origin,scene.surface);f.phase="day";f.next_tick=tick+60;return
    end
    local night=f.phase=="night"
    local path="geothermal-visual/alpha-"..scene.planet..(night and "-night.png" or "-day.png")
    game.take_screenshot{player=player,surface=scene.surface,position=scene.origin,resolution={2688,2688},zoom=1,
        path=path,show_gui=false,show_entity_info=false,daytime=night and 0.5 or 0,anti_alias=true,
        force_render=true,hide_clouds=true,hide_fog=true}
    f.frames[#f.frames+1]={path=path,planet=scene.planet,night=night,canonical_families=#scene.entities,alpha=true}
    for _,entity in ipairs(scene.entities) do f.checks[#f.checks+1]={name=scene.planet.."-"..entity.name,passed=entity.valid} end
    f.phase=night and "position" or "night";f.next_tick=tick+60
    if night then f.index=f.index+1 end
end
remote.add_interface("esir-geothermal-visual",{step=step})
