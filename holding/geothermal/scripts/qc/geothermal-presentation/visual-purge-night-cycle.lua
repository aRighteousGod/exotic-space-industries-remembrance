-- Actual night with the final production catalogue. Eight isolated chassis
-- retain identical cameras through supplied fire, a target turn and shutdown.
-- Native light cessation is an appearance verdict on the captured quiet state.
local config=require("__esir-qc-native-tests__.fixture-config")
local terrain={"grass-1","volcanic-ash-dark","fulgoran-dunes","lowland-olive-blubber","snow-flat","ei-gaia-grass-1"}
local scenes,frames,checks={},{},{}
local surface,started,warm,phase_tick,complete
local phase="sustained"
local turn_only=config.parameters.foam_night_turn_only==true

---@param tick MapTick
local function capture(tick)
    local player=game.players[1]
    assert(surface.daytime==.5 and surface.freeze_daytime and surface.darkness>.5)
    for index,scene in ipairs(scenes) do
        local body=scene.body
        local path="geothermal-visual/purge-night-cycle-"..phase.."-"..(index-1)..".png"
        player.teleport(body.position,surface)
        game.take_screenshot{player=player,surface=surface,position=scene.camera,
            resolution={800,640},zoom=.85,path=path,show_gui=false,anti_alias=true,
            force_render=true,hide_clouds=true,hide_fog=true}
        local quiet=phase=="stopped"
        local fluid=body.get_fluid_count("ei-geothermal-sterilant")
        local target=body.shooting_target
        local passed=quiet and target==nil and fluid==0
            or not quiet and target==scene.target and scene.damage>0 and scene.debit>0
        if phase=="turning" then
            passed=passed and math.abs(body.orientation-scene.firing_orientation)>1e-5
        end
        checks[#checks+1]={name=phase.."-native-state-"..(index-1),passed=not not passed,
            fluid=fluid,damage=scene.damage,debit=scene.debit,status=body.status}
        frames[#frames+1]={path=path,kind="actual-night-cycle",phase=phase,chassis=index-1,
            tick=tick,daytime=surface.daytime,darkness=surface.darkness,tile=scene.tile,
            orientation=body.orientation,body_position=body.position,camera=scene.camera,
            target_position=scene.target.valid and scene.target.position or nil,
            status=body.status,fluid=fluid,damage=scene.damage,debit=scene.debit}
    end
    game.set_wait_for_screenshots_to_finish()
end

local function finish()
    local passed=#frames==(turn_only and 8 or 24)
    for _,check in ipairs(checks) do passed=passed and check.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,
        run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
        frames=frames,checks=checks,scope=turn_only and "Actual-night active changed-head lighting,8 chassis; accepted sustained/stopped views reused"
            or "Actual-night final production light,8 chassis and native head turns;240-tick quiet tail"},false)
    complete=true
end

---@param tick MapTick
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not started then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        surface=game.create_surface("purge-production-night",{width=256,height=160,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},5);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        local tiles={}
        for x=-110,110 do for y=-60,60 do tiles[#tiles+1]={name="snow-flat",position={x,y}} end end
        surface.set_tiles(tiles)
        surface.always_day=false;surface.daytime=.5;surface.freeze_daytime=true
        for facing=0,7 do
            local body=assert(surface.create_entity{name="ei-geothermal-purge-turret",
                position={(facing%4-1.5)*56,(math.floor(facing/4)-.5)*56},
                force="player",direction=facing*2})
            local p=body.position
            local tile=terrain[facing%#terrain+1];local patch={}
            for x=math.floor(p.x)-26,math.floor(p.x)+26 do for y=math.floor(p.y)-26,math.floor(p.y)+26 do
                patch[#patch+1]={name=tile,position={x,y}}
            end end
            surface.set_tiles(patch)
            local angle=facing*math.pi/4
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+math.sin(angle)*9,p.y-math.cos(angle)*9},snap_to_grid=false})
            scenes[#scenes+1]={body=body,target=target,angle=angle,tile=tile,damage=0,debit=0,last_fluid=0,
                camera={x=p.x+math.sin(angle)*4.5,y=p.y-math.cos(angle)*4.5}}
        end
        player.teleport({0,0},surface);player.force.chart(surface,{{-110,-60},{110,60}})
        started=tick;return
    end
    local firing=true
    for _,scene in ipairs(scenes) do
        assert(scene.body.valid)
        if scene.target.valid then
            local damage=scene.target.max_health-scene.target.health
            scene.damage=scene.damage+damage
            if damage>0 then scene.last_hit=tick end
            scene.target.health=scene.target.max_health
        end
        local remaining=scene.body.get_fluid_count("ei-geothermal-sterilant")
        scene.debit=scene.debit+scene.last_fluid-remaining
        if phase~="stopped" then scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
        scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
        firing=firing and scene.body.shooting_target==scene.target and scene.last_hit~=nil and tick-scene.last_hit<=30
    end
    if phase=="sustained" then
        if firing then warm=warm or tick else warm=nil end
        assert(warm or tick-started<600,"Production night fixture did not start all eight cannons")
        if not warm or tick-warm<120 then return end
        if not turn_only then capture(tick) end
        -- Screenshot rendering follows this callback. Leave the captured world
        -- intact until the next tick rather than moving the target immediately.
        phase="turn-setup";phase_tick=tick;return
    end
    if phase=="turn-setup" then
        for _,scene in ipairs(scenes) do
            scene.firing_orientation=scene.body.orientation
            local angle=scene.angle+math.pi/4
            local p=scene.body.position
            assert(scene.target.teleport({p.x+math.sin(angle)*9,p.y-math.cos(angle)*9},nil,false,false))
        end
        phase="turning";phase_tick=tick;return
    end
    if phase=="turning" then
        if tick-phase_tick<12 then return end
        capture(tick)
        phase=turn_only and "turn-only-finish" or "stop-setup";phase_tick=tick;return
    end
    if phase=="turn-only-finish" then finish();return end
    if phase=="stop-setup" then
        for _,scene in ipairs(scenes) do
            scene.target.destroy()
            for storage_index=1,scene.body.fluids_count do
                scene.body.remove_fluid(storage_index,10000)
            end
            scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
        end
        phase="stopped";phase_tick=tick;return
    end
    if tick-phase_tick<240 then return end
    capture(tick)
    finish()
end
remote.add_interface("esir-geothermal-visual",{step=step})
