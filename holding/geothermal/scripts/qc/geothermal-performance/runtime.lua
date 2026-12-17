-- Private performance fixture: real native bodies and the production dispatcher.
-- Authored geology and external fluid/power supplies isolate script accounting.
-- LuaProfiler values are logged only; they never affect deterministic simulation.
local geothermal=require("scripts/control/geothermal")
local geology,wells,bloom=geothermal.geology,geothermal.wells,geothermal.bloom
local gui=require("scripts/control/geothermal-gui")
local scheduler=require("lib/runtime-scheduler")
local config=require("lib/geothermal-config")
local operations=require("scripts/control/geothermal-operations")
local visual=require("scripts/control/geothermal-visualization")
local support=require("__esir-qc-native-tests__.support")
local fixture={pairs={},checks={},metrics={},identities={},by_unit={}}
local phases={"empty","100-pairs","1000-pairs","dashboard-open","dashboard-closed","placement-overlays","saturated-commands","critical-colonies","saturated-settings","hazard-overlays"}
local current,profiler,measured,counts,maxima
local prefix="ei-geothermal-"
local function check(name,passed,detail) fixture.checks[#fixture.checks+1]={name=name,passed=not not passed,detail=detail} end
-- Private diagnostics remain outside the measured geothermal dispatcher. Record
-- the native cause before production teardown can invalidate an owned helper.
local death_event=defines.events.on_entity_died
local previous_death=script.get_event_handler(death_event)
local death_filters=script.get_event_filter(death_event)
script.on_event(death_event,function(event)
    local entity=event.entity
    local identity=entity.valid and fixture.by_unit[entity.unit_number]
    if identity then
        local death={tick=event.tick,damage=event.damage_type and event.damage_type.name,
            force=event.force and event.force.name}
        for _,key in ipairs{"cause","source"} do
            local source=event[key]
            if source and source.valid then death[key]={name=source.name,type=source.type,position=source.position} end
        end
        identity.death=death
    end
    if previous_death then previous_death(event) end
end,death_filters)
local original_pop=scheduler.deadline_pop_due
scheduler.deadline_pop_due=function(queue,tick)
    local result=original_pop(queue,tick)
    if current and result then
        local s=geology.state();local b=bloom.state()
        local category=queue==s.queue and "pairs" or queue==b.queue and "growth" or s.visualization and queue==s.visualization.queue and "views"
        if category then counts[category]=counts[category]+1 end
    end
    return result
end
local original_environment_pop=scheduler.queue_pop_queued
scheduler.queue_pop_queued=function(queue)
    local result=original_environment_pop(queue)
    if current and result and queue==geology.state().environment_queue then counts.environment=counts.environment+1 end
    return result
end
local original_tick=geothermal.tick
local original_queue_pop=scheduler.queue_pop
scheduler.queue_pop=function(queue)
    local result=original_queue_pop(queue)
    if current and result and queue==operations.state().queue then
        counts.operations=counts.operations+1
        if result.kind=="summary" then counts.summary=counts.summary+1 end
    end
    return result
end
geothermal.tick=function(event)
    if not current then original_tick(event);return end
    counts={pairs=0,growth=0,environment=0,operations=0,summary=0,views=0}
    local timer=helpers.create_profiler()
    original_tick(event)
    timer.stop();profiler.add(timer);measured=measured+1
    if current=="saturated-settings" then
        for _,index in ipairs{1,#fixture.fields} do
            local policy=fixture.fields[index].balance;local value=policy.yield
            if (value==0.25 or value==4) and policy.reserve==value and policy.stress==value and policy.maintenance==value then
                fixture.policy_observed[index..":"..value]=true
            end
        end
        for _,colony in ipairs(fixture.colonies) do fixture.growth_observed[colony.growth_multiplier]=true end
    end
    counts.combined=counts.growth+counts.environment
    for key,value in pairs(counts) do maxima[key]=math.max(maxima[key] or 0,value) end
end

local function ground(surface,center,radius,clear_enemies)
    surface.request_to_generate_chunks(center,math.ceil(radius/32)+1);surface.force_generate_chunk_requests()
    local area={{center.x-radius,center.y-radius},{center.x+radius,center.y+radius}}
    for _,entity in ipairs(surface.find_entities_filtered{area=area,type={"tree","simple-entity","resource","cliff"}}) do entity.destroy() end
    if clear_enemies then
        -- Isolate the authored load from seed-dependent spawners, worms and raids.
        -- Production collision/protection rules still decide whether release is valid.
        local margin=radius+64
        for _,entity in ipairs(surface.find_entities_filtered{force="enemy",
            area={{center.x-margin,center.y-margin},{center.x+margin,center.y+margin}}}) do entity.destroy() end
    end
    local tiles={}
    for x=center.x-radius,center.x+radius do for y=center.y-radius,center.y+radius do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
end

local function add_pairs(count,tick)
    local s=geology.state();local surface=fixture.surface;local field=fixture.field
    if not field then
        ground(surface,{x=1024,y=0},128,true)
        field=assert(geology.candidate(surface,2,0,true));field.position={x=1024,y=0};field.radius=128
        field.last_tick=tick;field.stress_tick=tick;field.stress=0;field.damage=0;field.wells={};field.layers[2].depth=2500
        field.accessible=2;field.sustainable=24e6;field.reserve_capacity=24e6*1800;field.reserve=field.reserve_capacity
        field.fluid_capacity=60000;field.fluid=60000;s.fields[field.id]=field;fixture.field=field
        geology.knowledge(game.forces.player.index).fields[field.id]={surveyed=tick,confirmed=true}
    end
    local function head(kind,position)
        local body=assert(surface.create_entity{name=prefix..kind,position=position,force="player",raise_built=true})
        local record=assert(s.installations[body.unit_number]);local bore=s.bores[record.bore_id]
        if s.fields[record.field_id] then s.fields[record.field_id].wells[record.id]=nil end
        record.field_id=field.id;bore.field_id=field.id;bore.depth=2500;bore.target=2500;bore.casing=2
        record.commissioned=config.commissioning_ticks;record.pump.energy=record.pump.electric_buffer_size
        record.last_tick=tick;field.wells[record.id]=true
        local identities={}
        for _,entity in ipairs{body,record.pump} do
            local identity={name=entity.name,position=entity.position,unit_number=entity.unit_number}
            identities[#identities+1]=identity;fixture.by_unit[entity.unit_number]=identity
        end
        fixture.identities[record.id]=identities
        return record
    end
    local index=0
    for y=-94,94,4 do for x=-94,-2,4 do
        if x*x+y*y<=128^2 and (x+96)^2+y*y<=128^2 then
            index=index+1
            if index>#fixture.pairs and index<=count then
                local producer=head("production-wellhead",{x=1024+x,y=y})
                local receiver=head("reinjection-wellhead",{x=1120+x,y=y})
                producer.route="brine";producer.pair=receiver.id;producer.spacing=96
                receiver.pair=producer.id;receiver.return_total=1;receiver.last_return_tick=tick
                scheduler.deadline_remove(s.queue,receiver.id)
                fixture.pairs[#fixture.pairs+1]={producer,receiver}
            end
        end
    end end
    check("native-pair-count-"..count,#fixture.pairs==count)
end

local function supply(tick)
    -- This external fixture loop is outside the measured production dispatcher.
    -- It represents unloaded primary output and independently supplied grid power.
    for index,pair in ipairs(fixture.pairs) do
        for side,record in ipairs(pair) do
            if not (record.entity and record.entity.valid and record.pump and record.pump.valid) then
                check("performance-supply-custody",false,{tick=tick,phase=phases[fixture.phase],pair=index,side=side,
                    seed=fixture.surface.map_gen_settings.seed,identities=fixture.identities[record.id],
                    head_valid=record.entity and record.entity.valid or false,pump_valid=record.pump and record.pump.valid or false})
                return false
            end
        end
        local hot=pair[1].entity.get_fluid(pair[1].output_index)
        if hot then
            local accepted=wells.write_fluid(pair[2].entity,1,prefix.."brine",hot.amount,25)
            wells.take_fluid(pair[1].entity,pair[1].output_index,accepted)
        end
        pair[1].pump.energy=pair[1].pump.electric_buffer_size
        pair[2].pump.energy=pair[2].pump.electric_buffer_size
    end
    if fixture.visibility_source then fixture.visibility_source.energy=fixture.visibility_source.electric_buffer_size end
    return true
end

-- Remote view does not provide continuous vision. Measure the real visibility
-- prerequisite separately from the bounded overlay dispatcher.
local function rescue_visibility()
    local player=game.players[1];local count=0
    for _,id in ipairs(fixture.rescue_targets) do
        local record=bloom.state().encasements[id]
        if record and record.entity.valid then
            local position=record.entity.position
            if player.force.is_chunk_visible(fixture.surface,{math.floor(position.x/32),math.floor(position.y/32)}) then count=count+1 end
        end
    end
    return count
end

local function critical_colonies(tick)
    fixture.colonies={}
    for i=1,4 do
        local center={x=1024+(i-1)*192,y=384};ground(fixture.surface,center,72,true)
        local candidate=fixture.surface.find_non_colliding_position("ei-mantle-bloom-root",center,16,1)
        local blockers={}
        for _,entity in ipairs(fixture.surface.find_entities_filtered{position=center,radius=16}) do
            blockers[#blockers+1]={name=entity.name,position=entity.position,force=entity.force.name}
        end
        local detail={colony=i,origin=center,tile=fixture.surface.get_tile(center).name,candidate=candidate,
            allowed=bloom.qc.ground(fixture.surface,center,tick),protected=bloom.qc.protected(fixture.surface,center),blockers=blockers}
        check("critical-placement-"..i,candidate and detail.allowed and not detail.protected,detail)
        local colony=assert(bloom.release(fixture.surface,center,game.forces.player,tick,1e12),
            "Critical colony placement: "..helpers.table_to_json(detail))
        colony.stock=colony.stock+20000;colony.seed_biomass=colony.seed_biomass+20000;colony.biomass=colony.biomass+20000;colony.stage=4
        for n=1,400 do bloom.qc.grow(colony,tick) end
        for n=1,128 do
            bloom.qc.spawn(colony,"node",{x=center.x-60+(n%16)*7,y=center.y-60+math.floor(n/16)*7},16,tick)
        end
        for n=1,160 do
            bloom.qc.spawn(colony,"scavenger",{x=center.x-60+(n%24)*5,y=center.y+40+math.floor(n/24)*4},8,tick)
        end
        fixture.colonies[#fixture.colonies+1]=colony
        check("critical-fixture-"..i,colony.biomass>=2048 and colony.occupied>0 and colony.mobile_count==96 and colony.organ_count==64,
            {biomass=colony.biomass,occupied=colony.occupied,mobiles=colony.mobile_count,organs=colony.organ_count})
    end
end

local function begin_phase(index,tick)
    current=nil;fixture.phase=index;fixture.phase_start=tick
    if index==2 then add_pairs(100,tick)
    elseif index==3 then add_pairs(1000,tick)
    elseif index==4 then gui.dashboard(assert(game.players[1]),tick)
    elseif index==5 then gui.close(game.players[1])
    elseif index==6 then
        local player=assert(game.players[1]);player.teleport(fixture.field.position,fixture.surface)
        player.force.technologies[prefix.."reservoir-tomography"].researched=true
        visual.pin(player,fixture.field.id,tick)
    elseif index==7 then
        visual.clear(game.players[1].index)
        local p=geology.state().visualization.players[game.players[1].index];p.pinned=nil;p.held=nil
    elseif index==8 then critical_colonies(tick)
    elseif index==9 then
        fixture.policy_observed={};fixture.growth_observed={}
        fixture.settings_profiler=helpers.create_profiler(true);fixture.settings_samples=0
        -- Insert during phase9 preparation, outside the measured interval. Existing
        -- pairs receive independent authored reservoir budgets to saturate coefficient
        -- adoption, instead of repeatedly visiting one shared policy. This is fixture
        -- geology, not a claimed lifecycle operation or a duplication test.
        local s=geology.state();local original=fixture.field
        for _,pair in ipairs(fixture.pairs) do wells.set_rating(pair[1],false) end
        if original.accounting_window then
            original.accounting_window.ratio=(original.window_energy or 0)/math.max(1,original.sustainable)
            original.accounting_window.closed=true
        end
        local template=table.deepcopy(original)
        template.wells={};template.accounting_window=nil;template.window_energy=0
        template.rated_sum=0;template.requested_sum=0;template.last_tick=tick;template.stress_tick=tick
        template.pending_causes={};template.pending_impulses={};template.stress=0
        original.wells={}
        fixture.fields={};fixture.authored_reserve_j=0
        for index,pair in ipairs(fixture.pairs) do
            local field=table.deepcopy(template);field.id="qc-policy-field-"..index
            field.position=table.deepcopy(pair[1].entity.position)
            s.fields[field.id]=field;fixture.fields[index]=field
            fixture.authored_reserve_j=fixture.authored_reserve_j+field.reserve
            for _,record in ipairs(pair) do
                record.field_id=field.id;s.bores[record.bore_id].field_id=field.id;field.wells[record.id]=true
            end
        end
        fixture.field=fixture.fields[1]
    elseif index==10 then
        for _,name in ipairs{"yield-multiplier","reserve-multiplier","stress-multiplier","maintenance-multiplier","bloom-growth-multiplier"} do settings.global[prefix..name]={value=1} end
        local center={x=1024,y=640};ground(fixture.surface,center,40,true)
        local colony=assert(bloom.release(fixture.surface,center,game.forces.player,tick,1e9))
        fixture.rescue_colony=colony;fixture.rescue_targets={}
        colony.stock=colony.stock+200;colony.seed_biomass=colony.seed_biomass+200;colony.biomass=colony.biomass+200
        scheduler.deadline_remove(bloom.state().queue,colony.id)
        for index=1,40 do
            local machine=assert(fixture.surface.create_entity{name="steel-chest",position={x=center.x-24+(index%8)*6,y=center.y-24+math.floor(index/8)*6},force="player"})
            bloom.contact(machine,colony,tick-1800);bloom.contact(machine,colony,tick)
            assert(bloom.state().encasements[machine.unit_number].cocoon,"Capped-view fixture requires real cocoons")
            fixture.rescue_targets[#fixture.rescue_targets+1]=machine.unit_number
        end
        -- The earlier map phase leaves a remote controller. Give its new view
        -- sustained native radar coverage, rather than a transient chart snapshot.
        fixture.visibility_radar=assert(fixture.surface.create_entity{name="radar",position={center.x+32,center.y+32},force="player"})
        fixture.visibility_source=assert(fixture.surface.create_entity{name="electric-energy-interface",position={center.x+36,center.y+32},force="player"})
        assert(fixture.surface.create_entity{name="substation",position={center.x+32,center.y+36},force="player"})
        fixture.visibility_source.power_production=1e6;fixture.visibility_source.power_usage=0
        fixture.visibility_source.energy=fixture.visibility_source.electric_buffer_size
        local player=game.players[1]
        player.set_controller{type=defines.controllers.remote,surface=fixture.surface,position=center}
        player.force.chart(fixture.surface,{{center.x-48,center.y-48},{center.x+48,center.y+48}})
        local p=geology.state().visualization.players[player.index];p.layers.hazards=true;p.pinned=nil;p.held=nil
        visual.on_context{player_index=player.index,tick=tick}
    end
end

remote.add_interface("esir-native-tests",{step=function(tick)
    if not fixture.phase then
        fixture.surface=game.planets.nauvis.surface
        settings.global["ei-geothermal-work-budget"]={value=support.config.parameters.budget or "normal"}
        geology.state().intro=nil
        begin_phase(1,tick)
    end
    local elapsed=tick-fixture.phase_start
    if elapsed%60==0 and not supply(tick) then
        return {complete=true,checks=fixture.checks,metrics=fixture.metrics}
    end
    if fixture.phase==7 and elapsed%60==0 then
        local ids={};for _,pair in ipairs(fixture.pairs) do ids[#ids+1]=pair[1].id;ids[#ids+1]=pair[2].id end
        operations.submit(game.players[1],ids,"request",0.8,tick)
    end
    if fixture.phase==9 and elapsed%60==0 then
        local value=elapsed%120==0 and 4 or 0.25
        local timer=helpers.create_profiler()
        for _,name in ipairs{"yield-multiplier","reserve-multiplier","stress-multiplier","maintenance-multiplier","bloom-growth-multiplier"} do settings.global[prefix..name]={value=value} end
        timer.stop()
        if current then fixture.settings_profiler.add(timer);fixture.settings_samples=fixture.settings_samples+1 end
    end
    if elapsed==120 then
        if fixture.phase==8 then
            for i,colony in ipairs(fixture.colonies) do
                check("critical-warmup-population-"..i,colony.biomass>=2048 and colony.occupied>=400
                    and colony.mobile_count==96 and colony.organ_count==64,
                    {biomass=colony.biomass,occupied=colony.occupied,mobiles=colony.mobile_count,organs=colony.organ_count})
            end
        elseif fixture.phase==10 then
            check("hazard-overlay-warmup-native-vision",rescue_visibility()==40,
                {visible=rescue_visibility(),position=game.players[1].position,radar_energy=fixture.visibility_radar.energy})
        end
        current=phases[fixture.phase];profiler=helpers.create_profiler(true);measured=0;maxima={}
    elseif elapsed==720 then
        local label=current;current=nil
        log({"","ESIR_GEOTHERMAL_PROFILE ",label," ticks=",measured," total=",profiler})
        profiler.divide(measured)
        log({"","ESIR_GEOTHERMAL_PROFILE ",label," mean=",profiler})
        local budget=config.work_budgets[settings.global["ei-geothermal-work-budget"].value]
        check(label.."-measured-600-ticks",measured==600)
        check(label.."-pair-admission-bound",(maxima.pairs or 0)<=budget.pairs,maxima.pairs)
        check(label.."-growth-admission-bound",(maxima.growth or 0)<=budget.growth,maxima.growth)
        check(label.."-combined-environment-bound",(maxima.combined or 0)<=budget.growth,maxima.combined)
        check(label.."-control-center-work-bound",(maxima.operations or 0)<=32,maxima.operations)
        check(label.."-personal-view-admission-bound",(maxima.views or 0)<=2,maxima.views)
        if label=="empty" then check("empty-no-simulation-records",(maxima.pairs or 0)==0 and (maxima.growth or 0)==0) end
        if label=="dashboard-closed" then
            local index=game.players[1].index;local state=operations.state()
            check("closed-dashboard-no-viewer",not geology.state().viewers[index])
            check("closed-dashboard-no-summary-interest",not state.viewer_summary[index] and not state.viewer_selection[index] and not next(state.summaries))
            check("closed-dashboard-no-summary-admissions",maxima.summary==0,maxima.summary)
        end
        if label=="dashboard-open" then
            local player=game.players[1];local state=operations.state()
            local sample=state.summaries[state.viewer_summary[player.index]]
            check("open-dashboard-retains-real-viewer",player.connected and geology.state().viewers[player.index]~=nil)
            check("open-dashboard-samples-complete-roster",sample and sample.value and sample.value.count==2000,sample and sample.value and sample.value.count)
        end
        if label=="placement-overlays" then
            local p=geology.state().visualization.players[game.players[1].index]
            check("active-overlays-have-bounded-native-objects",game.players[1].connected and #p.objects>0 and #p.objects<=512,#p.objects)
        end
        if label=="saturated-commands" then check("saturated-commands-use-full-bounded-budget",maxima.operations==32,maxima.operations) end
        if label=="saturated-settings" then
            check("saturated-settings-has-1000-independent-fields",#fixture.fields==1000)
            for _,index in ipairs{1,#fixture.fields} do
                check("saturated-settings-owner-observes-both-policies-"..index,fixture.policy_observed[index..":0.25"] and fixture.policy_observed[index..":4"])
            end
            local valid=true
            for _,field in ipairs(fixture.fields) do valid=valid and field.reserve>=0 and field.reserve<=field.reserve_capacity and tick-field.last_tick<=120 end
            check("saturated-settings-all-field-owners-progress",valid)
            check("saturated-settings-colony-observes-both-rates",fixture.growth_observed[0.25] and fixture.growth_observed[4])
            log({"","ESIR_GEOTHERMAL_SETTINGS_DISPATCH samples=",fixture.settings_samples," total=",fixture.settings_profiler})
        elseif label=="hazard-overlays" then
            local p=geology.state().visualization.players[game.players[1].index]
            fixture.live_cocoons=0
            for _,id in ipairs(fixture.rescue_targets) do
                local record=bloom.state().encasements[id]
                if record and record.entity.valid and record.cocoon.valid then fixture.live_cocoons=fixture.live_cocoons+1 end
            end
            check("hazard-overlay-all-forty-cocoons-survive",fixture.live_cocoons==40,fixture.live_cocoons)
            fixture.visible_rescues=rescue_visibility()
            check("hazard-overlay-retains-native-vision",fixture.visible_rescues==40,
                {visible=fixture.visible_rescues,position=game.players[1].position,radar_energy=fixture.visibility_radar.energy})
            check("hazard-overlay-native-capped-load",game.players[1].connected and p.threat_count==32 and p.omitted and #p.objects>0 and #p.objects<=512,
                {markers=p.threat_count,objects=#p.objects})
            check("hazard-overlay-readable-notice-load",#p.panels==1 and p.panels[1].valid
                and p.panels[1].name=="ei-geothermal-hazard-omitted")
            fixture.notice_panels=#p.panels
        end
        if fixture.field then
            check(label.."-no-implicit-overdrive",fixture.field.stress<40 and fixture.field.reserve>=0 and fixture.field.fluid>=0)
            local advanced=0
            for _,pair in ipairs(fixture.pairs) do if tick-pair[1].last_tick<=120 then advanced=advanced+1 end end
            check(label.."-all-pairs-progress",advanced==#fixture.pairs,{updated=advanced,total=#fixture.pairs})
        end
        fixture.metrics[label]={ticks=measured,pairs=#fixture.pairs,max_admissions=maxima,
            active_colonies=fixture.colonies and #fixture.colonies or 0,suspended_colonies=fixture.rescue_colony and 1 or 0,
            colonies=(fixture.colonies and #fixture.colonies or 0)+(fixture.rescue_colony and 1 or 0),live_cocoons=fixture.live_cocoons,
            visible_rescues=fixture.visible_rescues,
            notice_panels=fixture.notice_panels,
            fields=fixture.fields and #fixture.fields or fixture.field and 1 or 0,authored_reserve_j=fixture.authored_reserve_j}
        if fixture.phase==#phases then return {complete=true,checks=fixture.checks,metrics=fixture.metrics} end
        begin_phase(fixture.phase+1,tick)
    end
    return {complete=false}
end})
