--==============================================================================
-- ESIR FILE MAP
-- owns: holmium mineral preparation, refining and reusable filtration prototypes
-- loaded_by: prototypes/planet-fulgora/scrap-salvage.lua
-- cadence: declaration and final recipe reconciliation
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: settings and prototype reload
--==============================================================================
-- blueprint: .codex/esir/blueprints/recycling.md#contract
-- blueprint-ref: .codex/esir/blueprints/recycling.md#holmium-refining
local ei_lib = require("lib/lib")
local config = require("lib/scrap-salvage-config").holmium
local holmium = {}
local icon_path = ei_graphics_6_path.."graphics/icons/scrap-salvage/"

function holmium.declare()
    data:extend({{type="item-subgroup",name="ei-holmium-refining",group="intermediate-products",order="z-salvage-e"}})
    for index, slug in ipairs(config.items) do
        data:extend({{type="item",name="ei-"..slug,icon=icon_path..slug..".png",icon_size=128,icon_mipmaps=3,
            subgroup="ei-holmium-refining",order=string.format("a-%02d",index),stack_size=100,weight=5000,auto_recycle=false}})
    end
    for index, definition in ipairs(config.fluids) do
        data:extend({{type="fluid",name="ei-"..definition.slug,icon=icon_path..definition.slug..".png",icon_size=128,icon_mipmaps=3,
            subgroup="ei-holmium-refining",order=string.format("b-%02d",index),default_temperature=15,
            base_color=definition.base_color,flow_color=definition.flow_color,auto_barrel=false}})
    end
    -- Set the shared first-concentrate trigger before set-age-packs optionally
    -- converts it to science research. Never restore a trigger in install_recipes.
    local technology=data.raw.technology["holmium-processing"]
    if technology.research_trigger then
        technology.research_trigger={type="craft-item",item="ei-holmium-concentrate",count=1}
    end
end

function holmium.install_recipes()
    for _, slug in ipairs(config.items) do data.raw.recipe["ei-"..slug.."-recycling"]=nil end
    local recipes={}
    for index, definition in ipairs(config.recipes) do
        local ingredients,results=table.deepcopy(definition.ingredients),table.deepcopy(definition.results)
        for _, ingredient in ipairs(ingredients) do
            if ingredient.type=="fluid" then ingredient.fluidbox_multiplier=ei_lib.recipe_fluidbox_multiplier() end
        end
        local has_solid=false
        for _, result in ipairs(results) do
            if result.type=="fluid" then result.fluidbox_multiplier=ei_lib.recipe_fluidbox_multiplier(nil,true)
            else has_solid=true end
        end
        recipes[#recipes+1]={type="recipe",name=definition.name,categories={definition.category},
            localised_name={"holmium-refining."..definition.name},icon=icon_path..definition.icon..".png",icon_size=128,icon_mipmaps=3,
            ingredients=ingredients,results=results,energy_required=definition.seconds,
            enabled=false,auto_recycle=false,allow_decomposition=false,allow_productivity=definition.productivity or false,
            allow_quality=false,can_set_quality=has_solid,main_product=definition.main_product,
            hide_from_player_crafting=true,always_show_made_in=true,
            subgroup="ei-holmium-refining",order=string.format("c-%02d",index)}
    end
    data:extend(recipes)
    for _, definition in ipairs(config.recipes) do
        ei_lib.add_unlock_recipe(definition.technology or "holmium-processing",definition.name)
    end
end

return holmium
