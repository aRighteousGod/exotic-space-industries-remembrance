-- Private fixture: native machines with authored geology isolate exact boundaries.
-- Stress inputs are injected accounting intervals; commissioning uses elapsed game ticks.
local geothermal=require("scripts/control/geothermal")
local incidents=require("scripts/control/geothermal-incidents")
local geology=geothermal.geology
local wells=geothermal.wells
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
local prefix="ei-geothermal-"
local model={}

function model.begin(tick,check)
    local surface=game.planets.nauvis.surface or game.planets.nauvis.create_surface()
    surface.request_to_generate_chunks({400,80},3)
    surface.request_to_generate_chunks({300,250},1)
    surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{272,0},{560,160}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=272,560 do for y=0,160 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    for _,entity in ipairs(surface.find_entities_filtered{area={{296,246},{304,254}},type={"tree","simple-entity","resource","cliff"}}) do entity.destroy() end
    for x=296,304 do for y=246,254 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local state=geology.state()
    local field=assert(geology.candidate(surface,0,0,true))
    field.id="qc-hazards";field.position={x=400,y=80};field.radius=128;field.last_tick=tick
    field.layers={}
    for index,row in ipairs(config.layers) do
        field.layers[index]={id=row.id,depth=({1000,2500,6000,12000,21000})[index],power=row.power,temperature=row.temperature,service=row.service}
    end
    field.accessible=1;field.sustainable=6e6;field.reserve_capacity=6e6*1800;field.reserve=field.reserve_capacity/2
    field.fluid=30000;field.fluid_capacity=60000;field.wells={};field.stress_tick=tick
    field.geological_limit=12500;field.biological_seal=20800;field.absolute_limit=24000
    field.faults={{x=1,y=0}};state.fields[field.id]=field
    local f={start=tick,surface=surface,field=field,rigs={}}
    local function create(kind,position,depth)
        local entity=assert(surface.create_entity{name=prefix..kind,position=position,force="player",raise_built=true})
        local record=assert(state.installations[entity.unit_number]);local bore=state.bores[record.bore_id]
        local old=state.fields[record.field_id];if old then old.wells[record.id]=nil end
        record.field_id=field.id;record.last_tick=tick
        if bore then bore.field_id=field.id;bore.depth=depth or 1000;bore.target=bore.depth;bore.casing=4 end
        if record.pump then record.pump.energy=record.pump.electric_buffer_size end
        field.wells[record.id]=true;scheduler.deadline_remove(state.queue,record.id)
        return record,bore
    end
    f.create=create
    local force=game.forces.player
    geology.knowledge(force.index).fields[field.id]={surveyed=tick,confirmed=true}
    for index,kind in ipairs{"boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig"} do
        local record,bore=create(kind,{x=300+index*14,y=16},100)
        local rig=config.rigs[record.entity.name];local input=record.entity.get_inventory(defines.inventory.crafter_input)
        input.insert{name=prefix..rig.casing.."-casing",count=2};input.insert{name=prefix.."cutting-head",count=2}
        bore.depth=rig.reach;bore.target=rig.reach+100
        bore.biological_opened=true -- Isolate the mechanical limit from pending breach admission.
        wells.step(record,tick)
        check("native-mechanical-stop-"..rig.tier,record.state=="mechanical-limit" and not record.operation)
        bore.depth=100;bore.target=200;bore.biological_opened=nil
        wells.step(record,tick)
        check("native-no-fluid-stops-before-material-transfer-"..rig.tier,record.state=="missing-drill-fluid" and input.get_item_count(prefix.."cutting-head")==2)
        record.entity.set_fluid(1,{name="ei-drill-fluid",amount=1000})
        wells.step(record,tick)
        f.rigs[#f.rigs+1]={record=record,bore=bore,rig=rig}
    end
    f.commission,f.commission_bore=create("production-wellhead",{x=300,y=250},1000)
    f.commission.route="steam"
    f.innocent,f.innocent_bore=create("production-wellhead",{x=400,y=80},1000)
    f.offender,f.offender_bore=create("production-wellhead",{x=420,y=80},1000)
    f.offender.override=true
    f.receiver=create("reinjection-wellhead",{x=480,y=80},1000)
    f.receiver.entity.set_fluid(1,{name=prefix.."brine",amount=100,temperature=25})
    f.receiver.last_return_temperature=125;f.receiver.last_tick=tick-60
    wells.step(f.receiver,tick)
    check("native-cold-injection-records-one-impulse",math.abs((field.pending_impulses["cold-injection"] or 0)-7)<0.00001)
    field.stress_tick=tick-60;incidents.update(f.innocent,tick)
    check("accounting-cold-injection-seven-points",math.abs(field.stress-7)<0.00001,field.stress)
    field.stress_tick=tick-60;incidents.update(f.innocent,tick)
    check("accounting-cold-injection-not-replayed",math.abs(field.stress-6.75)<0.00001,field.stress)
    field.stress=100;field.stress_tick=tick;field.pending_causes={};field.pending_impulses={}
    -- Commissioning owns a separate reservoir outside the rupture radius.
    -- Repeated fault damage cannot interrupt its independent 120-second ramp.
    local commissioning=table.deepcopy(field);commissioning.id="qc-commissioning"
    commissioning.position={x=300,y=250};commissioning.stress=0;commissioning.wells={[f.commission.id]=true}
    commissioning.damage=0;commissioning.rated_sum=0;commissioning.requested_sum=0
    state.fields[commissioning.id]=commissioning
    field.wells[f.commission.id]=nil;f.commission.field_id=commissioning.id;f.commission_bore.field_id=commissioning.id
    f.commission_field=commissioning
    return f
end

function model.step(f,tick,check)
    local elapsed=tick-f.start
    if elapsed%60==0 and elapsed>0 then
        if elapsed<=1860 then
            incidents.extracted(f.offender,f.field,9e6,1.5,tick,1)
            incidents.update(f.innocent,tick)
            if elapsed==1800 then check("native-overpressure-rescue-window-before-30-seconds",not f.offender_bore.lost) end
            if elapsed==1860 then
                check("native-overpressure-ruptures-operator-bore",f.offender_bore.lost and not f.innocent_bore.lost)
                check("native-major-rupture-ten-percent",f.field.damage==1 and math.abs(f.field.sustainable-5.4e6)<1)
                check("native-vent-retains-field-owner",geology.state().vents[f.offender_bore.id].field_id==f.field.id)
                f.field.stress=0;f.innocent.enabled=false;f.receiver.enabled=false
            end
        end
        for _,entry in ipairs(f.rigs) do wells.step(entry.record,tick) end
        local record=f.commission
        if elapsed<=7200 then
            record.entity.clear_fluid(record.output_index);record.entity.set_fluid(1,{name="water",amount=1000,temperature=15})
            record.pump.energy=record.pump.electric_buffer_size
            wells.step(record,tick)
            if elapsed==60 then check("native-commission-first-second-ramp",math.abs(record.output-6e6/120)<1 and record.commissioned==60,record.output) end
            if elapsed==7140 then check("native-commission-not-early",record.state=="commissioning" and record.commissioned==7140,record.commissioned) end
            if elapsed==7200 then check("native-commission-120-seconds",record.state=="operating" and record.commissioned==7200 and math.abs(record.output-6e6)<1,{state=record.state,output=record.output}) end
        end
    end
    if elapsed==3900 then
        for _,entry in ipairs(f.rigs) do
            local record,bore,rig=entry.record,entry.bore,entry.rig
            assert(record.entity.valid and record.worker.valid,"Drilling custody lost before consumable measurement, tier "..rig.tier)
            local input=record.entity.get_inventory(defines.inventory.crafter_input)
            local fuel=record.entity.get_fluid(1);local worker=record.worker.get_fluid(1)
            local remaining=(fuel and fuel.amount or 0)+(worker and worker.amount or 0)
            check("native-rig-completes-one-operation-"..rig.tier,bore.depth==200 and record.state=="target-reached",{depth=bore.depth,state=record.state})
            check("native-rig-materials-exact-"..rig.tier,input.get_item_count(prefix..rig.casing.."-casing")==1 and input.get_item_count(prefix.."cutting-head")==1)
            check("native-rig-fluid-rate-"..rig.tier,math.abs(remaining-(1000-rig.seconds*rig.fluid_rate))<0.3,remaining)
        end
        local entry=f.rigs[4];local record,bore=entry.record,entry.bore
        bore.depth=5900;bore.target=6100;bore.bypass=true
        wells.step(record,tick)
        check("native-unresolved-stop-even-with-bypass",record.state=="unresolved-boundary" and not record.operation)
        game.forces.player.technologies[prefix.."abyssal-tomography"].researched=true
        -- These boundary probes seed previously completed depths. Their prior
        -- biological crossing is resolved, independently of a new penetration.
        bore.biological_opened=true
        for _,row in ipairs{{12500,"surveyed-stop"},{20800,"biological-seal"},{24000,"absolute-seal"}} do
            bore.depth=row[1];bore.target=row[1]+100;bore.bypass=false
            wells.step(record,tick)
            check("native-boundary-"..row[2],record.state==row[2] and not record.operation,record.state)
        end
        bore.target=bore.depth
        -- Mechanical access never makes the absolute seal safe.
        bore.depth=24100;bore.deep_completion=true
        incidents.penetrated(record,bore,f.field,tick)
        check("native-absolute-seal-always-ruptures",bore.lost and not bore.bypass)
        for index=1,5 do
            local victim,victim_bore=f.create("production-wellhead",{x=380+index*8,y=144},1000)
            incidents.rupture(victim,f.field,tick,"physical-seal-rupture")
        end
        check("native-permanent-yield-loss-capped-half",f.field.damage==5 and math.abs(f.field.sustainable-3e6)<1,{damage=f.field.damage,power=f.field.sustainable})
    end
    if elapsed==7260 then
        local record=f.commission;local field=f.commission_field
        incidents.update(record,tick)
        record.entity.clear_fluid(record.output_index);record.pump.energy=record.pump.electric_buffer_size
        field.stress=80;field.stress_tick=tick
        wells.step(record,tick)
        check("native-governor-trips-at-80",record.state=="governor-trip" and record.output==0)
        field.stress=0;field.stress_tick=tick;record.condition=20;record.last_tick=tick-60
        wells.step(record,tick)
        check("native-condition-trips-at-20",record.state=="service-trip" and record.output==0)
        record.condition=30;record.last_tick=tick-60;record.treatment_debt=0;record.service_debt=0;record.pending_service=nil
        wells.step(record,tick)
        check("native-condition-derates-below-40",record.output>0 and record.output<6e6,record.output)
        record.enabled=false;f.complete=true
    end
end
return model
