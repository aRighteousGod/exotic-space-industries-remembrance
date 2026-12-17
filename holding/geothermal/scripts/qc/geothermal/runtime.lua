-- Private native fixture: this bridge exists only in managed QC copies.
local geothermal=require("scripts/control/geothermal")
local config=require("lib/geothermal-config")
local geology=geothermal.geology
local wells=geothermal.wells
local circulation_fixture=require("scripts/control/qc-geothermal-circulation")
local conversion_fixture=require("scripts/control/qc-geothermal-conversions")
local hazard_fixture=require("scripts/control/qc-geothermal-hazards")
local containment_fixture=require("scripts/control/qc-geothermal-containment")
local interface_fixture=require("scripts/control/qc-geothermal-interface")
local lifecycle_fixture=require("scripts/control/qc-geothermal-lifecycle")
local persistence_fixture=require("scripts/control/qc-geothermal-persistence")
local balance_fixture=require("scripts/control/qc-geothermal-balance")
local ports_fixture=require("scripts/control/qc-geothermal-ports")
local power_helpers_fixture=require("scripts/control/qc-geothermal-power-helpers")
local native_support=require("__esir-qc-native-tests__.support")
local checks={}
local fixture={}
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
remote.add_interface("esir-geothermal-native",{step=function(tick)
    if native_support.phase()~="candidate" then return {complete=persistence_fixture.restore(tick,check),checks=checks} end
    if native_support.config.checkpoint then return {complete=persistence_fixture.checkpoint(tick,check),checks=checks} end
    if not fixture.start then
        fixture.start=tick
        power_helpers_fixture(tick,check)
        balance_fixture(tick,check)
        fixture.conversions=conversion_fixture.begin(tick,check)
        fixture.hazards=hazard_fixture.begin(tick,check)
        check("upkeep-normal",config.upkeep(1)==1)
        check("upkeep-half-overdrive",config.upkeep(1.5)==11)
        check("spacing-below-24",config.spacing(23.999)==0.5)
        check("spacing-24",config.spacing(24)==0.5)
        check("spacing-36",config.spacing(36)==0.75)
        check("spacing-48",config.spacing(48)==1)
        for _,row in ipairs{{127,1},{128,2},{511,2},{512,3},{2047,3},{2048,4}} do check("biomass-boundary-"..row[1],config.bloom_stage(row[1])==row[2]) end
        for _,planet in ipairs{"nauvis","vulcanus","fulgora","gleba","aquilo","gaia"} do
            local surface=game.planets[planet].surface or game.planets[planet].create_surface()
            check("planet-identity-"..planet,geology.planet(surface)==planet)
            local first={}
            for x=-2,2 do
                local field=geology.candidate(surface,x,0)
                first[x]=field and helpers.table_to_json(field) or "absent"
            end
            for x=2,-2,-1 do
                local field=geology.candidate(surface,x,0)
                check("geology-order-"..planet.."-"..x,(field and helpers.table_to_json(field) or "absent")==first[x])
                if field then check("field-radius-"..planet.."-"..x,field.radius<=128 and field.reserve==field.sustainable*1800) end
            end
        end
        local surface=game.planets.nauvis.surface;fixture.surface=surface
        fixture.ports=ports_fixture.begin(surface,tick,check)
        surface.request_to_generate_chunks({24,24},1);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{9,19},{30,30}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
        local tiles={};for x=9,30 do for y=19,30 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        fixture.rig=assert(surface.create_entity{name="ei-geothermal-boring-rig",position={24,24},force="player",raise_built=true})
        fixture.installation=assert(geology.state().installations[fixture.rig.unit_number])
        fixture.bore=assert(geology.state().bores[fixture.installation.bore_id])
        fixture.rig.get_inventory(defines.inventory.crafter_input).insert{name="ei-geothermal-basic-casing",count=2}
        fixture.rig.get_inventory(defines.inventory.crafter_input).insert{name="ei-geothermal-cutting-head",count=2}
        fixture.rig.set_fluid(1,{name="ei-drill-fluid",amount=1000})
        fixture.survey=assert(surface.create_entity{name="ei-geothermal-survey-station",position={13,24},force="player",raise_built=true})
        fixture.survey.set_fluid(1,{name="ei-drill-fluid",amount=240})
        fixture.survey_record=assert(geology.state().installations[fixture.survey.unit_number])
        check("native-survey-start",wells.start_survey(fixture.survey_record,tick))
        check("native-rig-magazine-disabled",fixture.rig.disabled_by_script)
    elseif tick-fixture.start>=3780 and not fixture.operations_checked then
        fixture.operations_checked=true
        check("native-one-operation-depth",fixture.bore.depth==100,fixture.bore.depth)
        check("native-drill-stopped",fixture.installation.state=="target-reached",fixture.installation.state)
        local inventory=fixture.rig.get_inventory(defines.inventory.crafter_input)
        check("native-one-casing-consumed",inventory.get_item_count("ei-geothermal-basic-casing")==1)
        check("native-one-head-consumed",inventory.get_item_count("ei-geothermal-cutting-head")==1)
        local fluid=fixture.rig.get_fluid(1);local worker=fixture.installation.worker.get_fluid(1)
        local remaining=(fluid and fluid.amount or 0)+(worker and worker.amount or 0)
        check("native-drill-fluid-252",math.abs(remaining-748)<0.2,remaining)
        local survey_fluid=fixture.survey.get_fluid(1)
        check("native-survey-complete",fixture.survey_record.state=="survey-complete",fixture.survey_record.state)
        check("native-survey-fluid-120",survey_fluid and math.abs(survey_fluid.amount-120)<0.1,survey_fluid and survey_fluid.amount)
        check("native-survey-repeat-cached",wells.start_survey(fixture.survey_record,tick) and not fixture.survey_record.operation)
        check("native-casing-ledger",fixture.bore.casing_sections[1]==1)
        local bore_id=fixture.bore.id
        fixture.rig.destroy{raise_destroy=true}
        check("native-rig-removal-preserves-bore",geology.state().bores[bore_id].depth==100 and not geology.state().bores[bore_id].installation)
        local replacement=assert(fixture.surface.create_entity{name="ei-geothermal-boring-rig",position={24,24},force="player",raise_built=true})
        local record=geology.state().installations[replacement.unit_number]
        check("native-replacement-reuses-bore",record and record.bore_id==bore_id and not fixture.bore.bypass)
        fixture.circulation=circulation_fixture(fixture.surface,tick,check)
        interface_fixture(fixture.hazards,tick,check)
    elseif tick-fixture.start==3900 then
        local record=fixture.circulation.exporter
        wells.step(record,tick)
        check("native-circuit-request-capped-by-operator",record.request==1 and record.permitted==1 and record.enabled)
        check("native-circuit-cannot-arm-depth",not geology.state().bores[record.bore_id].bypass)
        fixture.circulation.signals.set_slot(3,{value={type="virtual",name="signal-Z",quality="normal",comparator="="},min=1})
    elseif tick-fixture.start==3960 then
        local record=fixture.circulation.exporter
        wells.step(record,tick)
        check("native-circuit-controlled-shutdown",not record.enabled and record.output==0)
        wells.set_rating(record,false)
        local cost=fixture.circulation;local field=cost.field;local producer=cost.producer;local receiver=cost.receiver
        field.accessible=2;field.sustainable=24e6;field.reserve_capacity=24e6*1800;field.reserve=field.reserve_capacity/2
        field.last_tick=tick;field.stress_tick=tick;field.stress=0;field.window_energy=0;field.accounting_window={closed=false,ratio=1}
        field.fluid=30000
        producer.pending_service=nil;producer.treatment_debt=0;producer.service_debt=0;producer.condition=100
        producer.request=1.5;producer.permitted=1.5;producer.enabled=true;producer.commissioned=config.commissioning_ticks
        producer.entity.clear_fluids();producer.pump.energy=producer.pump.electric_buffer_size;producer.last_tick=tick-60
        receiver.state="reinjection";receiver.last_tick=tick;receiver.last_return_tick=tick;receiver.pump.energy=receiver.pump.electric_buffer_size
        wells.step(producer,tick)
        check("native-overdrive-actual-150-percent",math.abs(producer.output-36e6)<1,producer.output)
        check("native-service-waits-for-field-settlement",producer.treatment_debt==0 and producer.pending_service~=nil)
    elseif tick-fixture.start==4020 then
        local cost=fixture.circulation;local producer=cost.producer
        settings.global["ei-geothermal-maintenance-multiplier"]={value=10}
        producer.enabled=false;wells.step(producer,tick)
        check("native-overdrive-treatment-eleven-times",math.abs(producer.treatment_debt-6.6)<0.0001,producer.treatment_debt)
        check("native-overdrive-service-eleven-times",math.abs(producer.service_debt-0.0011)<0.000001,producer.service_debt)
        settings.global["ei-geothermal-maintenance-multiplier"]={value=1}
        producer.enabled=true;producer.request=1;producer.last_tick=tick-60;producer.entity.clear_fluids()
        producer.pump.energy=producer.pump.electric_buffer_size;cost.receiver.last_tick=tick;cost.receiver.last_return_tick=tick
        wells.step(producer,tick)
    elseif tick-fixture.start==4080 then
        local producer=fixture.circulation.producer;producer.enabled=false;wells.step(producer,tick)
        check("native-earned-service-price-survives-setting-restore",math.abs(producer.treatment_debt-10.6)<0.0001,producer.treatment_debt)
        local bore_id=producer.bore_id;local position=producer.entity.position;local debt=producer.treatment_debt
        producer.entity.destroy{raise_destroy=true}
        local replacement=assert(fixture.surface.create_entity{name="ei-geothermal-production-wellhead",position=position,force="player",raise_built=true})
        local restored=geology.state().installations[replacement.unit_number]
        check("native-head-replacement-preserves-service-debt",restored.bore_id==bore_id and restored.treatment_debt==debt and debt>0)
        check("native-conversion-fixture-completed",fixture.conversions.complete)
    elseif tick-fixture.start==4140 then
        fixture.containment=containment_fixture.begin(tick,check)
    end
    if fixture.ports then ports_fixture.step(fixture.ports,tick,check) end
    if fixture.containment then containment_fixture.step(fixture.containment,tick,check) end
    conversion_fixture.step(fixture.conversions,tick,check)
    hazard_fixture.step(fixture.hazards,tick,check)
    if fixture.hazards.complete then
        if not fixture.lifecycle then fixture.lifecycle=lifecycle_fixture.begin(tick,check) end
        lifecycle_fixture.step(fixture.lifecycle,tick,check)
        if fixture.lifecycle.complete then
            check("native-containment-fixture-completed",fixture.containment and fixture.containment.complete)
            return {complete=true,checks=checks}
        end
    end
    return {complete=false}
end})
