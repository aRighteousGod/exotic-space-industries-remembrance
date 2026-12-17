-- Native support equipment and a real abyssal craft. Authored field coordinates
-- isolate conservation and containment from deterministic geological admission.
local geothermal = require("scripts/control/geothermal")
local incidents = require("scripts/control/geothermal-incidents")
local scheduler = require("lib/runtime-scheduler")
local config = require("lib/geothermal-config")
local cultivation = require("scripts/control/qc-geothermal-cultivation")
local geology, wells, bloom = geothermal.geology, geothermal.wells, geothermal.bloom
local prefix = "ei-geothermal-"
local model = {}

local function near(first, second)
    return math.abs(first-second) < math.max(0.001, math.abs(second)*0.000001)
end

function model.begin(tick, check)
    local surface = game.planets.nauvis.surface
    local center = {x=800, y=-288}
    surface.request_to_generate_chunks(center, 3)
    surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{
        area={{736,-352},{864,-224}}, type={"tree","simple-entity","resource","cliff"},
    }) do entity.destroy() end
    local tiles = {}
    for x=736,864 do
        for y=-352,-224 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end
    end
    surface.set_tiles(tiles)
    local state = geology.state()
    local field = assert(geology.candidate(surface, 1, -1, true))
    field.position, field.radius = center, 128
    field.wells = {}
    field.faults = {} -- Fault-corridor damage has a separate fixture.
    field.last_tick, field.stress_tick = tick, tick
    field.geological_limit, field.biological_seal, field.absolute_limit = 12500, 20800, 24000
    field.accessible = 5
    field.sustainable = 720e6
    field.reserve_capacity = field.sustainable*config.reserve_seconds
    field.reserve = field.reserve_capacity/2
    field.fluid = field.fluid_capacity/2
    state.fields[field.id] = field
    state.cells[surface.index..":1:-1"] = field.id
    geology.knowledge(game.forces.player.index).fields[field.id] = {surveyed=tick,confirmed=true}
    local fixture = {start=tick, surface=surface, field=field, records={}}

    local function create(kind, position)
        local entity = assert(surface.create_entity{
            name=prefix..kind, position=position, force="player", raise_built=true,
        })
        local record = assert(state.installations[entity.unit_number])
        scheduler.deadline_remove(state.queue, record.id)
        fixture.records[#fixture.records+1] = record
        return record
    end
    fixture.rig = create("abyssal-boring-rig", center)
    fixture.bore = state.bores[fixture.rig.bore_id]
    fixture.bore.depth, fixture.bore.target = 20800, 20900
    fixture.bore.casing, fixture.bore.deep_completion = 4, true
    fixture.bore.bypass = true
    fixture.pylons = {
        create("containment-pylon", {792,-288}),
        create("containment-pylon", {808,-288}),
    }
    fixture.service = create("service-skid", {800,-296})
    fixture.quench = create("quench-assembly", {800,-280})
    fixture.relief = create("relief-stack", {828,-288})
    fixture.barrier = create("sterile-barrier", {800,-302})
    local inventory = fixture.service.entity.get_inventory(defines.inventory.crafter_input)
    inventory.insert{name=prefix.."containment-membrane",count=8}

    local function step(record)
        record.last_tick = tick-60
        field.last_tick, field.stress_tick = tick, tick
        wells.step(record, tick)
    end
    local first, second = fixture.pylons[1], fixture.pylons[2]
    first.pump.energy = first.pump.electric_buffer_size
    second.pump.energy = 0
    local initial_energy = first.pump.energy
    step(first)
    step(second)
    check("native-pylon-consumes-one-membrane", inventory.get_item_count(prefix.."containment-membrane")==7)
    check("native-pylon-consumes-real-buffer", near(initial_energy-first.pump.energy,10000))
    check("native-single-pylon-insufficient", not geothermal.contained(fixture.rig,tick))
    second.pump.energy = second.pump.electric_buffer_size
    step(second)
    check("native-two-pylons-contain", geothermal.contained(fixture.rig,tick))
    step(first)
    check("native-pylon-reuses-current-membrane", inventory.get_item_count(prefix.."containment-membrane")==6)
    check("native-membrane-expiry-boundary", not geothermal.contained(fixture.rig,first.membrane_until))
    second.enabled = false
    check("native-disabled-pylon-cannot-contain", not geothermal.contained(fixture.rig,tick))
    second.enabled = true
    first.pump.energy = 0
    check("native-blackout-rejects-stale-pylon-state", not geothermal.contained(fixture.rig,tick))
    first.pump.energy = first.pump.electric_buffer_size
    local colonies = table_size(bloom.state().colonies)
    local blocked = bloom.release(surface,fixture.barrier.entity.position,game.forces.player,tick,24e6)
    check("native-powered-barrier-blocks-breach-origin", not blocked and table_size(bloom.state().colonies)==colonies)

    local quench = fixture.quench
    quench.pump.energy = quench.pump.electric_buffer_size
    local filled = quench.entity.set_fluid(1,{name="water",amount=100,temperature=15})
    check("native-quench-input-admission",near(filled,100),
        {accepted=filled,recipe=quench.entity.get_recipe() and quench.entity.get_recipe().name,
            storages=quench.entity.fluids_count,field=geology.at(surface,quench.entity.position,tick).id})
    local reserve, power, fluid = field.reserve, quench.pump.energy, field.fluid
    step(quench)
    local steam = quench.entity.get_fluid(quench.output_index)
    local water = quench.entity.get_fluid(1)
    local per_unit = prototypes.fluid.steam.heat_capacity*(165-prototypes.fluid.steam.default_temperature)
    check("native-quench-actual-water-to-steam", steam and water and near(steam.amount,10) and near(water.amount,90),
        {input=water,output=steam,state=quench.state})
    check("native-quench-accounts-reservoir-heat", steam and near(reserve-field.reserve,steam.amount*per_unit))
    check("native-quench-keeps-reservoir-fluid", field.fluid==fluid)
    check("native-quench-accounts-pump-energy", near(power-quench.pump.energy,10000))
    check("native-quench-supported-completion", geothermal.quenched(fixture.rig,tick))
    quench.enabled = false
    check("native-disabled-quench-rejected", not geothermal.quenched(fixture.rig,tick))
    quench.enabled = true
    quench.entity.set_fluid(quench.output_index,{name="steam",amount=quench.entity.get_fluid_capacity(quench.output_index),temperature=165})
    reserve, power = field.reserve, quench.pump.energy
    step(quench)
    local blocked_input = quench.entity.get_fluid(1)
    check("native-blocked-quench-no-debit", field.reserve==reserve and quench.pump.energy==power
        and blocked_input and water and blocked_input.amount==water.amount)
    quench.entity.set_fluid(quench.output_index,{name="steam",amount=quench.entity.get_fluid_capacity(quench.output_index)-0.5,temperature=165})
    step(quench)
    check("native-partial-quench-accepted-debit", near(reserve-field.reserve,0.5*per_unit)
        and near(power-quench.pump.energy,500))
    quench.pump.energy = 0
    check("native-quench-blackout-immediately-invalid", not geothermal.quenched(fixture.rig,tick))
    quench.pump.energy = quench.pump.electric_buffer_size
    quench.entity.clear_fluid(quench.output_index)
    step(quench)

    fixture.relief.pump.energy = fixture.relief.pump.electric_buffer_size
    field.stress = 60
    reserve, fluid, power = field.reserve, field.fluid, fixture.relief.pump.energy
    step(fixture.relief)
    local brine_energy = prototypes.fluid[prefix.."hot-brine"].heat_capacity*275
    check("native-relief-debits-shared-heat", near(reserve-field.reserve,2e6))
    check("native-relief-debits-shared-fluid", near(fluid-field.fluid,2e6/brine_energy))
    check("native-relief-uses-pumping-buffer", near(power-fixture.relief.pump.energy,40000))
    check("native-relief-reduces-pressure-stress", field.stress<60)
    field.stress = 0
    fixture.relief.enabled = false

    local ruptured = create("production-wellhead", {832,-320})
    local collector = create("vent-collector", {838,-320})
    collector.pump.energy = collector.pump.electric_buffer_size
    incidents.rupture(ruptured,field,tick,"physical-seal-rupture")
    local vent = assert(state.vents[ruptured.bore_id])
    local function vent_step()
        field.last_tick = tick
        vent.last_tick = tick-60
        scheduler.deadline_put(state.vent_queue,vent.id,tick)
        incidents.tick(tick)
    end
    reserve, fluid, power = field.reserve, field.fluid, collector.pump.energy
    vent_step()
    local captured = collector.entity.get_fluid(collector.output_index)
    check("native-vent-capture-matches-reservoir-debit", captured and near(vent.captured,2e6)
        and near(vent.captured+vent.dissipated,reserve-field.reserve)
        and vent.dissipated>=0 and vent.dissipated<=config.fluid_quantum*brine_energy,
        {captured=vent.captured,debit=reserve-field.reserve,dissipated=vent.dissipated,output=captured})
    check("native-vent-capture-mass", captured and near(fluid-field.fluid,captured.amount))
    check("native-vent-capture-pumping-energy", near(power-collector.pump.energy,40000))
    collector.entity.set_fluid(collector.output_index,{name=prefix.."hot-brine",temperature=300,
        amount=collector.entity.get_fluid_capacity(collector.output_index)})
    reserve, fluid, power = field.reserve, field.fluid, collector.pump.energy
    local prior_capture = vent.captured
    vent_step()
    check("native-blocked-vent-dissipates-accounted-heat", near(reserve-field.reserve,2e6)
        and near(vent.dissipated,2e6) and vent.captured==prior_capture)
    check("native-blocked-collector-costs-no-pumping", collector.pump.energy==power)
    check("native-blocked-vent-still-loses-fluid", near(fluid-field.fluid,2e6/brine_energy))
    collector.entity.set_fluid(collector.output_index,{name=prefix.."hot-brine",temperature=300,
        amount=collector.entity.get_fluid_capacity(collector.output_index)-0.25})
    reserve = field.reserve
    local prior_dissipation = vent.dissipated
    vent_step()
    check("native-partial-vent-capture-reconciles", near(vent.captured-prior_capture,0.25*brine_energy)
        and near((vent.captured-prior_capture)+(vent.dissipated-prior_dissipation),reserve-field.reserve))
    state.bores[ruptured.bore_id].capped = true
    reserve, fluid = field.reserve, field.fluid
    vent_step()
    check("native-capping-retires-vent-without-refill", not state.vents[vent.id]
        and field.reserve==reserve and field.fluid==fluid)
    collector.enabled = false
    field.stress = 0

    local input = fixture.rig.entity.get_inventory(defines.inventory.crafter_input)
    input.insert{name=prefix.."abyssal-casing",count=2}
    input.insert{name=prefix.."cutting-head",count=2}
    fixture.rig.entity.set_fluid(1,{name="ei-drill-fluid",amount=2000})
    step(fixture.rig)
    check("native-contained-seal-operation-started", fixture.rig.operation~=nil)
    fixture.initial_colonies = colonies
    fixture.initial_reserve = field.reserve
    fixture.cultivation = cultivation.begin(surface,tick,check)
    return fixture
end

function model.step(fixture, tick, check)
    if fixture.complete or (tick-fixture.start)%60~=0 then return end
    if not fixture.cultivation.complete then cultivation.step(fixture.cultivation,tick,check) end
    for _,pylon in ipairs(fixture.pylons) do
        pylon.pump.energy = pylon.pump.electric_buffer_size
        wells.step(pylon,tick)
    end
    local quench = fixture.quench
    quench.pump.energy = quench.pump.electric_buffer_size
    quench.entity.clear_fluid(quench.output_index)
    quench.entity.set_fluid(1,{name="water",amount=100,temperature=15})
    wells.step(quench,tick)
    wells.step(fixture.rig,tick)
    if tick-fixture.start < 2880 then return end
    local bore = fixture.bore
    check("native-cultivation-control-fixture-completed",fixture.cultivation.complete)
    check("native-contained-seal-crosses-exact-100m", bore.depth==20900 and bore.biological_opened
        and not bore.damaged and not bore.lost, {depth=bore.depth,state=fixture.rig.state})
    check("native-contained-seal-does-not-release-colony", fixture.surface.count_entities_filtered{
        name="ei-mantle-bloom-root",position=fixture.rig.entity.position,radius=40}==0)
    check("native-contained-drill-resets-authorization", not bore.bypass and bore.target==bore.depth)
    local input = fixture.rig.entity.get_inventory(defines.inventory.crafter_input)
    check("native-contained-drill-exact-materials", input.get_item_count(prefix.."abyssal-casing")==1
        and input.get_item_count(prefix.."cutting-head")==1)
    for _,pylon in ipairs(fixture.pylons) do pylon.pump.energy=0 end
    fixture.rig.enabled = false
    wells.step(fixture.rig,tick)
    check("native-compliant-blackout-keeps-seal-contained", bore.biological_opened and not bore.damaged
        and fixture.surface.count_entities_filtered{
            name="ei-mantle-bloom-root",position=fixture.rig.entity.position,radius=40}==0)
    for _,record in ipairs(fixture.records) do
        record.enabled=false
        if record.worker then record.worker.disabled_by_script=true end
    end
    fixture.complete = true
end

return model
