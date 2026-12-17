--==============================================================================
-- ESIR FILE MAP
-- owns: immutable salvage graph, material targets and reclamation metal credits
-- loaded_by: prototypes/planet-fulgora/scrap-salvage.lua
-- cadence: data stages only
-- storage_roots: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/recycling.md#contract
-- blueprint-ref: .codex/esir/blueprints/recycling.md#salvage
local config = {}

---@class ScrapSalvageDefinition
---@field slug string
---@field tier "outer"|"inner"|"metal"
---@field children? string[]
---@field weight? number
---@field arrival? number Expected occurrences per 1000 ordinary scrap.
---@field targets? table<string, number> Expected final products per 1000 scrap.
---@field metal number[] Nominal iron, copper and steel ingot equivalents.

local F = 133 / 100
config.factor = F
config.metals = {"iron-plate", "copper-plate", "steel-plate"}
---@type ScrapSalvageDefinition[]
config.items = {
    {slug="seized-drive-unit", tier="outer", weight=15, children={"gear-cassette","winding-pack","structural-cage"}, metal={}},
    {slug="burnt-storm-regulator", tier="outer", weight=8, children={"power-cradle","winding-pack","structural-cage"}, metal={}},
    {slug="crushed-control-cabinet", tier="outer", weight=6, children={"logic-rack","winding-pack","structural-cage"}, metal={}},
    {slug="buckled-traverse-carriage", tier="outer", weight=2, children={"gear-cassette","lattice-cartridge","structural-cage"}, metal={}},
    {slug="stalled-pneumatic-controller", tier="outer", children={"pressure-sequencer","gear-cassette","winding-pack"}, metal={}},
    {slug="gear-cassette", tier="inner", arrival=180,
        targets={["ei-iron-mechanical-parts"]=140*F,["ei-copper-mechanical-parts"]=140*F,["ei-steel-mechanical-parts"]=140*F},
        metal={7*F/18,7*F/18,7*F/18}},
    {slug="winding-pack", tier="inner", arrival=300,
        targets={["copper-cable"]=40*F,["ei-insulated-wire"]=40*F}, metal={0,F/5,0}},
    {slug="power-cradle", tier="inner", arrival=80,
        targets={battery=80*F,["ei-electron-tube"]=40*F}, metal={2*F,9*F/4,0}},
    {slug="logic-rack", tier="inner", arrival=60,
        targets={["electronic-circuit"]=80*F,["advanced-circuit"]=60*F,["ei-electronic-parts"]=15*F,["ei-module-part"]=40*F},
        metal={11*F/6,23*F/3,0}},
    {slug="structural-cage", tier="inner", arrival=310,
        targets={["ei-iron-beam"]=80*F,["ei-copper-beam"]=60*F,["ei-steel-beam"]=40*F,
            ["ei-iron-scrap"]=50*F,["ei-steel-scrap"]=40*F,concrete=100*F},
        metal={21*F/31,12*F/31,12*F/31}},
    {slug="lattice-cartridge", tier="inner", arrival=20,
        targets={["low-density-structure"]=5*F}, metal={0,5*F,F/2}},
    {slug="pressure-sequencer", tier="inner", arrival=10,
        targets={["rp-steam-soul"]=10,["rp-steam-calculator"]=10}, metal={11,5,3}},
    {slug="iron-scrap", tier="metal", metal={1,0,0}},
    {slug="steel-scrap", tier="metal", metal={0,0,1}},
}

---@type table<string, ScrapSalvageDefinition>
config.by_slug = {}
for _, definition in ipairs(config.items) do config.by_slug[definition.slug] = definition end
for _, definition in ipairs(config.items) do
    if definition.children then
        definition.metal = {0,0,0}
        for _, child in ipairs(definition.children) do
            for index, value in ipairs(config.by_slug[child].metal) do
                definition.metal[index] = definition.metal[index] + value
            end
        end
    end
end

-- Fixed salvage-only credits are intentionally conservative. Never recursively
-- value alternate battery/circuit/steam recipes or make their products feedstocks.
config.sorted = {}
for index, metal in ipairs({"iron","copper","steel"}) do
    for _, form in ipairs({{"beam",2},{"mechanical-parts",0.5}}) do
        local vector = {0,0,0}
        vector[index] = form[2]
        config.sorted[#config.sorted+1] = {name="ei-"..metal.."-"..form[1], metal=vector}
    end
end

-- blueprint-ref: .codex/esir/blueprints/recycling.md#utilities
-- Ordered percentages are a single exclusive draw, not independent chances.
-- Utility carriers have no Fe/Cu/steel reclamation credits.
---@class ScrapUtilityItem
---@field slug string
---@field child? string Outer carrier's dismantling product.
---@field bulk? boolean
---@field description? string Item-specific scrap-salvage locale key.
---@type ScrapUtilityItem[]
config.utilities = {
    {slug="fractured-field-assembly",child="ceramic-field-segments"},
    {slug="ceramic-field-segments"}, {slug="magnetic-fines"},
    {slug="sealed-coolant-cassette",child="saturated-ceramic-wick"}, {slug="saturated-ceramic-wick"},
    {slug="ruptured-insulation-pack",child="waterlogged-mineral-felt"}, {slug="waterlogged-mineral-felt"},
    {slug="damaged-cold-store-cartridge",child="frozen-core"}, {slug="frozen-core"},
    {slug="clogged-fuel-filter-drum",child="pitch-soaked-filter-cake"}, {slug="pitch-soaked-filter-cake"},
    {slug="sealed-reserve-fuel-cartridge",child="degraded-fuel-charge"},
    {slug="degraded-fuel-charge"}, {slug="stabilized-fuel-cake"},
    {slug="fused-refractory-rubble",bulk=true}, {slug="damaged-magnet-core"},
    {slug="fused-contact-strips",description="fused-contact-strips"},
    {slug="scored-glass-scrap",description="scored-glass-scrap"},
    {slug="cracked-ceramic-spacers",description="cracked-ceramic-spacers"},
    {slug="carbonized-sealant",description="carbonized-sealant"},
    {slug="spent-carbon-media",description="spent-carbon-media"},
    {slug="fouled-steel-mesh",description="fouled-steel-mesh"},
}
config.pool = {
    "seized-drive-unit", "burnt-storm-regulator", "crushed-control-cabinet", "buckled-traverse-carriage",
    "stalled-pneumatic-controller", "fractured-field-assembly", "sealed-coolant-cassette",
    "ruptured-insulation-pack", "damaged-cold-store-cartridge", "clogged-fuel-filter-drum",
    "sealed-reserve-fuel-cartridge", "fused-refractory-rubble",
}
config.sources = {
    ["scrap-recycling"]={15,8,6,2,1,1,12,10,8,8,4,25},
    ["ei-scrap-asteroid-crushing"]={31*15/23,31*8/23,0,0,1,0,12,10,8,9,4,25},
    ["ei-advanced-scrap-asteroid-crushing"]={0,15.5,11.625,3.875,1,4,9,10,8,8,4,25},
}
config.core_chances = {["seized-drive-unit"]=0.015,["fractured-field-assembly"]=0.15}

-- Independent additions to primary contents. Rubble rolls once per sorting
-- recipe, not once per input item; these finds never return a parent or rubble.
---@type table<string, {slug: string, probability: number}[]>
config.secondary_outputs = {
    ["seized-drive-unit"]={{slug="spent-carbon-media",probability=0.20},{slug="fused-contact-strips",probability=0.10}},
    ["burnt-storm-regulator"]={{slug="cracked-ceramic-spacers",probability=0.20},{slug="fused-contact-strips",probability=0.10}},
    ["crushed-control-cabinet"]={{slug="scored-glass-scrap",probability=0.20},{slug="fused-contact-strips",probability=0.10}},
    ["buckled-traverse-carriage"]={{slug="fouled-steel-mesh",probability=0.20},{slug="carbonized-sealant",probability=0.10}},
    ["stalled-pneumatic-controller"]={{slug="carbonized-sealant",probability=0.20},{slug="spent-carbon-media",probability=0.10}},
    ["fractured-field-assembly"]={{slug="cracked-ceramic-spacers",probability=0.20},{slug="fused-contact-strips",probability=0.10}},
    ["sealed-coolant-cassette"]={{slug="fused-contact-strips",probability=0.20},{slug="carbonized-sealant",probability=0.10}},
    ["ruptured-insulation-pack"]={{slug="cracked-ceramic-spacers",probability=0.20},{slug="fouled-steel-mesh",probability=0.10}},
    ["damaged-cold-store-cartridge"]={{slug="scored-glass-scrap",probability=0.20},{slug="carbonized-sealant",probability=0.10}},
    ["clogged-fuel-filter-drum"]={{slug="fouled-steel-mesh",probability=0.20},{slug="spent-carbon-media",probability=0.10}},
    ["sealed-reserve-fuel-cartridge"]={{slug="carbonized-sealant",probability=0.20},{slug="fouled-steel-mesh",probability=0.10}},
    ["fused-refractory-rubble"]={{slug="scored-glass-scrap",probability=0.20},{slug="cracked-ceramic-spacers",probability=0.10}},
}

-- Product tuples are {name, expected amount, optional fluid marker, optional temperature}.
-- Only the final conversion owns fractional recovery; intermediate transfers are 1:1.
---@class ScrapUtilityRecipe
---@field slug string
---@field category string
---@field seconds number
---@field ingredients table[]
---@field results table[]
---@field technology? string
---@field productivity? boolean
---@field preserve_quality? boolean
---@field ignored_productivity? string
---@field secondary_source? string Source slug whose finds roll once per recipe batch.
---@type ScrapUtilityRecipe[]
config.utility_recipes = {
    {slug="ceramic-field-segments-crushing",category="ei-crushing",seconds=1,
        ingredients={{"ei-ceramic-field-segments",1}},results={{"ei-magnetic-fines",1}}},
    {slug="magnetic-fines-washing",category="ei-purifier",seconds=2,
        ingredients={{"ei-magnetic-fines",2},{"water",2,"fluid"}},
        results={{"ei-holmium-concentrate",1.33},{"ei-dirty-water",2,"fluid"}}},
    {slug="saturated-ceramic-wick-water",category="chemistry",seconds=1,productivity=true,
        ingredients={{"ei-saturated-ceramic-wick",1}},results={{"water",12,"fluid"}}},
    {slug="waterlogged-mineral-felt-water",category="chemistry",seconds=10,productivity=true,
        ignored_productivity="ei-fused-refractory-rubble",
        ingredients={{"ei-waterlogged-mineral-felt",10}},results={{"water",95.2,"fluid"},{"ei-fused-refractory-rubble",1}}},
    {slug="frozen-core-crushing",category="ei-crushing",seconds=1,
        ingredients={{"ei-frozen-core",2}},results={{"ice",1},{"ei-iron-scrap",0.25}}},
    {slug="pitch-soaked-filter-cake-extraction",category="chemistry",seconds=2,
        ingredients={{"ei-pitch-soaked-filter-cake",1}},results={{"ei-residual-oil",4.5,"fluid"}}},
    {slug="degraded-fuel-charge-stabilization",category="chemistry",seconds=5,
        ingredients={{"ei-degraded-fuel-charge",5},{"water",5,"fluid"}},results={{"ei-stabilized-fuel-cake",5}}},
    {slug="stabilized-fuel-cake-compaction",category="advanced-crafting",seconds=5,productivity=true,
        ingredients={{"ei-stabilized-fuel-cake",5}},results={{"solid-fuel",2.25}}},
    {slug="fused-refractory-rubble-sorting",category="ei-crushing",seconds=1,secondary_source="fused-refractory-rubble",
        ingredients={{"ei-fused-refractory-rubble",5}},results={{"stone",133/104},{"ei-slag",133/130}}},
    {slug="damaged-magnet-core-crushing",category="ei-crushing",seconds=4,technology="ei-neodym-refining",
        ingredients={{"ei-damaged-magnet-core",1}},results={{"ei-crushed-neodym",3}}},
    {slug="damaged-magnet-core-refurbishment",category="crafting",seconds=10,
        technology="ei-neodymium-magnet",preserve_quality=true,
        ingredients={{"ei-damaged-magnet-core",2},{"ei-gold-ingot",2},{"ei-insulated-wire",25},{"ei-high-energy-crystal",1}},
        results={{"ei-magnet",1}}},
    {slug="fused-contact-strips-melting",category="ei-arc-furnace",seconds=0.5,
        ingredients={{"ei-fused-contact-strips",2}},results={{"ei-molten-copper",10,"fluid",900}}},
    {slug="scored-glass-scrap-melting",category="ei-arc-furnace",seconds=1,
        ingredients={{"ei-scored-glass-scrap",2}},results={{"ei-molten-glass",5,"fluid"}}},
    {slug="cracked-ceramic-spacers-washing",category="ei-purifier",seconds=2,
        ingredients={{"ei-cracked-ceramic-spacers",2},{"water",2,"fluid"}},
        results={{"ei-ceramic",1},{"ei-dirty-water",2,"fluid"}}},
    {slug="carbonized-sealant-recovery",category="chemistry",seconds=5,
        ingredients={{"ei-carbonized-sealant",5},{"water",5,"fluid"}},
        results={{"plastic-bar",1},{"ei-dirty-water",5,"fluid"}}},
    {slug="spent-carbon-media-washing",category="ei-purifier",seconds=2,
        ingredients={{"ei-spent-carbon-media",2},{"water",2,"fluid"}},
        results={{"carbon",1},{"ei-dirty-water",2,"fluid"}}},
    {slug="fouled-steel-mesh-recycling",category="recycling",seconds=0.5,
        ingredients={{"ei-fouled-steel-mesh",1}},results={{"ei-steel-scrap",0.5}}},
}

-- blueprint-ref: .codex/esir/blueprints/recycling.md#holmium-refining
-- Full prototype-shaped ingredients retain temperature and probability fields.
---@class HolmiumRecipeDefinition
---@field name string
---@field category string
---@field seconds number
---@field icon string
---@field ingredients table[]
---@field results table[]
---@field technology? string
---@field productivity? boolean
---@field main_product string
config.holmium = {
    items={"holmium-crushed-ore","holmium-concentrate","holmium-conditioned-concentrate","holmium-filter-cartridge","holmium-fouled-cartridge"},
    fluids={
        {slug="holmium-conditioned-pulp",base_color={r=0.48,g=0.38,b=0.24},flow_color={r=0.72,g=0.57,b=0.39}},
        {slug="holmium-crude-liquor",base_color={r=0.32,g=0.12,b=0.28},flow_color={r=0.62,g=0.32,b=0.51}},
    },
    ---@type HolmiumRecipeDefinition[]
    recipes={
        {name="ei-holmium-ore-crushing",category="ei-crushing",seconds=1,technology="recycling",icon="holmium-crushed-ore",main_product="ei-holmium-crushed-ore",
            ingredients={{type="item",name="holmium-ore",amount=1}},
            results={{type="item",name="ei-holmium-crushed-ore",amount=1}}},
        {name="ei-holmium-pulp-conditioning",category="chemistry",seconds=2,technology="recycling",icon="holmium-conditioned-pulp",main_product="ei-holmium-conditioned-pulp",
            ingredients={{type="item",name="ei-holmium-crushed-ore",amount=1},{type="fluid",name="water",amount=10},{type="fluid",name="ei-kerosene",amount=1}},
            results={{type="fluid",name="ei-holmium-conditioned-pulp",amount=10}}},
        {name="ei-holmium-flotation",category="ei-purifier",seconds=3,technology="recycling",icon="holmium-concentrate",main_product="ei-holmium-concentrate",
            ingredients={{type="fluid",name="ei-holmium-conditioned-pulp",amount=10}},
            results={{type="item",name="ei-holmium-concentrate",amount=1,independent_probability=0.8},{type="item",name="ei-sand",amount=1},{type="fluid",name="ei-dirty-water",amount=10}}},
        {name="ei-holmium-thermal-conditioning",category="ei-arc-furnace",seconds=2,icon="holmium-conditioned-concentrate",main_product="ei-holmium-conditioned-concentrate",
            ingredients={{type="item",name="ei-holmium-concentrate",amount=1}},
            results={{type="item",name="ei-holmium-conditioned-concentrate",amount=1}}},
        {name="ei-holmium-leaching",category="chemistry",seconds=10,icon="holmium-concentrate",main_product="ei-holmium-crude-liquor",
            ingredients={{type="item",name="ei-holmium-concentrate",amount=4},{type="fluid",name="sulfuric-acid",amount=8},{type="fluid",name="water",amount=20}},
            results={{type="fluid",name="ei-holmium-crude-liquor",amount=300},{type="fluid",name="ei-acidic-water",amount=2},{type="item",name="ei-crushed-slag",amount=1}}},
        {name="ei-holmium-conditioned-leaching",category="chemistry",seconds=10,icon="holmium-conditioned-concentrate",main_product="ei-holmium-crude-liquor",
            ingredients={{type="item",name="ei-holmium-conditioned-concentrate",amount=4},{type="fluid",name="sulfuric-acid",amount=8},{type="fluid",name="water",amount=20}},
            results={{type="fluid",name="ei-holmium-crude-liquor",amount=375},{type="fluid",name="ei-acidic-water",amount=2},{type="item",name="ei-crushed-slag",amount=1}}},
        {name="holmium-solution",category="ei-purifier",seconds=10,icon="holmium-crude-liquor",main_product="holmium-solution",productivity=true,
            ingredients={{type="fluid",name="ei-holmium-crude-liquor",amount=120}},
            results={{type="fluid",name="holmium-solution",amount=100},{type="fluid",name="ei-dirty-water",amount=20,ignored_by_productivity=20}}},
        {name="ei-holmium-filtration",category="ei-purifier",seconds=10,icon="holmium-filter-cartridge",main_product="holmium-solution",productivity=true,
            ingredients={{type="fluid",name="ei-holmium-crude-liquor",amount=120},{type="item",name="ei-holmium-filter-cartridge",amount=1}},
            results={{type="fluid",name="holmium-solution",amount=120},{type="item",name="ei-holmium-fouled-cartridge",amount=1,ignored_by_productivity=1}}},
        {name="ei-holmium-filter-manufacture",category="advanced-crafting",seconds=4,icon="holmium-filter-cartridge",main_product="ei-holmium-filter-cartridge",
            ingredients={{type="item",name="ei-ceramic",amount=2},{type="item",name="ei-steel-mechanical-parts",amount=1},{type="item",name="carbon",amount=2}},
            results={{type="item",name="ei-holmium-filter-cartridge",amount=1}}},
        {name="ei-holmium-filter-regeneration",category="ei-purifier",seconds=4,icon="holmium-fouled-cartridge",main_product="ei-holmium-filter-cartridge",
            ingredients={{type="item",name="ei-holmium-fouled-cartridge",amount=1},{type="item",name="carbon",amount=1},{type="fluid",name="steam",amount=100,minimum_temperature=165}},
            results={{type="item",name="ei-holmium-filter-cartridge",amount=1},{type="fluid",name="ei-dirty-water",amount=9}}},
    },
}

return config
