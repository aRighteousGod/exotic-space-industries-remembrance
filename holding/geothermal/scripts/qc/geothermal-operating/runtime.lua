-- Native reference journey. Preparation grants researched unlocks, construction
-- stock and cleared terrain; it never grants bore depth, work receipts or heat.
local geothermal=require("scripts/control/geothermal")
local config=require("lib/geothermal-config")
local geology,wells=geothermal.geology,geothermal.wells
local prefix="ei-geothermal-"
local checks,f={},nil
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
local function make(name,x,y)
    assert(f.surface.can_place_entity{name=name,position={x,y},force="player"},"Reference layout collision: "..name.." at "..x..","..y)
    local entity=assert(f.surface.create_entity{name=name,position={x,y},force="player",raise_built=true})
    f.construction[name]=(f.construction[name] or 0)+1
    return entity
end
local function inlet(entity,index,near)
    local connections=entity.get_fluid_box_pipe_connections(index)
    local closest,distance
    for _,connection in ipairs(connections) do if connection.target_position then
        local p=connection.target_position
        local d=near and (p.x-near.x)^2+(p.y-near.y)^2 or 0
        if not distance or d<distance then closest,distance=p,d end
    end end
    if closest then return closest end
    error("Missing exterior connection: "..entity.name.."/"..index)
end
local function pipe(x,y)
    return f.surface.find_entity("pipe",{x,y}) or make("pipe",x,y)
end
local function connect(a,ai,b,bi,via_x)
    local p,q=inlet(a,ai,b.position),inlet(b,bi,a.position)
    local x,y=p.x,p.y;pipe(x,y)
    local function walk(tx,ty)
        while math.abs(x-tx)>0.01 do x=x+(tx>x and 1 or -1);pipe(x,y) end
        while math.abs(y-ty)>0.01 do y=y+(ty>y and 1 or -1);pipe(x,y) end
    end
    if via_x then walk(via_x,y);walk(via_x,q.y) end
    walk(q.x,q.y)
end
local function feed(entity,index,name,amount,temperature)
    local accepted=entity.add_fluid_segment_fluid(index,{name=name,amount=amount,temperature=temperature})
    f.imports[name]=(f.imports[name] or 0)+accepted
end
local function stock(entity,index)
    if not entity or not entity.valid then return 0 end
    -- Fluid energy-source storage is local and has no native fluid segment.
    local fluid
    if entity.has_fluid_segment(index) then fluid=entity.get_fluid_segment_fluid(index) else fluid=entity.get_fluid(index) end
    return fluid and fluid.amount or 0
end
local function energy_snapshot()
    local statistics=f.pole.electric_network_statistics
    local result={}
    for _,name in ipairs{prefix.."pump-buffer",prefix.."exchanger",prefix.."service-skid","steam-engine",prefix.."condensing-turbine","electric-energy-interface"} do
        -- Electrical statistics describe energy entering/leaving each entity:
        -- consumers are inputs, generators are outputs.
        result[name]={production=statistics.get_output_count(name),consumption=statistics.get_input_count(name)}
    end
    -- Preserve the report's aggregate key across old and owner-specific helpers.
    local pumping=result[config.legacy_pump_helper]
    for _,name in pairs(config.pump_helpers) do
        pumping.production=pumping.production+statistics.get_output_count(name)
        pumping.consumption=pumping.consumption+statistics.get_input_count(name)
    end
    return result
end
local function snapshot(tick)
    local record=f.head and geology.state().installations[f.head.unit_number]
    local stores={}
    if f.head then for index=1,f.head.fluids_count do
        local connections={}
        for _,connection in ipairs(f.head.get_fluid_box_pipe_connections(index) or {}) do
            local target=connection.target;local ti=connection.target_fluidbox_index
            connections[#connections+1]={position=connection.position,target_position=connection.target_position,
                target=target and target.name,target_index=ti,target_segment=target and ti and target.has_fluid_segment(ti),
                target_local=target and ti and target.get_fluid(ti),
                target_fluid=target and ti and target.has_fluid_segment(ti) and target.get_fluid_segment_fluid(ti) or nil}
        end
        stores[index]={local_fluid=f.head.get_fluid(index),segment=f.head.has_fluid_segment(index) and f.head.get_fluid_segment_fluid(index) or nil,connections=connections}
    end end
    return {tick=tick,elapsed_seconds=(tick-f.started)/60,imports=table.deepcopy(f.imports),electricity=energy_snapshot(),
        head_stores=stores,head_position=f.head and f.head.position,
        engine_status=f.generators and f.generators[1].status,
        engine_fluid=f.generators and f.generators[1].get_fluid(1),
        engine_segment=f.generators and f.generators[1].has_fluid_segment(1) and f.generators[1].get_fluid_segment_fluid(1) or nil,
        reserve_j=f.field.reserve,sustainable_w=f.field.sustainable,stress=f.field.stress,depth=f.bore and f.bore.depth,
        condition=record and record.condition,treatment_debt=record and record.treatment_debt,
        service_debt=record and record.service_debt,state=record and record.state,commissioned_ticks=record and record.commissioned,
        thermal_j=f.thermal_j,generator_j=f.generator_j,water_stock=stock(f.water_feed,1),
        steam_stock=f.steam_feed and stock(f.steam_feed,1) or 0,treatment_stock=stock(f.skid,1),
        service_stock=f.skid and f.skid.get_inventory(defines.inventory.crafter_input).get_item_count(prefix.."service-pack"),
        pending_service_j=record and record.pending_service and record.pending_service.energy or 0,
        pump_buffer_j=record and record.pump.energy,external_buffer_j=f.power.energy}
end
local function begin(tick)
    local surface=game.planets.nauvis.surface or game.planets.nauvis.create_surface()
    local map=surface.map_gen_settings;map.seed=741926;surface.map_gen_settings=map
    local field
    for x=2,8 do for y=2,8 do field=field or geology.admit(surface,x,y,tick) end end
    assert(field,"Reference seed has no Nauvis field")
    local x,y=math.floor(field.position.x)+0.5,math.floor(field.position.y)+0.5
    surface.request_to_generate_chunks({x,y},3);surface.force_generate_chunk_requests()
    local area={{x-45,y-30},{x+45,y+45}}
    for _,entity in ipairs(surface.find_entities_filtered{area=area}) do
        if entity.type~="character" then entity.destroy{raise_destroy=true} end
    end
    local tiles={};for tx=math.floor(x)-45,math.floor(x)+45 do for ty=math.floor(y)-30,math.floor(y)+45 do
        tiles[#tiles+1]={name="refined-concrete",position={tx,ty}}
    end end;surface.set_tiles(tiles)
    f={surface=surface,field=field,x=x,y=y,started=tick,phase="survey",imports={},construction={},thermal_j=0,generator_j=0,water_consumed=0,measurements={}}
    f.measurements.geology={seed=map.seed,planet=field.planet,layers=table.deepcopy(field.layers),sustainable=field.sustainable}
    -- A connected plant needs a real exterior port, not just writable local
    -- storage. Diagnose the unreciped head before the lengthy drilling journey.
    local probe=make(prefix.."production-wellhead",x+26,y-12)
    local topology={}
    for index=1,probe.fluids_count do
        local prototype=probe.get_fluid_box_prototype(index)
        topology[#topology+1]={storage=index,prototype_index=prototype and prototype.index,
            production_type=prototype and prototype.production_type,
            connections=probe.get_fluid_box_pipe_connections(index),segment=probe.has_fluid_segment(index)}
    end
    f.measurements.head_topology=topology
    local outlet=wells.output_index(probe)
    local exterior=outlet and probe.get_fluid_box_pipe_connections(outlet)
    check("reference-script-output-has-native-pipe-port",exterior and #exterior>0,topology)
    probe.destroy{raise_destroy=true};f.construction[prefix.."production-wellhead"]=nil
    if not exterior or #exterior==0 then f.complete=true;return end
    local force=game.forces.player
    -- Age checkpoints grant the relevant unlocks, not an age advancement claim.
    for _,name in ipairs{"geophysical-surveying","exploratory-boring","steam-extraction","reservoir-circulation","well-servicing"} do
        local technology=force.technologies[prefix..name];if technology then technology.researched=true end
    end
    f.survey=make(prefix.."survey-station",x-12,y)
    f.survey.set_fluid(1,{name="ei-drill-fluid",amount=240});f.imports["ei-drill-fluid"]=240
    f.survey_record=assert(wells.from_entity(f.survey));assert(wells.start_survey(f.survey_record,tick))
    f.pole=make("substation",x+4,y-7)
    f.power=make("electric-energy-interface",x+10,y-10)
    f.power.power_production=10e6;f.power.power_usage=0;f.power.electric_buffer_size=10e6
    f.load=make("electric-energy-interface",x+10,y-15)
    f.load.power_production=0;f.load.power_usage=100e6;f.load.electric_buffer_size=100e6
    check("reference-default-settings",settings.global["ei-geothermal-maintenance-multiplier"].value==1)
end
local function step(tick)
    if not f then begin(tick);return {complete=false} end
    if f.complete then return {complete=true,checks=checks,metrics={measurements=f.measurements,construction=f.construction}} end
    if f.logged_phase~=f.phase then log("GEOTHERMAL_REFERENCE "..f.phase.." at "..tick);f.logged_phase=f.phase end
    if tick-f.started>=(cycle and 199000 or 109000) then
        check("reference-completes-within-budget",false,{phase=f.phase,depth=f.bore and f.bore.depth,state=f.record and f.record.state})
        return {complete=true,checks=checks,metrics={measurements=f.measurements,construction=f.construction}}
    end
    for _,generator in ipairs(f.generators or {}) do f.generator_j=f.generator_j+generator.energy_generated_last_tick end
    if tick%60~=0 then return {complete=false} end
    if f.phase=="cycle" then return cycle.step(f,tick,check,snapshot,feed,make,pipe,inlet) end
    if f.phase=="survey" and f.survey_record.state=="survey-complete" then
        check("reference-survey-native-60s",tick-f.started>=3600)
        check("reference-field-discovered",geology.knowledge(game.forces.player.index).fields[f.field.id]~=nil)
        f.measurements.survey=snapshot(tick)
        f.rig=make(prefix.."boring-rig",f.x,f.y)
        f.record=assert(wells.from_entity(f.rig));f.bore=assert(geology.state().bores[f.record.bore_id])
        check("reference-new-bore-zero-depth",f.bore.depth==0 and f.bore.field_id==f.field.id)
        f.sections=f.field.layers[1].depth/100
        f.rig.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."basic-casing",count=f.sections}
        f.rig.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."cutting-head",count=f.sections}
        f.drill_start=tick;f.phase="test-bore"
        local target=inlet(f.rig,1);f.drill_feed=pipe(target.x,target.y)
    elseif f.phase=="test-bore" or f.phase=="drill" then
        if f.phase=="test-bore" and f.bore.depth==100 then
            check("reference-native-core-sample",f.rig.get_inventory(defines.inventory.crafter_output).get_item_count(prefix.."core-sample")==1)
            f.bore.target=f.field.layers[1].depth;f.phase="drill"
        elseif f.phase=="drill" and f.bore.depth==f.bore.target and not f.record.operation then
            check("reference-native-depth-consumables",f.rig.get_inventory(defines.inventory.crafter_input).is_empty())
            f.measurements.drilling=snapshot(tick);f.measurements.drilling.seconds=(tick-f.drill_start)/60
            f.measurements.drilling.casing=f.sections;f.measurements.drilling.cutting_heads=f.sections
            f.measurements.drilling.discarded_drill_stock=stock(f.drill_feed,1)
            f.measurements.drilling.discarded_magazine_stock=stock(f.rig,1)
            f.measurements.drilling.discarded_worker_stock=stock(f.record.worker,1)
            f.measurements.drilling.drill_fluid_consumed=(f.imports["ei-drill-fluid"]-240)
                -f.measurements.drilling.discarded_drill_stock-f.measurements.drilling.discarded_magazine_stock-f.measurements.drilling.discarded_worker_stock
            f.measurements.drilling.discarded_worker_energy_j=f.record.worker.energy
            f.measurements.drilling.survey_retained_stock=stock(f.survey,1)
            f.drill_feed.destroy();f.rig.destroy{raise_destroy=true}
            f.head=make(prefix.."production-wellhead",f.x,f.y);f.record=assert(wells.from_entity(f.head));f.record.route="steam"
            check("reference-completion-retains-bore",f.record.bore_id==f.bore.id and f.bore.depth==f.field.layers[1].depth)
            f.skid=make(prefix.."service-skid",f.x+7,f.y-4)
            f.skid.set_fluid(1,{name=prefix.."treatment-compound",amount=1000})
            f.skid.get_inventory(defines.inventory.crafter_input).insert{name=prefix.."service-pack",count=10}
            f.imports[prefix.."treatment-compound"]=1000;f.imports[prefix.."service-pack"]=10
            f.generators={}
            for index=1,12 do
                local generator=make("steam-engine",f.x-25+index*4,f.y+12)
                f.generators[#f.generators+1]=generator
                connect(f.head,wells.output_index(f.head),generator,1)
            end
            local steam_target=inlet(f.head,wells.output_index(f.head));f.steam_feed=pipe(steam_target.x,steam_target.y)
            for _,dx in ipairs{-24,-8,8,24} do make("substation",f.x+dx,f.y+19) end
            make("substation",f.x+20,f.y-7);make("substation",f.x+32,f.y+5)
            local target=inlet(f.head,1);f.water_feed=pipe(target.x,target.y)
            for dy=1,3 do pipe(target.x,target.y-dy) end
            f.commission_start=tick;f.phase="commission"
        end
        if f.phase=="test-bore" or f.phase=="drill" then feed(f.drill_feed,1,"ei-drill-fluid",1000,25) end
    elseif f.phase=="commission" or f.phase=="operate" then
        feed(f.water_feed,1,"water",1000,15)
        f.thermal_j=f.thermal_j+f.record.output
        if f.phase=="commission" and tick-f.commission_start>=18000 and f.record.commissioned<7200 then
            check("reference-commissioning-progress",false,snapshot(tick));f.complete=true
            return {complete=true,checks=checks,metrics={measurements=f.measurements,construction=f.construction}}
        end
        if f.phase=="commission" and f.record.commissioned>=7200 then
            f.measurements.commissioning=snapshot(tick);f.measurements.commissioning.seconds=(tick-f.commission_start)/60
            f.power.power_production=0;f.power.energy=0
            f.phase="operate";f.operation_start=tick
        elseif f.phase=="operate" and tick-f.operation_start>=18000 then
            f.measurements.direct_steam=snapshot(tick)
            local start,finish=f.measurements.commissioning,f.measurements.direct_steam
            local duration=(finish.tick-start.tick)/60
            finish.operating_seconds=duration
            finish.operating_thermal_w=(finish.thermal_j-start.thermal_j)/duration
            finish.operating_gross_electrical_w=(finish.generator_j-start.generator_j)/duration
            finish.operating_water_consumed=(finish.imports.water-start.imports.water)-(finish.water_stock-start.water_stock)
            finish.operating_treatment_consumed=start.treatment_stock-finish.treatment_stock
            finish.operating_service_consumed=start.service_stock-finish.service_stock
            finish.operating_pumping_j=finish.electricity[prefix.."pump-buffer"].consumption-start.electricity[prefix.."pump-buffer"].consumption
            finish.operating_processing_j=0
            for _,name in ipairs{"exchanger","service-skid"} do
                finish.operating_processing_j=finish.operating_processing_j+finish.electricity[prefix..name].consumption-start.electricity[prefix..name].consumption
            end
            finish.operating_net_electrical_w=finish.operating_gross_electrical_w-(finish.operating_pumping_j+finish.operating_processing_j)/duration
            finish.operating_reserve_change_j=finish.reserve_j-start.reserve_j
            local metered=finish.electricity["steam-engine"].production-start.electricity["steam-engine"].production
            check("reference-native-generator-meter-agrees",math.abs(metered-(finish.generator_j-start.generator_j))<math.max(1,metered*0.0001),
                {network_j=metered,generator_j=finish.generator_j-start.generator_j})
            check("reference-native-first-power",f.generator_j>0 and f.thermal_j>0,f.measurements.direct_steam)
            check("reference-native-servicing",f.skid.get_fluid(1).amount<1000 and f.record.condition==100)
            check("reference-stable-safe-operation",f.field.stress<40 and f.record.commissioned==7200)
            if cycle then
                f.native_checks=checks;cycle.begin(f,tick)
                return {complete=false}
            end
            f.complete=true
            f.measurements.construction_ingredients={}
            for name,count in pairs(f.construction) do
                local recipe=prototypes.recipe[name]
                if recipe then
                    local ingredients={}
                    for _,ingredient in pairs(recipe.ingredients) do
                        ingredients[#ingredients+1]={name=ingredient.name,type=ingredient.type,amount=ingredient.amount*count}
                    end
                    f.measurements.construction_ingredients[name]=ingredients
                end
            end
            helpers.write_file("geothermal-operating.json",helpers.table_to_json{preparation="Researched early unlocks, construction stock, imported drill fluid/water and electricity until commissioning completes; terrain cleared. Native survey and every bore section; no seeded depth/commissioning. Operation period begins at commissioning snapshot with external source stopped and its residual buffer discarded. Imports, retained/discarded fluid, native electrical counters and pending service are separate.",
                construction=f.construction,measurements=f.measurements,checks=checks},false)
            return {complete=true,checks=checks,metrics={measurements=f.measurements,construction=f.construction}}
        end
    end
    return {complete=false}
end
remote.add_interface("esir-native-tests",{step=step})
