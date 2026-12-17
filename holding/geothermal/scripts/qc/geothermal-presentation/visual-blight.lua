-- Private all-variant adjacency review through the production ground registrar.
-- These unregistered art specimens do not claim colony or treatment behavior.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={},{},{}
local index,night,next_tick,complete=1,false,nil,false
local camera_pending,finish_pending=false,false

---@param player LuaPlayer
---@param scene table
local function position_camera(player,scene)
    player.teleport(scene.position,scene.surface)
    player.zoom=2
    scene.surface.always_day=false
    scene.surface.daytime=night and .5 or 0
    scene.surface.freeze_daytime=true
end

local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not next_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=player.surface
        surface.request_to_generate_chunks({32,0},3);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-16,-16},{80,16}}}) do entity.destroy() end
        for number,terrain in ipairs{{"grass-1","dirt-7"},{"sand-1","red-desert-0"},{"snow-flat","refined-concrete"}} do
            assert(prototypes.tile[terrain[1]] and prototypes.tile[terrain[2]])
            local centre=(number-1)*32
            local tiles={}
            for x=-8,8 do for y=-8,8 do
                tiles[#tiles+1]={name=terrain[x<0 and 1 or 2],position={centre+x,y}}
            end end
            surface.set_tiles(tiles)
            surface.destroy_decoratives{area={{centre-8,-8},{centre+8,8}}}
            local scene={surface=surface,position={centre,0},terrain=terrain,entities={}}
            for y=-2,1 do for x=-2,1 do
                local variation=((x+2)+(y+2))%4+1
                local entity=assert(surface.create_entity{name="ei-mantle-bloom-blight",
                    position={centre+x+.5,y+.5},force="enemy",snap_to_grid=false})
                entity.graphics_variation=variation
                scene.entities[#scene.entities+1]={entity=entity,variation=variation}
            end end
            -- Separate examples expose each silhouette and its unoccluded edge.
            for variation=1,4 do
                local entity=assert(surface.create_entity{name="ei-mantle-bloom-blight",
                    position={centre+(variation-2.5)*2,3.5},force="enemy",snap_to_grid=false})
                entity.graphics_variation=variation
                scene.entities[#scene.entities+1]={entity=entity,variation=variation}
            end
            scenes[#scenes+1]=scene
        end
        position_camera(player,scenes[index]);next_tick=tick+180
        return
    end
    if tick<next_tick then return end
    if finish_pending then
        local passed=#frames==6
        for _,check in ipairs(checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{
            passed=passed,run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            frames=frames,checks=checks,scope="Four staged blight variants, adjacent and isolated across three terrain edges, day/night"},false)
        complete=true;return
    end
    if camera_pending then
        position_camera(player,scenes[index]);camera_pending=false;next_tick=tick+180
        return
    end
    local scene=scenes[index]
    local path="geothermal-visual/blight-adjacency-"..index..(night and "-night.png" or "-day.png")
    local darkness=scene.surface.darkness
    -- Frozen noon reports always_day=true in the native fixture; night must not.
    checks[#checks+1]={name=path.."-actual-lighting",passed=(not night or not scene.surface.always_day)
        and scene.surface.freeze_daytime and scene.surface.daytime==(night and .5 or 0)
        and (night and darkness>.5 or not night and darkness<.1)}
    local observations={}
    for _,row in ipairs(scene.entities) do
        local entity=row.entity
        checks[#checks+1]={name=path.."-variant-"..#observations,
            passed=entity.valid and entity.graphics_variation==row.variation}
        observations[#observations+1]={position=entity.position,variation=entity.graphics_variation}
    end
    game.take_screenshot{player=player,surface=scene.surface,position=scene.position,
        resolution={640,640},zoom=2,path=path,show_gui=false,show_entity_info=false,
        anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,kind="blight-adjacency",tick=tick,terrain=scene.terrain,
        night=night,daytime=scene.surface.daytime,darkness=darkness,always_day=scene.surface.always_day,
        freeze_daytime=scene.surface.freeze_daytime,zoom=2,variants=observations}
    game.set_wait_for_screenshots_to_finish()
    if night then index=index+1 end
    night=not night
    -- Rendering follows this callback; keep its world intact until next tick.
    if scenes[index] then camera_pending=true;next_tick=tick+1;return end
    finish_pending=true;next_tick=tick+1
end
remote.add_interface("esir-geothermal-visual",{step=step})
