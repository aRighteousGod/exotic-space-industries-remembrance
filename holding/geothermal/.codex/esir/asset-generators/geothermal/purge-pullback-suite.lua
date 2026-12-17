-- Private simultaneous eight-direction native/controller lifecycle witness.
local model={}
local ei_lib=require("__exotic-space-industries-remembrance__/lib/lib")
local balance=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local config=require("support").config
local scenes,events,trace,checks={},{},{},{}
local start_tick
script.on_load(function()
    local saved=storage.purge_pullback_fixture
    scenes,events,trace,checks=saved.scenes,saved.events,saved.trace,saved.checks
    start_tick=saved.start_tick
end)
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
script.on_event(defines.events.on_script_trigger_effect,function(event)
    local role=event.effect_id==balance.purge_foam_start_effect and "start"
        or event.effect_id==balance.purge_foam_created_effect and "native"
        or event.effect_id==balance.ground_impact_effect and "damage"
        or event.effect_id=="purge-pullback-visual" and "visual"
        or event.effect_id=="purge-pullback-landed" and "landed"
    if not role then return end
    local source=ei_lib.get_valid_entity(event.source_entity)
    local owner
    if role=="visual" and source then
        local p=source.position
        for _,scene in ipairs(scenes) do
            if scene.group==0 and ei_lib.entity_check(scene.body) then
                local b=scene.body.position
                if (p.x-b.x)^2+(p.y-b.y)^2<16 then owner=scene.heading;break end
            end
        end
    end
    events[#events+1]={tick=event.tick,role=role,owner=owner,source=source and source.name,
        source_position=event.source_position,target_position=event.target_position,
        entity_position=source and source.position}
end)
function model.init()
    storage.purge_pullback_fixture={scenes=scenes,events=events,trace=trace,checks=checks}
    local surface=game.create_surface("purge-pullback",{width=640,height=640,autoplace_settings={
        entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({128,128},9);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
    for heading=0,8 do for group=0,1 do
        -- Keep the long-range quality target away from the other firing lanes,
        -- including its thirty-tile out-of-range excursion.
        local x=heading==8 and 256 or heading%4*64
        local y=(heading==8 and 64 or math.floor(heading/4)*64)+group*192
        local tiles={}
        for tx=x-20,x+20 do for ty=y-20,y+20 do tiles[#tiles+1]={name="grass-1",position={tx,ty}} end end
        surface.set_tiles(tiles)
        local body=assert(surface.create_entity{name=group==0 and "ei-geothermal-purge-turret" or "esir-qc-pullback-baseline",
            position={x,y},direction=(heading%8)*2,force="player",quality=heading==8 and "legendary" or "normal"})
        local p=body.position;local a=heading*math.pi/4
        local distance=heading==8 and 22 or 10
        local target=assert(surface.create_entity{name="ei-mantle-bloom-root",position={p.x+math.sin(a)*distance,p.y-math.cos(a)*distance},
            force="enemy",snap_to_grid=false})
        scenes[#scenes+1]={body=body,target=target,home=target.position,heading=heading,group=group}
    end end
end
function model.poll(tick)
    start_tick=start_tick or tick
    storage.purge_pullback_fixture.start_tick=start_tick
    local age=tick-start_tick
    for _,scene in ipairs(scenes) do
        local body,target=scene.body,scene.target
        if age<2560 then
            target.health=target.max_health
            if age==120 or age==820 then body.disabled_by_script=true end
            if age==140 then body.disabled_by_script=false end
            if age==300 then body.clear_fluids() end
            if age>=360 and age<420 then
                local a=scene.heading*math.pi/4
                local slide=math.sin((age-360)/60*math.pi*2)*1.5
                assert(target.teleport({scene.home.x+math.cos(a)*slide,scene.home.y+math.sin(a)*slide}))
            elseif age==420 then assert(target.teleport(scene.home)) end
            if age==430 then
                local position,surface=target.position,target.surface
                target.destroy()
                target=assert(surface.create_entity{name="ei-mantle-bloom-root",position=position,
                    force="enemy",snap_to_grid=false})
                scene.target=target
            end
            if age==640 then
                local a=scene.heading*math.pi/4
                assert(target.teleport({scene.home.x+math.sin(a)*30,scene.home.y-math.cos(a)*30}))
            elseif age==700 then assert(target.teleport(scene.home)) end
            if age<960 and not(age>=300 and age<320) then body.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
            if age==819 then scene.damage=body.damage_dealt end
            if age==960 then scene.before=body.damage_dealt;body.clear_fluids() end
            if age==970 then
                body.disabled_by_script=false
                scene.supplied=body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
            end
            if age==2559 then
                scene.finite_damage=body.damage_dealt-scene.before
                scene.remaining=body.get_fluid_count("ei-geothermal-sterilant")
            end
        elseif age==2560 then body.destroy();target.destroy() end
    end
    local snapshot=remote.call("purge-pullback-qc","snapshot")
    trace[#trace+1]={tick=tick,age=age,state=snapshot}
    if config.checkpoint and age==100 then
        return {complete=true,checks={{name="checkpoint-nine-active-streams",passed=snapshot.entries==9 and snapshot.due==9}}}
    end
    if age<2600 then return end
    local counts={start=0,native=0,damage=0,visual=0,landed=0}
    for _,event in ipairs(events) do counts[event.role]=counts[event.role]+1 end
    for index=1,#scenes,2 do
        local candidate,baseline=scenes[index],scenes[index+1]
        local handed_off=0
        for _,event in ipairs(events) do
            if event.role=="visual" and event.owner==candidate.heading
                and event.tick>=start_tick+580 and event.tick<start_tick+620 then handed_off=handed_off+1 end
        end
        check("replacement-visual-resumed-"..candidate.heading,handed_off>=8,handed_off)
        check("finite-damage-parity-"..candidate.heading,candidate.finite_damage>0
            and candidate.finite_damage==baseline.finite_damage,{candidate=candidate.finite_damage,baseline=baseline.finite_damage})
        check("finite-fluid-parity-"..candidate.heading,candidate.supplied==baseline.supplied
            and candidate.remaining==baseline.remaining,{candidate=candidate.remaining,baseline=baseline.remaining})
    end
    check("paired-all-native-starts",counts.start==counts.native and counts.native>=16,counts)
    check("continuous-visual-delivery",counts.visual>700 and counts.landed>700,counts)
    check("all-custody-retired",snapshot.entries==0 and snapshot.due==0,snapshot)
    for _,row in ipairs(trace) do
        if row.age==100 then check("all-eight-and-quality-range-admitted",row.state.entries==9,row.state) end
        if row.age==150 then check("short-stop-custody-survives",row.state.entries==9,row.state) end
        if row.age==620 then check("replacement-targets-readmitted",row.state.entries==9,row.state) end
    end
    helpers.write_file("purge-pullback-trace.json",helpers.table_to_json{
        events=events,trace=trace,counts=counts,checks=checks,start_tick=start_tick},false)
    return {complete=true,checks=checks,metrics={counts=counts}}
end
return model
