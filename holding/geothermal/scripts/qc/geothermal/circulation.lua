-- Private native fixture. Authored reservoir geometry isolates custody tests from
-- the separately tested natural admission process. Every transfer uses real entities.
local geothermal=require("scripts/control/geothermal")
local geology=geothermal.geology
local wells=geothermal.wells
local config=require("lib/geothermal-config")
local scheduler=require("lib/runtime-scheduler")
local prefix="ei-geothermal-"

return function(surface,tick,check)
    local function near(actual,expected) return math.abs(actual-expected)<=math.max(0.001,math.abs(expected)*1e-6) end
    surface.request_to_generate_chunks({0,80},3);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{-88,64},{88,120}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=-88,88 do for y=64,120 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local state=geology.state()
    local field=assert(geology.candidate(surface,0,0,true))
    field.id="qc-circulation";field.position={x=0,y=80};field.radius=128;field.last_tick=tick
    field.layers={}
    for index,row in ipairs(config.layers) do
        field.layers[index]={depth=({1000,2500,6000,12000,21000})[index],power=row.power,temperature=row.temperature,service=row.service}
    end
    field.accessible=2;field.sustainable=24e6;field.reserve_capacity=24e6*1800;field.reserve=field.reserve_capacity/2
    field.fluid=30000;field.fluid_capacity=60000;field.wells={};field.stress_tick=tick
    state.fields[field.id]=field
    local function head(kind,position,depth,force)
        local entity=assert(surface.create_entity{name=prefix..kind,position=position,force=force or "player",raise_built=true})
        local installation=assert(state.installations[entity.unit_number])
        local bore=assert(state.bores[installation.bore_id])
        local old=state.fields[installation.field_id];if old then old.wells[installation.id]=nil end
        installation.field_id=field.id;bore.field_id=field.id;bore.depth=depth;bore.target=depth;bore.casing=4
        bore.biological_opened=true -- Authored completed-well fixture; breach admission has its own suite.
        installation.commissioned=config.commissioning_ticks;installation.last_tick=tick
        installation.pump.energy=installation.pump.electric_buffer_size
        field.wells[installation.id]=true;scheduler.deadline_remove(state.queue,installation.id)
        return installation,bore
    end
    local producer=head("production-wellhead",{-24,80},2500)
    local receiver=head("reinjection-wellhead",{24,80},2500)
    producer.route="brine";receiver.return_total=1;receiver.last_return_tick=tick
    check("native-pair-same-force",wells.find_pair(producer)==receiver and producer.spacing==48)
    check("native-head-active-fluid-storage",producer.entity.fluids_count==4,producer.entity.fluids_count)
    local function step(record,shared_window)
        record.last_tick=tick-60;field.last_tick=tick
        -- Independent controlled transfer intervals share native entities but
        -- do not borrow a prior assertion's consumed production allowance.
        if not shared_window then field.window_energy=0 end
        wells.step(record,tick)
    end
    local heat,fluid,power=field.reserve,field.fluid,producer.pump.energy
    step(producer)
    local hot=producer.entity.get_fluid(producer.output_index)
    local energy=hot and hot.amount*prototypes.fluid[hot.name].heat_capacity*(hot.temperature-25) or 0
    check("native-reservoir-produces-hot-brine",hot and hot.name==prefix.."hot-brine" and hot.temperature==300)
    check("native-reservoir-heat-debit",near(heat-field.reserve,energy),{debit=heat-field.reserve,output=energy})
    check("native-reservoir-fluid-debit",hot and near(fluid-field.fluid,hot.amount))
    check("native-real-pumping-energy",near(power-producer.pump.energy,energy*0.02))
    check("native-field-rated-output",near(producer.output,24e6),producer.output)

    producer.entity.set_fluid(producer.output_index,{name=prefix.."hot-brine",temperature=300,amount=producer.entity.get_fluid_capacity(producer.output_index)})
    heat=field.reserve;fluid=field.fluid;power=producer.pump.energy
    step(producer)
    check("native-blocked-output-no-debit",field.reserve==heat and field.fluid==fluid and producer.pump.energy==power and producer.output==0)
    producer.entity.set_fluid(producer.output_index,{name=prefix.."hot-brine",temperature=300,amount=producer.entity.get_fluid_capacity(producer.output_index)-1})
    step(producer)
    check("native-partial-output-only-accepted",near(heat-field.reserve,1.1e6) and near(fluid-field.fluid,1))
    producer.entity.clear_fluid(producer.output_index);producer.pump.energy=0;heat=field.reserve;fluid=field.fluid
    step(producer)
    check("native-blackout-safe-stop",producer.state=="no-pumping-power" and producer.output==0 and field.reserve==heat and field.fluid==fluid)
    producer.pump.energy=producer.pump.electric_buffer_size
    step(producer)
    check("native-blackout-restart",producer.state=="operating" and producer.output>0)

    field.fluid=field.fluid_capacity-10
    receiver.entity.set_fluid(1,{name=prefix.."brine",amount=50,temperature=25})
    power=receiver.pump.energy;heat=field.reserve
    step(receiver)
    local remaining=receiver.entity.get_fluid(1)
    check("native-reinjection-capacity",field.fluid==field.fluid_capacity and remaining and near(remaining.amount,40))
    check("native-reinjection-power",near(power-receiver.pump.energy,20000))
    check("native-cold-return-no-free-heat",field.reserve==heat)
    power=receiver.pump.energy;step(receiver)
    check("native-full-reservoir-return-blocks",near(receiver.entity.get_fluid(1).amount,40) and receiver.pump.energy==power)

    local second=head("production-wellhead",{-24,104},2500)
    local second_return=head("reinjection-wellhead",{24,104},2500)
    second.route="brine";second_return.return_total=1;second_return.last_return_tick=tick
    check("native-distinct-pair",wells.find_pair(second)==second_return)
    producer.entity.clear_fluid(producer.output_index);second.entity.clear_fluid(second.output_index)
    producer.pump.energy=producer.pump.electric_buffer_size
    wells.set_rating(producer,false);wells.set_rating(second,false)
    heat=field.reserve;step(producer);step(second,true)
    check("native-new-wells-cannot-create-implicit-overdrive",near(producer.output+second.output,24e6) and near(heat-field.reserve,24e6))
    producer.entity.clear_fluid(producer.output_index);second.entity.clear_fluid(second.output_index)
    wells.set_rating(producer,true);wells.set_rating(second,true)
    heat=field.reserve;step(producer);step(second,true)
    check("native-shared-field-not-two-reservoirs",near(producer.output+second.output,24e6) and near(heat-field.reserve,24e6),{first=producer.output,second=second.output})
    producer.entity.clear_fluid(producer.output_index);second.entity.clear_fluid(second.output_index);field.window_energy=0
    heat=field.reserve;producer.last_tick=tick-120;wells.step(producer,tick);step(second,true)
    check("native-late-record-no-catchup-overdrive",near(heat-field.reserve,24e6))
    local other_force=game.forces["geothermal-qc-other"] or game.create_force("geothermal-qc-other")
    local foreign=head("production-wellhead",{0,112},2500,other_force)
    foreign.route="brine"
    check("native-no-cross-force-pair",wells.find_pair(foreign)==nil)
    local before=field.fluid;step(foreign)
    check("native-foreign-bore-no-inventory-refill",field.fluid==before and foreign.state=="missing-return-capacity")
    receiver.state="encased";receiver.last_tick=tick;heat=field.reserve
    step(producer)
    check("native-encased-return-closes-producer",producer.state=="missing-return-capacity" and field.reserve==heat)
    receiver.state="reinjection"
    for _,record in ipairs{producer,second,foreign} do record.enabled=false;wells.set_rating(record,false) end

    local sealed=head("sealed-loop-head",{-64,80},6000)
    field.accessible=3;field.sustainable=72e6;field.reserve_capacity=72e6*1800;field.reserve=field.reserve_capacity/2
    sealed.entity.set_fluid(1,{name=prefix.."sealed-working-fluid",amount=1000,temperature=25})
    heat=field.reserve;fluid=field.fluid;step(sealed)
    local sealed_output=sealed.entity.get_fluid(sealed.output_index);local sealed_input=sealed.entity.get_fluid(1)
    check("native-sealed-single-bore-rating",near(sealed.output,72e6*0.65),sealed.output)
    check("native-sealed-fluid-conservation",sealed_output and sealed_input and near(sealed_output.amount+sealed_input.amount,1000))
    check("native-sealed-reservoir-fluid-unchanged",field.fluid==fluid)
    check("native-sealed-heat-custody",sealed_output and near(heat-field.reserve,sealed_output.amount*4000*375))
    sealed.entity.clear_fluids();sealed.entity.set_fluid(1,{name=prefix.."sealed-working-fluid",amount=1000,temperature=200})
    heat=field.reserve;step(sealed)
    sealed_output=sealed.entity.get_fluid(sealed.output_index);sealed_input=sealed.entity.get_fluid(1)
    check("native-warm-sealed-input-net-heat",sealed_output and sealed_input and near(heat-field.reserve+(1000-sealed_input.amount)*4000*175,sealed_output.amount*4000*375))
    sealed.entity.clear_fluids();sealed.entity.set_fluid(1,{name=prefix.."sealed-working-fluid",amount=1000,temperature=410})
    heat=field.reserve;power=sealed.pump.energy;step(sealed)
    check("native-too-hot-input-safe-stop",sealed.state=="input-too-hot" and field.reserve==heat and sealed.pump.energy==power and not sealed.entity.get_fluid(sealed.output_index) and sealed.entity.get_fluid(1).amount==1000)
    sealed.enabled=false;wells.set_rating(sealed,false)

    local direct=head("production-wellhead",{-80,104},1000);direct.route="steam"
    direct.entity.set_fluid(1,{name="water",amount=1000,temperature=25})
    heat=field.reserve;step(direct)
    local steam=direct.entity.get_fluid(direct.output_index);local water=direct.entity.get_fluid(1)
    local water_heat=(1000-water.amount)*prototypes.fluid.water.heat_capacity*(25-prototypes.fluid.water.default_temperature)
    local steam_heat=steam and steam.amount*prototypes.fluid.steam.heat_capacity*(steam.temperature-prototypes.fluid.steam.default_temperature) or 0
    check("native-warm-water-net-heat",steam_heat>0 and near(heat-field.reserve+water_heat,steam_heat),
        {state=direct.state,debit=heat-field.reserve,input_heat=water_heat,output_heat=steam_heat,steam=steam,water=water})
    direct.entity.clear_fluids();direct.entity.set_fluid(1,{name="water",amount=1000,temperature=75})
    heat=field.reserve;power=direct.pump.energy;step(direct)
    check("native-water-enthalpy-exceeds-steam-safe-stop",direct.state=="input-too-hot" and field.reserve==heat and direct.pump.energy==power and direct.entity.get_fluid(1).amount==1000 and not direct.entity.get_fluid(direct.output_index))
    direct.enabled=false;wells.set_rating(direct,false)

    producer.enabled=true;producer.route="intrusion";producer.commissioned=0
    state.bores[producer.bore_id].depth=12000;state.bores[producer.bore_id].target=12000
    producer.entity.clear_fluid(producer.output_index)
    producer.pump.energy=producer.pump.electric_buffer_size
    field.carriers=nil;geology.unlock_layer(field,12000,tick)
    heat=field.reserve;fluid=field.fluid;power=producer.pump.energy
    step(producer)
    check("native-first-carrier-admission-no-free-stock",field.carriers[prefix.."thermal-carrier"]==0
        and field.reserve==heat and field.fluid==fluid and producer.pump.energy==power
        and producer.output==0 and producer.commissioned==0 and producer.state=="output-blocked" and not producer.entity.get_fluid(producer.output_index))
    field.carriers={[prefix.."anomalous-carrier"]=23}
    step(producer)
    check("native-missing-carrier-key-preserves-other-stock",field.carriers[prefix.."thermal-carrier"]==0
        and field.carriers[prefix.."anomalous-carrier"]==23 and field.reserve==heat and producer.pump.energy==power)
    receiver.entity.set_fluid(1,{name=prefix.."thermal-carrier",amount=100,temperature=25})
    step(receiver)
    check("native-first-carrier-requires-actual-reinjection",near(field.carriers[prefix.."thermal-carrier"],100))
    heat=field.reserve;power=producer.pump.energy;step(producer)
    local carrier=producer.entity.get_fluid(producer.output_index)
    local carrier_energy=carrier and carrier.amount*prototypes.fluid[carrier.name].heat_capacity*(carrier.temperature-prototypes.fluid[carrier.name].default_temperature) or 0
    check("native-first-carrier-restarts-with-paid-custody",carrier and carrier.name==prefix.."hot-thermal-carrier"
        and near(field.carriers[prefix.."thermal-carrier"],100-carrier.amount)
        and near(heat-field.reserve,carrier_energy) and near(power-producer.pump.energy,carrier_energy*0.02)
        and producer.commissioned==60 and producer.state=="commissioning")
    producer.enabled=false;wells.set_rating(producer,false)
    -- Later overdrive/debt assertions reuse this authored hydrothermal pair.
    producer.route="brine";producer.commissioned=config.commissioning_ticks;producer.layer=2;producer.state="closed"
    state.bores[producer.bore_id].depth=2500;state.bores[producer.bore_id].target=2500

    local exporter=head("heat-export-head",{-64,104},12000)
    field.accessible=4;field.sustainable=240e6;field.reserve_capacity=240e6*1800;field.reserve=field.reserve_capacity/2
    exporter.entity.temperature=25;heat=field.reserve;power=exporter.pump.energy;step(exporter)
    local native_heat=(exporter.entity.temperature-25)*exporter.entity.prototype.heat_buffer_prototype.specific_heat
    check("native-heat-export-90-percent",near(native_heat,(heat-field.reserve)*0.9),{native_heat=native_heat,debit=heat-field.reserve})
    check("native-heat-export-real-pump",near(power-exporter.pump.energy,(heat-field.reserve)*0.02))
    exporter.entity.temperature=exporter.entity.prototype.heat_buffer_prototype.max_temperature
    exporter.pump.energy=exporter.pump.electric_buffer_size;heat=field.reserve;power=exporter.pump.energy;step(exporter)
    check("native-full-heat-buffer-no-debit",field.reserve==heat and exporter.pump.energy==power and exporter.output==0)
    -- A copied heat buffer is a separate native store from LuaEntity.energy.
    -- Observe cloning synchronously, before either fresh installation can run.
    exporter.entity.temperature=500
    local ledger_heat,ledger_fluid=field.reserve,field.fluid
    local cloned=assert(exporter.entity.clone{position={-76,104}})
    local cloned_record=assert(state.installations[cloned.unit_number])
    local cloned_bore=assert(state.bores[cloned_record.bore_id])
    local fresh=assert(surface.create_entity{name=prefix.."heat-export-head",position={-84,104},force="player",raise_built=true})
    local baseline=cloned.prototype.heat_buffer_prototype.default_temperature
    check("native-heat-clone-no-copied-reserve",near(cloned.temperature,baseline),{temperature=cloned.temperature,baseline=baseline})
    check("native-heat-clone-matches-fresh",near(cloned.temperature,fresh.temperature))
    check("native-heat-clone-preserves-source",near(exporter.entity.temperature,500))
    check("native-heat-clone-no-ledger-debit",field.reserve==ledger_heat and field.fluid==ledger_fluid)
    check("native-heat-clone-fresh-bore",cloned_record.bore_id~=exporter.bore_id and cloned_bore.depth==0
        and not cloned_bore.bypass and not cloned_record.override and cloned_record.commissioned==0)
    cloned.destroy{raise_destroy=true};fresh.destroy{raise_destroy=true}
    local terminal=wells.circuit_endpoint(exporter)
    check("native-heat-terminal-connectable",terminal~=exporter.entity and terminal.get_wire_connector(defines.wire_connector_id.circuit_red,true)~=nil)
    check("native-terminal-owned-by-heat-head",wells.from_entity(terminal)==exporter)
    check("native-circuit-output-default-off",not terminal.get_or_create_control_behavior().enabled and not exporter.circuit.enabled)
    game.forces.player.technologies[prefix.."well-servicing"].researched=true
    exporter.circuit.enabled=true;step(exporter)
    local control=terminal.get_or_create_control_behavior();local section=control.get_section(1)
    check("native-ten-diagnostic-signals",control.enabled and section and section.filters_count==10,section and section.filters_count)
    exporter.circuit.enabled=false;step(exporter)
    check("native-disabled-diagnostics-cleared",not control.enabled and section.filters_count==0,section.filters_count)
    local driver=assert(surface.create_entity{name="constant-combinator",position={-70,108},force="player"})
    local behavior=driver.get_or_create_control_behavior();local signals=behavior.get_section(1) or behavior.add_section()
    signals.set_slot(1,{value={type="virtual",name="signal-E",quality="normal",comparator="="},min=1})
    signals.set_slot(2,{value={type="virtual",name="signal-Q",quality="normal",comparator="="},min=150})
    driver.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(terminal.get_wire_connector(defines.wire_connector_id.circuit_red,true))
    exporter.circuit.input_enabled=true
    return {exporter=exporter,driver=driver,signals=signals,producer=producer,receiver=receiver,field=field}
end
