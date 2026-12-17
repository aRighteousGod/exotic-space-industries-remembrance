-- Private actual-night comparison. Native lights and native firing settle before
-- matched captures. Screenshot daytime overrides cannot satisfy this witness.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={},{},{}
local surface,started,warm,next_capture,complete
local sample=0

---@param tick MapTick
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not started then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        surface=game.create_surface("purge-actual-night",{width=224,height=96,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},4);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        local tiles={}
        for x=-88,88 do for y=-32,32 do tiles[#tiles+1]={name="snow-flat",position={x,y}} end end
        surface.set_tiles(tiles)
        surface.always_day=false;surface.daytime=.5;surface.freeze_daytime=true
        for index,name in ipairs{"ei-geothermal-purge-turret","esir-qc-purge-night-control","esir-qc-purge-night-muzzle"} do
            local body=assert(surface.create_entity{name=name,position={(index-2)*48,0},
                force="player",direction=defines.direction.northeast})
            local p=body.position
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+9/math.sqrt(2),p.y-9/math.sqrt(2)},snap_to_grid=false})
            scenes[index]={body=body,target=target,label=({"on","off","muzzle"})[index],damage=0,debit=0,last_fluid=0}
        end
        player.teleport({0,0},surface);player.force.chart(surface,{{-88,-32},{88,32}})
        started=tick;return
    end
    local firing=true
    for _,scene in ipairs(scenes) do
        assert(scene.body.valid and scene.target.valid)
        local damage=scene.target.max_health-scene.target.health
        scene.damage=scene.damage+damage
        if damage>0 then scene.last_hit=tick end
        scene.target.health=scene.target.max_health
        local remaining=scene.body.get_fluid_count("ei-geothermal-sterilant")
        scene.debit=scene.debit+scene.last_fluid-remaining
        scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
        firing=firing and scene.body.shooting_target==scene.target and scene.last_hit~=nil and tick-scene.last_hit<=30
    end
    if firing then warm=warm or tick else warm=nil end
    assert(warm or tick-started<600,"Night comparison did not start native firing")
    if not warm or tick-warm<120 or next_capture and tick<next_capture then return end
    assert(surface.daytime==.5 and surface.freeze_daytime and not surface.always_day and surface.darkness>.5)
    for _,scene in ipairs(scenes) do
        local body,target=scene.body,scene.target
        local path="geothermal-visual/purge-night-light-"..scene.label.."-"..string.format("%02d",sample)..".png"
        game.take_screenshot{player=player,surface=surface,
            position={(body.position.x+target.position.x)/2,(body.position.y+target.position.y)/2},
            resolution={800,640},zoom=.85,path=path,show_gui=false,anti_alias=true,
            force_render=true,hide_clouds=true,hide_fog=true}
        frames[#frames+1]={path=path,kind="actual-night-light",light=scene.label,sample=sample,tick=tick,
            daytime=surface.daytime,darkness=surface.darkness,warm_ticks=tick-warm,
            damage=scene.damage,debit=scene.debit,target=body.shooting_target.unit_number,
            orientation=body.orientation,status=body.status}
    end
    sample=sample+1;next_capture=tick+3
    if sample==8 then
        for _,scene in ipairs(scenes) do
            checks[#checks+1]={name="actual-night-native-firing-"..scene.label,
                passed=scene.damage>0 and scene.debit>0 and scene.body.shooting_target==scene.target,
                damage=scene.damage,debit=scene.debit}
        end
        local passed=#frames==24
        for _,check in ipairs(checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,
            run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
            frames=frames,checks=checks,scope="Actual-night native light-on/off comparison after120 firing ticks"},false)
        complete=true
    end
end
remote.add_interface("esir-geothermal-visual",{step=step})
