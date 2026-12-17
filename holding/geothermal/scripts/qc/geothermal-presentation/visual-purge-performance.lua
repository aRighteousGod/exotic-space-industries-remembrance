-- Private graphics benchmark. The shared fixture dispatcher supplies event ticks.
-- All 32 bodies/targets and the camera are identical across population comparisons.
-- Selected cannons keep firing after the terminal marker until the engine exits;
-- no screenshots, state transitions or periodic logs disturb the measured tail.
local config=require("__esir-qc-native-tests__.fixture-config")
local bloom=require("scripts/control/mantle-bloom")
local geothermal_config=require("lib/geothermal-config")
local count=config.parameters.foam_performance
assert(count==1 or count==8 or count==32)
local scenes={}
local started,all_firing,ready,written,overlap_key,overlap_expiry
local checks={}

-- Identical diagnostic callbacks stay enabled on both comparison sides. Their
-- in-memory observer overhead is included; no event logging or capture occurs.
local function observe(event)
    if event.effect_id=="foam-library-start" then
        for _,scene in ipairs(scenes) do
            if scene.body==event.source_entity then scene.muzzle=event.source_position;return end
        end
    elseif event.effect_id=="esir-qc-purge-performance-visual" then
        local entity=event.source_entity
        assert(entity and entity.valid)
        local closest,distance,second
        for _,scene in ipairs(scenes) do
            if scene.muzzle then
                local p,m=entity.position,scene.muzzle
                local d=(p.x-m.x)^2+(p.y-m.y)^2
                if not distance or d<distance then second=distance;closest,distance=scene,d
                elseif not second or d<second then second=d end
            end
        end
        assert(closest and distance<4 and (not second or second-distance>1),"Ambiguous benchmark visual owner")
        assert(closest.active,"Inactive benchmark body emitted")
        if closest.last_visual then
            local gap=event.tick-closest.last_visual
            closest.maximum_visual_gap=math.max(closest.maximum_visual_gap or 0,gap)
            if ready then assert(gap==4,"Measured cosmetic stream cadence changed") end
        end
        closest.visual_count=(closest.visual_count or 0)+1;closest.last_visual=event.tick
    end
end

-- Profile only the bounded owner on copied, native-generated sterile records.
-- All copying, assertions and logging occur outside the measured calls. The
-- supplied graphics scene continues unchanged after its later ready marker.
---@param tick MapTick
local function cleanup_profile(tick)
    local ground=bloom.state()
    local snapshot=table.deepcopy{sterilized=ground.sterilized,sterile_queue=ground.sterile_queue}
    local before=helpers.table_to_json(snapshot)
    local population=table_size(snapshot.sterilized)
    local earliest,latest=math.huge,0
    for _,expiry in pairs(snapshot.sterilized) do
        earliest=math.min(earliest,expiry);latest=math.max(latest,expiry)
    end
    assert(population>0 and #snapshot.sterile_queue.nodes==population)
    helpers.write_file("purge-cleanup-times.tsv","kind\trepetition\tdispatch\tretired\tduration\n",false)
    local repetitions,dispatches=12,0
    for repetition=-2,repetitions do
        local copy=table.deepcopy(snapshot)
        local dispatched,retired_total=0,0
        while #copy.sterile_queue.nodes>0 do
            local count_before=#copy.sterile_queue.nodes
            local timer=helpers.create_profiler()
            bloom.qc.sterile_step(copy,latest)
            timer.stop()
            local retired=count_before-#copy.sterile_queue.nodes
            assert(retired>0 and retired<=geothermal_config.growth_budget)
            dispatched=dispatched+1;retired_total=retired_total+retired
            if repetition>0 then
                helpers.write_file("purge-cleanup-times.tsv",{"","drain\t",repetition,"\t",dispatched,
                    "\t",retired,"\t",timer,"\n"},true)
            end
        end
        assert(retired_total==population and next(copy.sterilized)==nil and next(copy.sterile_queue.indices)==nil)
        if repetition>0 then dispatches=dispatches+dispatched end
    end
    local empty={sterilized={},sterile_queue={nodes={},indices={}}}
    for sample=1,128 do
        local timer=helpers.create_profiler()
        bloom.qc.sterile_step(empty,latest)
        timer.stop()
        helpers.write_file("purge-cleanup-times.tsv",{"","empty\t",sample,"\t1\t0\t",timer,"\n"},true)
    end
    assert(before==helpers.table_to_json{sterilized=ground.sterilized,sterile_queue=ground.sterile_queue})
    helpers.write_file("purge-cleanup-profile.json",helpers.table_to_json{
        run_id=config.run_id,input_hash=config.input_hash,engine=script.active_mods.base,
        active=count,population=population,repetitions=repetitions,warmup_drains=3,
        dispatches=dispatches,budget=geothermal_config.growth_budget,empty_samples=128,
        actual_tick=tick,synthetic_cleanup_tick=latest,earliest_expiry=earliest,
        latest_expiry=latest,source_unchanged=true,
        scope="Sterile-owner CPU cleanup on copied native-generated state; synthetic expiry tick; copying and logging excluded"},false)
end

---@param tick uint64
local function step(tick)
    local player=game.players[1]
    if not player then return end
    assert(game.speed==1,"Performance fixture requires normal game speed")
    if not started then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        -- Registered Nauvis ground exercises the production sterilization owner.
        -- Unknown private surfaces intentionally remain protected.
        local surface=game.planets.nauvis.surface
        surface.request_to_generate_chunks({0,0},4);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-80,-80},{80,80}}}) do
            if entity.type~="character" then entity.destroy() end
        end
        surface.destroy_decoratives{area={{-80,-80},{80,80}}}
        local tiles={}
        for x=-70,70 do for y=-60,60 do tiles[#tiles+1]={name="grass-1",position={x,y}} end end
        surface.set_tiles(tiles)
        surface.always_day=false;surface.freeze_daytime=true
        surface.daytime=config.parameters.foam_performance_night and .5 or 0
        for row=1,4 do for column=1,8 do
            local index=(row-1)*8+column
            local body=assert(surface.create_entity{name="ei-geothermal-purge-turret",
                position={(column-4.5)*6,(row-2.5)*14},force="player",direction=0,
                create_build_effect_smoke=false})
            local p=body.position
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x,p.y-6},snap_to_grid=false,create_build_effect_smoke=false})
            scenes[index]={body=body,target=target,damage=0,debit=0,last_fluid=0,active=index<=count,
                sterile_key=surface.index..":"..math.floor(target.position.x)..":"..math.floor(target.position.y)}
            body.disabled_by_script=index>count
        end end
        player.teleport({0,-3},surface);player.zoom=.4
        player.force.chart(surface,{{-80,-80},{80,80}})
        if count>1 then
            local first,second=scenes[1].target.position,scenes[2].target.position
            overlap_key=surface.index..":"..math.floor((first.x+second.x)/2)..":"..math.floor(first.y)
        end
        game.speed=1
        started=tick;return
    end
    local firing=0
    for _,scene in ipairs(scenes) do
        assert(ei_lib.entity_check(scene.body) and ei_lib.entity_check(scene.target),"Performance scene lost an entity")
        local damage=scene.target.max_health-scene.target.health
        scene.damage=scene.damage+damage
        if damage>0 then scene.last_impact=tick end
        scene.target.health=scene.target.max_health
        assert(scene.body.active==scene.active,"Performance fixture population changed")
        if scene.active then
            local remaining=scene.body.get_fluid_count("ei-geothermal-sterilant")
            local debit=scene.last_fluid-remaining
            scene.debit=scene.debit+debit
            if debit>0 then scene.last_debit=tick end
            scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
            scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
            if scene.body.shooting_target and scene.last_debit and tick-scene.last_debit<=120
                and scene.last_impact and tick-scene.last_impact<=120 then firing=firing+1 end
        end
    end
    if firing==count then all_firing=all_firing or tick else
        assert(not ready,"A supplied cannon stopped during the measured steady scene")
        all_firing=nil
    end
    assert(all_firing or tick-started<600,"Performance scene did not start all cannons")
    if all_firing and not ready and tick-all_firing>=600 then
        ready=tick
        local foam=assert(storage.ei.geothermal_purge_foam)
        assert(table_size(foam.entries)==count and #foam.due.nodes==count)
        local ground=bloom.state()
        for _,scene in ipairs(scenes) do
            if scene.active then
                assert(scene.visual_count and scene.visual_count>=10 and tick-scene.last_visual<=4)
                scene.window_visual=scene.visual_count
                scene.first_expiry=ground.sterilized[scene.sterile_key]
                assert(scene.first_expiry,"Performance scene did not sterilize every active target")
            end
        end
        if overlap_key then
            overlap_expiry=ground.sterilized[overlap_key]
            assert(overlap_expiry,"Adjacent impacts did not cover their shared tile")
        end
        cleanup_profile(tick)
        helpers.write_file("purge-performance-ready.json",helpers.table_to_json{
            run_id=config.run_id,input_hash=config.input_hash,tick=tick,active=count,
            warmup_ticks=tick-all_firing,camera={x=0,y=-3,zoom=.4},
            daytime=scenes[1].body.surface.daytime,darkness=scenes[1].body.surface.darkness},false)
    end
    if ready then
        local foam=assert(storage.ei.geothermal_purge_foam)
        assert(table_size(foam.entries)==count and #foam.due.nodes==count)
        for _,scene in ipairs(scenes) do
            if scene.active then
                assert(scene.last_visual and tick-scene.last_visual<=4,"Benchmark lost visual delivery")
                if tick>ready and (tick-ready)%40==0 then
                    assert(scene.visual_count-scene.window_visual==10,"Incomplete40tick visual window")
                    scene.window_visual=scene.visual_count
                end
            else assert(not scene.visual_count,"Inactive benchmark visual count") end
        end
    end
    if not written and tick-started>=3000 then
        checks[#checks+1]={name="complete-warmed-constant-population",passed=ready~=nil and firing==count,
            active=count,bodies=#scenes,ready_tick=ready,terminal_tick=tick}
        local totals={damage=0,debit=0}
        for _,scene in ipairs(scenes) do
            totals.damage=totals.damage+scene.damage;totals.debit=totals.debit+scene.debit
        end
        checks[#checks+1]={name="native-damage-and-fluid-flow",passed=totals.damage>0 and totals.debit>0,totals=totals}
        local ground=bloom.state()
        local refreshed,expiries=true,{}
        for index,scene in ipairs(scenes) do
            if scene.active then
                local expiry=ground.sterilized[scene.sterile_key]
                refreshed=refreshed and scene.first_expiry~=nil and expiry~=nil and expiry>scene.first_expiry
                expiries[#expiries+1]={index=index,key=scene.sterile_key,first=scene.first_expiry,current=expiry}
            end
        end
        checks[#checks+1]={name="native-ground-treatment-refresh",passed=refreshed and next(ground.pending_ground)==nil,
            expiries=expiries,
            treated_tiles=table_size(ground.sterilized),queued_tiles=#ground.sterile_queue.nodes,
            target_spacing=6}
        if overlap_key then
            local copies=0
            for _,node in ipairs(ground.sterile_queue.nodes) do
                if node.key==overlap_key then copies=copies+1 end
            end
            local expiry=ground.sterilized[overlap_key]
            local index=ground.sterile_queue.indices[overlap_key]
            local node=index and ground.sterile_queue.nodes[index]
            checks[#checks+1]={name="overlap-one-refreshed-queue-entry",passed=expiry~=nil and expiry>overlap_expiry
                and copies==1 and node~=nil and node.key==overlap_key and node.due<=expiry,
                key=overlap_key,first_expiry=overlap_expiry,current_expiry=expiry,copies=copies}
        end
        local passed=true
        for _,check in ipairs(checks) do passed=passed and check.passed end
        local visual={}
        for index,scene in ipairs(scenes) do visual[index]={active=scene.active,count=scene.visual_count or 0,
            last_tick=scene.last_visual,maximum_gap=scene.maximum_visual_gap} end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames={},checks=checks,
            scope="Fixed 32 bodies, selected supplied cannons; tail remains active after this marker",
            performance={active=count,ready_tick=ready,terminal_tick=tick,camera={x=0,y=-3,zoom=.4},
                daytime=scenes[1].body.surface.daytime,darkness=scenes[1].body.surface.darkness,
                visual_delivery=visual,observer_overhead="Identical in-memory creation counters and controller assertions on both sides; included in measured cost"}},false)
        written=true
    end
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
