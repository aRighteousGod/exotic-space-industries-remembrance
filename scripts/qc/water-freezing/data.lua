local checks = {}
local function check(name, passed)
    checks[#checks + 1] = {name = name, passed = not not passed}
    assert(passed, name)
end
local function amounts(entries)
    local result = {}
    for _, entry in ipairs(entries) do result[entry.name] = entry.amount end
    return result
end
local recipes = data.raw.recipe
local basic = assert(recipes["ei-water-freezing"])
local assisted = assert(recipes["ei-water-freezing-nitrogen"])
for _, recipe in ipairs({basic, assisted}) do
    local id = recipe.name
    check(id.."-category", #recipe.categories == 1 and recipe.categories[1] == "cryogenics")
    check(id.."-no-bonuses", recipe.allow_productivity == false and recipe.allow_quality == false)
    check(id.."-no-recycling", recipe.auto_recycle == false and not recipes[id.."-recycling"])
    check(id.."-locked", recipe.enabled == false)
    check(id.."-icons", #recipe.icons == 2 and recipe.localised_name[1] == "recipe-name."..id)
    check(id.."-water", amounts(recipe.ingredients).water == 20)
    check(id.."-ice", amounts(recipe.results).ice == 1)
    check(id.."-no-surface-gate", recipe.surface_conditions == nil)
    check(id.."-water-temperature", recipe.ingredients[1].minimum_temperature == nil
        and recipe.ingredients[1].maximum_temperature == nil)
end
check("basic-only-water-and-ice", #basic.ingredients == 1 and #basic.results == 1)
check("assisted-two-inputs-two-outputs", #assisted.ingredients == 2 and #assisted.results == 2)
check("assisted-coolant", amounts(assisted.ingredients)["ei-liquid-nitrogen"] == 25
    and amounts(assisted.results)["ei-nitrogen-gas"] == 62.5)
local speed = data.raw["assembling-machine"]["cryogenic-plant"].crafting_speed
check("baseline-machine-times", basic.energy_required / speed == 5 and assisted.energy_required / speed == 1)
local melting = recipes["ice-melting"]
check("melting-preserved", amounts(melting.ingredients).ice == 1 and amounts(melting.results).water == 20
    and melting.energy_required == 1 and melting.allow_productivity == true)
local nitrogen_cooling = recipes["fluoroketone-cooling"]
local ice_cooling = recipes["ei-fluoroketone-cooling-ice"]
check("paired-coolant-equivalence", amounts(nitrogen_cooling.ingredients)["ei-liquid-nitrogen"]
    / amounts(ice_cooling.ingredients).ice == amounts(assisted.ingredients)["ei-liquid-nitrogen"])
check("paired-gas-equivalence", amounts(nitrogen_cooling.results)["ei-nitrogen-gas"]
    / amounts(ice_cooling.ingredients).ice == amounts(assisted.results)["ei-nitrogen-gas"])
check("paired-cooling-preserved", amounts(nitrogen_cooling.results)["fluoroketone-cold"] == 10
    and amounts(ice_cooling.results)["fluoroketone-cold"] == 10 and amounts(ice_cooling.results).steam == 40)
local tech = data.raw.technology["ei-water-freezing"]
check("new-science-research", tech.unit ~= nil and tech.research_trigger == nil and tech.unit.time == 30)
check("two-unlocks", #tech.effects == 2 and tech.effects[1].recipe == basic.name and tech.effects[2].recipe == assisted.name)
check("optional-branch", tech.age == nil)
local packs = {}
for _, ingredient in ipairs(tech.unit.ingredients) do packs[ingredient[1]] = ingredient[2] end
check("cryogenic-science-required", packs["cryogenic-science-pack"] == 1)
local parents = {}
for _, name in ipairs(tech.prerequisites) do parents[name] = true end
check("after-cryogenic-plant-and-science", parents["cryogenic-plant"] and parents["cryogenic-science-pack"])
data:extend({{type = "mod-data", name = "esir-qc-water-freezing", data = {checks = checks}}})
