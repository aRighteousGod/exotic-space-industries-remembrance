--==============================================================================
-- ESIR FILE MAP
-- owns: salvage items, dismantling, remelting and direct reclamation prototypes
-- loaded_by: data.lua; scripts/data-final-updates/recycling.lua
-- cadence: data stages only; authored recipes restored after native recycling
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: settings and prototype reload
--==============================================================================
-- blueprint: .codex/esir/blueprints/recycling.md#contract
-- blueprint-ref: .codex/esir/blueprints/recycling.md#salvage
local ei_lib = require("lib/lib")
local config = require("lib/scrap-salvage-config")
local utilities = require("prototypes/planet-fulgora/scrap-utilities")
local holmium = require("prototypes/planet-fulgora/holmium-processing")
local salvage = {}
local icon_path = ei_graphics_6_path.."graphics/icons/scrap-salvage/"

-- Product.amount is integral. A fractional expected count belongs solely in
-- extra_count_fraction; an additional random 0..1 range would halve recovery.
---@param name string
---@param mean number
---@return table
local function product(name, mean)
    local whole = math.floor(mean + 1e-12)
    local fraction = mean - whole
    local result = {type="item", name=name, amount=whole}
    if fraction > 1e-12 then result.extra_count_fraction = fraction end
    return result
end

---@param input string
---@param vector number[]
---@param recovery number
---@param slag boolean
---@return table
local function reclaim(input, vector, recovery, slag)
    local results, duration = {}, 0
    for index, nominal in ipairs(vector) do
        duration = duration + nominal
        if nominal > 0 then results[#results+1] = product(config.metals[index], nominal*recovery) end
    end
    if slag then results[#results+1] = {type="item",name="ei-slag",amount=1} end
    local item = data.raw.item[input]
    return {
        type="recipe", name="ei-reclaim-"..input:gsub("^ei%-", ""), categories={"ei-reclamation"},
        localised_name={"scrap-salvage.reclaim", {"item-name."..input}},
        icons=ei_lib.make_icons(item.icon, item.icon_size or 64),
        subgroup="ei-scrap-reclamation", order=input,
        ingredients={{type="item",name=input,amount=1}}, results=results,
        energy_required=math.max(1,duration), enabled=false, auto_recycle=false,
        allow_productivity=false, allow_quality=false, can_set_quality=true, allow_decomposition=false,
        hide_from_player_crafting=true, always_show_made_in=true, main_product="",
    }
end

-- Rebuild from immutable definitions so later category/recipe normalizers and
-- the native reverse-recipe generator cannot replace the authored graph.
function salvage.install_recipes()
    local recipes = {}
    for _, definition in ipairs(config.items) do
        local name = "ei-"..definition.slug
        if definition.tier ~= "metal" then
            local results = {}
            if definition.children then
                for _, child in ipairs(definition.children) do results[#results+1]=product("ei-"..child,1) end
                utilities.append_secondary_outputs(results,definition.slug)
            else
                local names = {}
                for target in pairs(definition.targets) do names[#names+1]=target end
                table.sort(names)
                for _, target in ipairs(names) do
                    results[#results+1]=product(target,definition.targets[target]/definition.arrival)
                end
            end
            if config.core_chances[definition.slug] then
                results[#results+1]={type="item",name="ei-damaged-magnet-core",amount=1,
                    independent_probability=config.core_chances[definition.slug]}
            end
            for _, manual in ipairs({false,true}) do
                local recipe_name = name..(manual and "-dismantling" or "-recycling")
                recipes[#recipes+1] = {
                    type="recipe", name=recipe_name,
                    localised_name={"scrap-salvage.dismantle",{"item-name."..name}},
                    icon=icon_path..definition.slug..".png", icon_size=128, icon_mipmaps=3,
                    categories={manual and "ei-salvage-handcraft" or "recycling"},
                    ingredients={{type="item",name=name,amount=1}}, results=table.deepcopy(results),
                    energy_required=(definition.tier=="outer" and 0.5 or 0.25)*(manual and 4 or 1),
                    subgroup="ei-scrap-dismantling", order=definition.slug..(manual and "-b" or "-a"),
                    enabled=false, auto_recycle=false, allow_productivity=false,
                    allow_quality=not manual, allow_decomposition=false, main_product="",
                    hide_from_player_crafting=not manual, always_show_made_in=not manual,
                    hide_from_bonus_gui=manual,
                }
            end
        else
            local metal = definition.slug:gsub("%-scrap$", "")
            recipes[#recipes+1] = {
                type="recipe", name=name.."-melting", categories={"ei-arc-furnace"},
                localised_name={"scrap-salvage.melt",{"item-name."..name}},
                icon=icon_path..definition.slug..".png", icon_size=128, icon_mipmaps=3,
                ingredients={{type="item",name=name,amount=1}},
                results={{type="fluid",name="ei-molten-"..metal,amount=10,temperature=900,
                    fluidbox_multiplier=ei_lib.recipe_fluidbox_multiplier(nil,true)}},
                energy_required=0.25, enabled=false, auto_recycle=false,
                allow_productivity=false, allow_quality=false, allow_decomposition=false,
                hide_from_player_crafting=true, always_show_made_in=true,
                subgroup="ei-scrap-reclamation", order=name,
            }
        end
        recipes[#recipes+1] = reclaim(name,definition.metal,
            definition.tier=="outer" and 0.5 or (definition.tier=="inner" and 0.66 or 0.75),
            definition.tier=="outer")
    end
    for _, definition in ipairs(config.sorted) do
        recipes[#recipes+1] = reclaim(definition.name,definition.metal,0.75,false)
    end
    data:extend(recipes)
    for _, recipe in ipairs(recipes) do
        ei_lib.add_unlock_recipe(recipe.categories[1]=="ei-reclamation" and "holmium-processing" or "recycling",recipe.name)
    end
    utilities.install_recipes(product)
    holmium.install_recipes()
    for _, character in pairs(data.raw.character) do
        character.crafting_categories = character.crafting_categories or {"crafting"}
        if not ei_lib.table_contains_value(character.crafting_categories,"ei-salvage-handcraft") then
            table.insert(character.crafting_categories,"ei-salvage-handcraft")
        end
    end
end

function salvage.declare()
    holmium.declare()
    data:extend({
        {type="recipe-category",name="ei-reclamation"},
        {type="recipe-category",name="ei-salvage-handcraft"},
        {type="item-subgroup",name="ei-scrap-salvage",group="intermediate-products",order="z-salvage-a"},
        {type="item-subgroup",name="ei-scrap-dismantling",group="intermediate-products",order="z-salvage-b"},
        {type="item-subgroup",name="ei-scrap-reclamation",group="intermediate-products",order="z-salvage-c"},
    })
    for index, definition in ipairs(config.items) do
        data:extend({{
            type="item",name="ei-"..definition.slug,
            icon=icon_path..definition.slug..".png",icon_size=128,icon_mipmaps=3,
            subgroup="ei-scrap-salvage",order=string.format("%02d",index),
            stack_size=definition.tier=="outer" and 50 or (definition.tier=="inner" and 100 or 200),
            weight=definition.tier=="outer" and 20000 or (definition.tier=="inner" and 5000 or 1000),
            localised_description={"scrap-salvage."..definition.tier}, auto_recycle=false,
        }})
    end
    utilities.declare()
    local machine = table.deepcopy(data.raw.furnace["electric-furnace"])
    machine.name = "ei-reclamation-furnace"
    machine.icon = icon_path.."reclamation-furnace.png"
    machine.icon_size = 128
    machine.icon_mipmaps = 3
    machine.icons = nil
    machine.localised_description = {"scrap-salvage.machine"}
    machine.minable = {mining_time=1,result=machine.name}
    machine.max_health = 1000
    machine.collision_box = {{-1.8,-1.8},{1.8,1.8}}
    machine.selection_box = {{-2,-2},{2,2}}
    machine.fast_replaceable_group = nil
    machine.next_upgrade = nil
    machine.crafting_categories = {"ei-reclamation"}
    machine.crafting_speed = 1
    machine.source_inventory_size = 1
    machine.result_inventory_size = 4
    machine.energy_usage = "18MW"
    machine.energy_source = {type="electric",usage_priority="secondary-input",drain="500kW",emissions_per_minute={pollution=4}}
    machine.heating_energy = "100kW"
    machine.module_slots = 2
    machine.allowed_effects = {"speed","consumption","pollution"}
    machine.graphics_set = require("prototypes/planet-fulgora/reclamation-furnace-graphics")
    local connector = ei_lib.make_circuit_connector(0,1.2)
    machine.circuit_connector = {}
    for direction=1,4 do
        machine.circuit_connector[direction] = {points=table.deepcopy(connector[1]),sprites=table.deepcopy(connector[2])}
    end
    data:extend({machine,{
        type="item",name=machine.name,icon=machine.icon,icon_size=128,icon_mipmaps=3,
        localised_name={"entity-name."..machine.name},localised_description={"scrap-salvage.machine"},
        subgroup="smelting-machine",order="z[reclamation]",place_result=machine.name,stack_size=10,weight=200000,
    },{
        type="recipe",name=machine.name,categories={"advanced-crafting"},enabled=false,energy_required=30,
        surface_conditions={{property="magnetic-field",min=99}},
        ingredients={{type="item",name="holmium-plate",amount=25},{type="item",name="ei-steel-beam",amount=20},
            {type="item",name="ei-copper-mechanical-parts",amount=20},{type="item",name="battery",amount=20},
            {type="item",name="advanced-circuit",amount=20},{type="item",name="ei-electronic-parts",amount=20},
            {type="item",name="concrete",amount=40}},
        results={{type="item",name=machine.name,amount=1}},
    }})
    ei_lib.add_unlock_recipe("holmium-processing",machine.name)
    salvage.install_recipes()
end

-- Only acquisition changes with the startup option. Existing inventories,
-- machines and unlocks continue to work after either direction of a switch.
function salvage.replace_sources()
    if settings.startup["ei-scrap-recycling-mode"].value ~= "complex" then return end
    for name, source in pairs(config.sources) do
        local recipe = data.raw.recipe[name]
        if recipe then
            local results = {}
            for _, result in ipairs(recipe.results) do
                if result.name=="ei-scrap-asteroid-chunk" or result.name=="ei-worm-torn-relay-core" then
                    results[#results+1]=table.deepcopy(result)
                end
            end
            -- One shared roll chooses exactly one main object. Asteroid specials
            -- above remain independent additions, including returned chunks.
            local cursor=0
            for index, weight in ipairs(source) do
                if weight>0 then
                    local maximum=cursor+weight/100
                    if index==#source then maximum=1 end
                    results[#results+1]={type="item",name="ei-"..config.pool[index],amount=1,
                        shared_probability={min=cursor,max=maximum}}
                    cursor=maximum
                end
            end
            recipe.results=results
        end
    end
end

return salvage
