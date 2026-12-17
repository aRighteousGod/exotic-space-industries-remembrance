local support = require("support")
local checks = {}
local function check(name, passed, detail)
    checks[#checks + 1] = {name = name, passed = not not passed, detail = detail}
    assert(passed, name)
end
local function near(a, b) return math.abs(a - b) < 0.001 end

---@param tick uint
---@return EsirNativeResult
local function poll(tick)
    local state = storage.water_freezing
    if support.phase() ~= "candidate" then
        check("saved-fixture", state and state.complete)
        check("researched-after-reload", state.force.technologies["ei-water-freezing"].researched)
        for _, name in ipairs({"ei-water-freezing", "ei-water-freezing-nitrogen"}) do
            check("unlocked-after-reload-"..name, state.force.recipes[name].enabled)
        end
        check("saved-ice", state.basic.get_output_inventory().get_item_count("ice") == 2
            and state.assisted.get_output_inventory().get_item_count("ice") == 2)
        check("saved-return-gas", near(state.assisted.get_fluid_count("ei-nitrogen-gas"), 125))
        return {complete = true, checks = checks}
    end
    if not state then
        for _, row in ipairs(prototypes.mod_data["esir-qc-water-freezing"].data.checks) do checks[#checks + 1] = row end
        local force = game.create_force("water-freezing-qc")
        local tech = force.technologies["ei-water-freezing"]
        force.technologies["cryogenic-plant"].researched = true
        force.technologies["cryogenic-science-pack"].researched = true
        check("existing-prerequisite-research-does-not-grant-freezing", not tech.researched)
        for _, name in ipairs({"ei-water-freezing", "ei-water-freezing-nitrogen"}) do
            check("locked-before-research-"..name, not force.recipes[name].enabled)
        end
        tech.researched = true
        for _, name in ipairs({"ei-water-freezing", "ei-water-freezing-nitrogen"}) do
            check("unlocked-by-research-"..name, force.recipes[name].enabled)
        end
        local surface = game.create_surface("water-freezing-qc", {width = 64, height = 64})
        surface.request_to_generate_chunks({0, 0}, 1)
        surface.force_generate_chunk_requests()
        for _, entity in ipairs(surface.find_entities()) do entity.destroy() end
        local tiles = {}
        for x = -20, 20 do for y = -10, 10 do tiles[#tiles + 1] = {name = "refined-concrete", position = {x, y}} end end
        surface.set_tiles(tiles)
        state = {force = force, start = tick, observed = {}, first = {}, second = {}}
        storage.water_freezing = state
        for index, key in ipairs({"basic", "assisted", "blocked"}) do
            local entity = assert(surface.create_entity{name = "cryogenic-plant", position = {-12 + index * 8, 0}, force = force})
            state[key] = entity
            entity.set_recipe(key == "basic" and "ei-water-freezing" or "ei-water-freezing-nitrogen")
            check(key.."-water-input", near(entity.insert_fluid{name = "water", amount = key == "blocked" and 20 or 40}, key == "blocked" and 20 or 40))
            if key ~= "basic" then
                check(key.."-nitrogen-input", near(entity.insert_fluid{name = "ei-liquid-nitrogen", amount = key == "blocked" and 25 or 50}, key == "blocked" and 25 or 50))
            end
            if key == "blocked" then
                for box = 1, entity.fluids_count do
                    local filter = entity.get_fluid_filter(box)
                    if filter and filter.name == "ei-nitrogen-gas" then
                        entity.set_fluid(box, {name = "ei-nitrogen-gas", amount = entity.get_fluid_capacity(box)})
                        state.blocked_output = box
                    end
                end
            end
            check(key.."-base-speed", near(entity.crafting_speed, 1.5))
            entity.energy = 1000000000
        end
        return {complete = false}
    end
    local elapsed = tick - state.start
    for _, key in ipairs({"basic", "assisted", "blocked"}) do
        local entity = state[key]
        entity.energy = 1000000000
        local count = entity.products_finished
        if key ~= "blocked" then
            if count >= 1 and not state.first[key] then state.first[key] = elapsed end
            if count >= 2 and not state.second[key] then state.second[key] = elapsed end
        end
    end
    if elapsed == 180 then
        check("full-gas-output-blocks-production", state.blocked.products_finished == 0)
        state.blocked.remove_fluid(state.blocked_output, 1000000)
    end
    if elapsed >= 650 then
        for _, key in ipairs({"basic", "assisted"}) do
            local entity = state[key]
            local ticks = key == "basic" and 300 or 60
            check(key.."-two-crafts", entity.products_finished == 2)
            check(key.."-first-craft-time", state.first[key] and math.abs(state.first[key] - ticks) <= 2, state.first[key])
            check(key.."-steady-craft-time", state.second[key] - state.first[key] == ticks, state.second[key] - state.first[key])
            check(key.."-two-ice", entity.get_output_inventory().get_item_count("ice") == 2)
            check(key.."-water-consumed", near(entity.get_fluid_count("water"), 0))
        end
        check("nitrogen-consumed", near(state.assisted.get_fluid_count("ei-liquid-nitrogen"), 0))
        check("gas-returned", near(state.assisted.get_fluid_count("ei-nitrogen-gas"), 125))
        check("cleared-gas-output-resumes", state.blocked.products_finished == 1)
        check("resumed-recipe-quantities", state.blocked.get_output_inventory().get_item_count("ice") == 1
            and near(state.blocked.get_fluid_count("ei-nitrogen-gas"), 62.5))
        state.complete = true
        return {complete = true, checks = checks, metrics = {first_craft_ticks = state.first, second_craft_ticks = state.second}}
    end
    return {complete = false}
end

return {poll = poll}
