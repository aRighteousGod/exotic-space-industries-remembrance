--==============================================================================
-- ESIR FILE MAP
-- owns: utility salvage items and authored resource recovery recipes
-- loaded_by: prototypes/planet-fulgora/scrap-salvage.lua
-- cadence: declaration and final recycling reconciliation
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: settings and prototype reload
--==============================================================================
-- blueprint: .codex/esir/blueprints/recycling.md#contract
-- blueprint-ref: .codex/esir/blueprints/recycling.md#utilities
local ei_lib = require("lib/lib")
local config = require("lib/scrap-salvage-config")
local utilities = {}
local icon_path = ei_graphics_6_path.."graphics/icons/scrap-salvage/"

-- blueprint-ref: .codex/esir/blueprints/recycling.md#secondary-finds
---@param results table[] Authored products to extend without changing primary yields.
---@param source_slug string
function utilities.append_secondary_outputs(results, source_slug)
    for _, find in ipairs(config.secondary_outputs[source_slug] or {}) do
        results[#results+1]={type="item",name="ei-"..find.slug,amount=1,independent_probability=find.probability}
    end
end

function utilities.declare()
    data:extend({{type="item-subgroup",name="ei-scrap-utilities",group="intermediate-products",order="z-salvage-d"}})
    for index, definition in ipairs(config.utilities) do
        data:extend({{
            type="item",name="ei-"..definition.slug,
            icon=icon_path..definition.slug..".png",icon_size=128,icon_mipmaps=3,
            subgroup="ei-scrap-utilities",order=string.format("%02d",index),
            stack_size=definition.child and 50 or (definition.bulk and 200 or 100),
            weight=definition.child and 20000 or (definition.bulk and 1000 or 5000),
            localised_description={"scrap-salvage."..(definition.description or (definition.slug=="frozen-core" and "frozen-core" or (definition.child and "utility-outer" or "utility-inner")))},
            auto_recycle=false,
        }})
    end
end

---@param make_product fun(name: string, mean: number): table
function utilities.install_recipes(make_product)
    local recipes, unlocks = {}, {}
    for _, definition in ipairs(config.utilities) do
        local name = "ei-"..definition.slug
        if definition.child then
            for _, manual in ipairs({false,true}) do
                local recipe_name = name..(manual and "-dismantling" or "-recycling")
                local results = {make_product("ei-"..definition.child,1)}
                utilities.append_secondary_outputs(results,definition.slug)
                if config.core_chances[definition.slug] then
                    results[#results+1]={type="item",name="ei-damaged-magnet-core",amount=1,
                        independent_probability=config.core_chances[definition.slug]}
                end
                recipes[#recipes+1]={
                    type="recipe",name=recipe_name,categories={manual and "ei-salvage-handcraft" or "recycling"},
                    localised_name={"scrap-salvage.dismantle",{"item-name."..name}},
                    icon=icon_path..definition.slug..".png",icon_size=128,icon_mipmaps=3,
                    ingredients={{type="item",name=name,amount=1}},results=results,
                    energy_required=manual and 2 or 0.5,enabled=false,auto_recycle=false,
                    allow_productivity=false,allow_quality=not manual,allow_decomposition=false,
                    subgroup="ei-scrap-utilities",order=definition.slug..(manual and "-b" or "-a"),
                    hide_from_player_crafting=not manual,always_show_made_in=not manual,main_product="",
                    hide_from_bonus_gui=manual,
                }
                unlocks[recipe_name]="recycling"
            end
        else
            -- Remove native self/reverse recipes after final regeneration.
            -- Mesh's authored recycler separation is restored below with the
            -- other machine-specific recovery routes.
            data.raw.recipe[name.."-recycling"]=nil
        end
    end
    for _, definition in ipairs(config.utility_recipes) do
        local ingredients, results = {}, {}
        for _, row in ipairs(definition.ingredients) do
            local ingredient={type=row[3] or "item",name=row[1],amount=row[2]}
            if row[3]=="fluid" then ingredient.fluidbox_multiplier=ei_lib.recipe_fluidbox_multiplier() end
            ingredients[#ingredients+1]=ingredient
        end
        local has_solid=false
        for _, row in ipairs(definition.results) do
            local result
            if row[3]=="fluid" then
                result={type="fluid",name=row[1],amount=row[2],fluidbox_multiplier=ei_lib.recipe_fluidbox_multiplier(nil,true)}
                result.temperature=row[4]
            else
                if row[2]>0 and row[2]<1 then
                    result={type="item",name=row[1],amount=1,independent_probability=row[2]}
                else
                    result=make_product(row[1],row[2])
                end
                has_solid=true
            end
            if row[1]==definition.ignored_productivity then result.ignored_by_productivity=row[2] end
            results[#results+1]=result
        end
        if definition.secondary_source then utilities.append_secondary_outputs(results,definition.secondary_source) end
        local input=ingredients[1].name
        local name="ei-"..definition.slug
        local recipe={
            type="recipe",name=name,categories={definition.category},
            localised_name={"scrap-salvage.process",{"item-name."..input}},
            icon=data.raw.item[input].icon,icon_size=128,icon_mipmaps=3,
            ingredients=ingredients,results=results,energy_required=definition.seconds,
            enabled=false,auto_recycle=false,allow_decomposition=false,
            allow_productivity=definition.productivity or false,
            allow_quality=has_solid and not definition.preserve_quality,
            can_set_quality=has_solid or nil,
            subgroup="ei-scrap-utilities",order=definition.slug,
            hide_from_player_crafting=true,always_show_made_in=true,main_product="",
        }
        if definition.preserve_quality then
            recipe.categories={"crafting","ei-electronics"}
            recipe.localised_name={"scrap-salvage.refurbish",{"item-name.ei-magnet"}}
        end
        recipes[#recipes+1]=recipe
        unlocks[name]=definition.technology or "recycling"
    end
    data:extend(recipes)
    for _, recipe in ipairs(recipes) do ei_lib.add_unlock_recipe(unlocks[recipe.name],recipe.name) end
end

return utilities
