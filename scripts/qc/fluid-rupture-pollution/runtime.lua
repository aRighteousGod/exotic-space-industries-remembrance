local support = require("__esir-qc-native-tests__.support")
local options = require("__exotic-space-industries-remembrance__/lib/runtime-options-config")
local model = {}
local SOURCE = "ei-fluid-rupture-pollution"
local checks = {}
local reload_start

local function check(name, passed, detail)
    checks[#checks + 1] = {name=name, passed=not not passed, detail=detail and tostring(detail)}
    assert(passed, name..": "..tostring(detail or ""))
end

local function near(name, actual, expected)
    check(name, math.abs(actual - expected) < 0.0001, actual.." expected "..expected)
end

local function graph(surface)
    return surface.pollution_statistics.get_input_count(SOURCE)
end

local function mode(value)
    settings.global[options.runtime_name("ei-flammable-rupture-fidelity")] = {value=value}
end

local function place(state, surface, name, position, direction)
    local entity = assert(surface.create_entity{name=name, position=position or {state.x, 0}, direction=direction, force="player"})
    return entity
end

local function fuel_budget(entity)
    local fluid = entity.get_fluid(1)
    local prototype = prototypes.fluid[fluid.name]
    return fluid.amount * prototype.fuel_value / 1000000 * prototype.emissions_multiplier / 54
end

local function death(state, surface, tick, name)
    local entity = place(state, surface, "storage-tank")
    check(name.."-fuel-inserted", entity.insert_fluid{name="crude-oil", amount=1000} == 1000)
    local expected = surface.pollutant_type and fuel_budget(entity) or 0
    local before = surface.get_pollution(entity.position)
    local position = entity.position
    check(name.."-native-death", entity.die("player"))
    near(name.."-immediate-physical", surface.get_pollution(position) - before, expected)
    state.expected[surface.name] = state.expected[surface.name] + expected
    state.last = {surface=surface, due=tick+20, name=name}
end

local function totals(state, suffix)
    for _, surface in pairs(state.surfaces) do
        near(surface.name..suffix, graph(surface), state.expected[surface.name])
    end
end

---@param tick MapTick
---@return EsirNativeResult
function model.step(tick, effects, safety, scheduler)
    local state = storage.rupture_pollution_qc
    if support.phase() == "reload" then
        check("saved-fixture", state and state.complete)
        reload_start = reload_start or tick
        if tick - reload_start < 30 then return {complete=false} end
        totals(state, "-reload-no-replay")
        check("reload-rings-drained", scheduler.get_runtime_status().pending_rings == 0)
        return {complete=true, checks=checks}
    end
    if not state then
        for _, row in ipairs(prototypes.mod_data["esir-qc-fluid-rupture-pollution"].data.checks) do checks[#checks+1] = row end
        state = {surfaces={}, expected={}, x=-200, index=0, original_mode=options.get("ei-flammable-rupture-fidelity")}
        storage.rupture_pollution_qc = state
        for _, pollutant in ipairs{"pollution", "spores", "none"} do
            local surface = game.planets["ei-rupture-qc-"..pollutant].create_surface()
            surface.request_to_generate_chunks({0,0}, 8)
            surface.force_generate_chunk_requests()
            for _, entity in ipairs(surface.find_entities()) do entity.destroy() end
            local tiles = {}
            for x=-240,240 do for y=-16,16 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
            surface.set_tiles(tiles)
            check(pollutant.."-surface-policy", (surface.pollutant_type and surface.pollutant_type.name or "none") == pollutant)
            state.surfaces[pollutant] = surface
            state.expected[surface.name] = 0
        end
    end
    if state.last then
        if tick < state.last.due then return {complete=false} end
        totals(state, "-"..state.last.name.."-settled")
        state.last = nil
        state.x = state.x + 32
    end
    state.index = state.index + 1
    local index = state.index
    local surface = state.surfaces.pollution
    if index <= 4 then
        local fidelity = ({"lean","standard","cinematic","unbounded"})[index]
        mode(fidelity)
        death(state, surface, tick, fidelity)
        death(state, state.surfaces.spores, tick, fidelity.."-spores")
    elseif index == 5 then
        mode("standard")
        death(state, state.surfaces.none, tick, "no-pollutant")
    elseif index <= 9 then
        local name = ({"lava","electrolyte","ei-liquid-nitrogen","ei-computing-power"})[index-5]
        local entity = place(state, surface, "pipe")
        local amount = entity.insert_fluid{name=name, amount=50}
        check(name.."-inserted", amount == 50)
        local expected = name == "lava" and amount * 0.05 or 0
        local position, before = entity.position, surface.get_pollution(entity.position)
        safety.on_fluid_entity_registered(entity)
        safety.service_fluid_runtime(64, tick)
        near(name.."-breach-physical", surface.get_pollution(position) - before, expected)
        check(name.."-processed", name == "ei-liquid-nitrogen" and entity.valid and entity.get_fluid_count("ei-nitrogen-gas") == 50 or not entity.valid)
        state.expected[surface.name] = state.expected[surface.name] + expected
        state.last = {due=tick+20, name=name}
    elseif index == 10 then
        -- Controlled producer boundary on a real native carrier, exercising the
        -- non-lava thermal formula without adding a new gameplay fluid.
        local entity = place(state, surface, "pipe")
        entity.destructible = false
        local context = safety.pollution_qc.context(nil, nil, {entity=entity}, "safe", "ei-heated-qc-fluid",
            {amount=50, effect_amount=50, carrier="line"})
        local spec = safety.pollution_qc.spec(context)
        near("thermal-producer-budget", spec.pollution_amount, 1.5)
        local before = surface.get_pollution(entity.position)
        check("thermal-effect-admitted", effects.queue_effect(entity, spec, tick))
        near("thermal-physical", surface.get_pollution(entity.position)-before, 1.5)
        state.expected[surface.name] = state.expected[surface.name]+1.5
        state.last = {due=tick+20, name="thermal"}
    elseif index == 11 then
        local first = place(state, surface, "pipe-to-ground", {state.x,0}, defines.direction.west)
        local second = place(state, surface, "pipe-to-ground", {state.x+5,0}, defines.direction.east)
        first.destructible, second.destructible = false, false
        local before_jobs = scheduler.get_runtime_status().active_jobs
        check("underground-admitted", effects.queue_effect(first, {effect_family="oil", severity="small",
            pollution_amount=7, allow_fire=false, allow_pipeline_fire=true}, tick))
        check("underground-child-queued", scheduler.get_runtime_status().active_jobs >= before_jobs+2)
        state.expected[surface.name] = state.expected[surface.name]+7
        state.last = {due=tick+20, name="underground"}
    elseif index == 12 then
        -- A subsequent independent death must pay its own budget.
        death(state, surface, tick, "subsequent-rupture")
    else
        totals(state, "-before-checkpoint")
        mode("cinematic")
        death(state, surface, tick, "checkpoint-rupture")
        check("checkpoint-has-unpaid-rings", scheduler.get_runtime_status().pending_rings > 0)
        mode(state.original_mode)
        state.complete = true
        return {complete=true, checks=checks, metrics={expected_scripted_totals=state.expected}}
    end
    return {complete=false}
end

return model
