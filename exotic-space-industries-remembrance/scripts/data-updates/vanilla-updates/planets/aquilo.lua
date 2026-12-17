--==============================================================================
-- ESIR FILE MAP
-- owns: Aquilo chemistry adjustments and cryogenic water-freezing research
-- loaded_by: scripts/data-updates/vanilla-updates/space-age.lua
-- cadence: data-updates load
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: data stage reload
--==============================================================================
-- blueprint: .codex/esir/blueprints/research-and-progression.md#contract
local ei_lib = require("lib/lib")
local ei_data = require("lib/data")

--swap solid fuel for light oil in fluoroketone
ei_lib.recipe_remove("fluoroketone","solid-fuel")
ei_lib.recipe_add("fluoroketone","light-oil",30,true)
local cryo = ei_lib.raw["assembling-machine"]["cryogenic-plant"]
if cryo then
    cryo.energy_usage = "31MW"
    cryo.energy_source.emissions_per_minute.pollution = 18 --def 6
    cryo.crafting_speed = 1.5
    cryo.module_slots = 4
    table.insert(cryo.crafting_categories,"ei-cooler")
end

-- blueprint-ref: .codex/esir/blueprints/research-and-progression.md#water-freezing
-- The paired fluoroketone coolers exchange 50 liquid nitrogen (125 gas) or
-- 2 ice for the same 10 cold fluoroketone: one ice uses 25 nitrogen, returns 62.5 gas.
-- Durations give 5s / 1s per ice in ESIR's normal, unmodified speed-1.5 plant.
local ice = data.raw.item["ice"]
local water = data.raw.fluid["water"]
local nitrogen = data.raw.fluid["ei-liquid-nitrogen"]
local freezing_science = table.deepcopy(ei_data.science["computer-age-space"])
table.insert(freezing_science, {"cryogenic-science-pack", 1})

---@type data.RecipePrototype
local water_freezing = {
    type = "recipe",
    name = "ei-water-freezing",
    categories = {"cryogenics"},
    subgroup = "fluid-recipes",
    order = "d[other-chemistry]-c[ice-melting]-a[freezing]",
    icons = ei_lib.make_icons(ice.icon, ice.icon_size, water.icon, water.icon_size, 0.25, {-8, -8}, nil,
        {base_scale = 0.4, base_shift = {3, 3}}),
    localised_name = {"recipe-name.ei-water-freezing"},
    localised_description = {"recipe-description.ei-water-freezing"},
    energy_required = 7.5,
    ingredients = {
        {type = "fluid", name = "water", amount = 20, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()},
    },
    results = {{type = "item", name = "ice", amount = 1}},
    main_product = "ice",
    enabled = false,
    always_show_made_in = true,
    allow_productivity = false,
    allow_quality = false,
    auto_recycle = false,
    allow_decomposition = false,
}

---@type data.RecipePrototype
local nitrogen_freezing = table.deepcopy(water_freezing)
nitrogen_freezing.name = "ei-water-freezing-nitrogen"
nitrogen_freezing.order = "d[other-chemistry]-c[ice-melting]-b[freezing-nitrogen]"
nitrogen_freezing.icons = ei_lib.make_icons(ice.icon, ice.icon_size, nitrogen.icon, nitrogen.icon_size, 0.25, {-8, -8}, nil,
    {base_scale = 0.4, base_shift = {3, 3}})
nitrogen_freezing.localised_name = {"recipe-name.ei-water-freezing-nitrogen"}
nitrogen_freezing.localised_description = {"recipe-description.ei-water-freezing-nitrogen"}
nitrogen_freezing.energy_required = 1.5
table.insert(nitrogen_freezing.ingredients,
    {type = "fluid", name = "ei-liquid-nitrogen", amount = 25, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()})
table.insert(nitrogen_freezing.results,
    {type = "fluid", name = "ei-nitrogen-gas", amount = 62.5, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier(nil, true)})

---@type data.TechnologyPrototype
local freezing_technology = {
    type = "technology",
    name = "ei-water-freezing",
    icons = ei_lib.make_icons("__space-age__/graphics/technology/cryogenic-plant.png", 256,
        ice.icon, ice.icon_size, 0.8, {40, 40}),
    prerequisites = {"cryogenic-plant", "cryogenic-science-pack"},
    effects = {
        {type = "unlock-recipe", recipe = "ei-water-freezing"},
        {type = "unlock-recipe", recipe = "ei-water-freezing-nitrogen"},
    },
    unit = {count = 100, time = 30, ingredients = freezing_science},
}
data:extend({water_freezing, nitrogen_freezing, freezing_technology})

data:extend({
    {
    name = "ei-fluorite-fluorine-calcite",
    type = "recipe",
    categories = {"chemistry"},
    energy_required = 6,
    ingredients = {
        {type = "fluid", name = "fluorine", amount = 15, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()},
        {type = "item", name = "calcite", amount = 1},
    },
    results = {
        {type = "item", name = "ei-fluorite", amount = 2},
        {type = "fluid", name = "ei-carbon-dioxide", amount = 10, ignored_by_stats = 10, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier(nil, true)},
    },
    always_show_made_in = true,
    enabled = false,
    main_product = "ei-fluorite",
    },
    {
        name = "ei-fluorine-vent",
        type = "recipe",
        categories = {"ei-lufter"},
        energy_required = 1,
        ingredients = {
            {type = "fluid", name = "fluorine", amount = 50, fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()},
        },
        results = {},
        always_show_made_in = true,
        enabled = false,
        icon = data.raw.fluid["fluorine"].icon,
        icon_size = data.raw.fluid["fluorine"].icon_size,
        icons = {
            { icon = data.raw.fluid["fluorine"].icon, scale = 1 },
            { icon = "__base__/graphics/icons/signal/signal-no-entry.png", scale = 1.5}
        },
        subgroup = "fluid-recipes",
        order = "b[fluid-chemistry]-i[ei-fluorine-vent]"
    },
})
ei_lib.add_unlock_recipe("ei-nitric-acid", "ei-dirty-water-fluorite-nitric")
ei_lib.add_unlock_recipe("ei-carbon-manipulation", "ei-coal-gas-carbon-dioxide")
table.insert(data.raw["technology"]["planet-discovery-aquilo"].effects, {type = "unlock-recipe", recipe = "ei-fluorite-fluorine-calcite"})
table.insert(data.raw["technology"]["planet-discovery-aquilo"].effects, {type = "unlock-recipe", recipe = "ei-fluorine-vent"})
ei_lib.add_unlock_recipe("planet-discovery-aquilo", "ei-carbon-dioxide-vent")

local lithium_plate = ei_lib.raw.recipe["lithium-plate"]
if lithium_plate then
    lithium_plate.results[2] =
    {type = "item", name = "ei-slag", amount_min = 1,amount_max=2, independent_probability = 0.11,ignored_by_stats=2}
    lithium_plate.icon = data.raw.item["lithium-plate"].icon
    lithium_plate.icon_size = data.raw.item["lithium-plate"].icon_size
    lithium_plate.localised_name = {"item-name.lithium-plate"}
    end

local fluoro_cooling = ei_lib.raw.recipe["fluoroketone-cooling"]
if fluoro_cooling then
	fluoro_cooling.ingredients = {
        { type = "fluid", name = "ei-liquid-nitrogen", amount = 50, ignored_by_stats = 50 , fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()},
        { type = "fluid", name = "fluoroketone-hot", amount = 10, ignored_by_stats = 10 , fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier()},
	}
	fluoro_cooling.results = {
        { type = "fluid", name = "ei-nitrogen-gas", amount = 125, ignored_by_stats = 125 , fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier(nil, true)},
        { type = "fluid", name = "fluoroketone-cold", amount = 10, temperature = -150, ignored_by_stats = 10 , fluidbox_multiplier = ei_lib.recipe_fluidbox_multiplier(nil, true)},
	}
end
