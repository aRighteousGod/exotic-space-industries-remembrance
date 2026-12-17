--==============================================================================
-- ESIR FILE MAP
-- owns: canonical geothermal and Mantle Bloom native encyclopedia scenes
-- loaded_by: entity presentation registry loader
-- cadence: data-final-fixes; preview-only updates inside native simulations
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: geothermal bodies, native recipes and approved sprite sources
--==============================================================================
-- blueprint: .codex/esir/blueprints/entity-presentation.md#contract
local config=require("lib/geothermal-config")
local prefix="ei-geothermal-"

-- These supplies exist only inside a native encyclopedia simulation. They do not
-- register a well, claim a reservoir or create a colony. The purge scene alone
-- loads the main runtime for its production cosmetic stream controller.
local function processor(recipe)
    local p=data.raw.recipe[prefix..recipe]
    local recipe_name = string.format("%q", p.name)
    local lines = {
        "entity.disabled_by_script=false",
        "entity.force.recipes["..recipe_name.."].enabled=true",
        "if not entity.get_recipe() then entity.set_recipe("..recipe_name..") end",
    }
    for _,result in ipairs(p.results or {}) do
        if result.type=="fluid" then
            lines[#lines+1]="for index=1,entity.fluids_count do local fluid=entity.get_fluid(index);if fluid and fluid.name=="..string.format("%q",result.name).." then entity.clear_fluid(index) end end"
        end
    end
    lines[#lines+1]="entity.get_inventory(defines.inventory.crafter_output).clear()"
    for _,input in ipairs(p.ingredients or {}) do
        if input.type=="fluid" then
            lines[#lines+1]=string.format("entity.insert_fluid{name=%q,amount=1000,temperature=%s}",input.name,
                tostring(input.temperature or input.minimum_temperature or data.raw.fluid[input.name].default_temperature))
        else lines[#lines+1]=string.format("entity.get_inventory(defines.inventory.crafter_input).insert{name=%q,count=100}",input.name) end
    end
    return table.concat(lines,"\n")
end

return function(api)
    local entries={}
    for _,kind in ipairs{"assembling-machine","generator","heat-pipe","wall","fluid-turret"} do
        for name,p in pairs(data.raw[kind]) do
            if name:sub(1,#prefix)==prefix and not p.hidden then
                local short=name:sub(#prefix+1);local rig=config.rigs[name]
                local post,update="",""
                if rig then
                    post=string.format("main_entity.disabled_by_script=true\nlocal worker=surface.create_entity{name=%q,position=main_entity.position,direction=main_entity.direction,force=main_entity.force}\nworker.set_recipe(%q)",name.."-worker",prefix.."drill-"..rig.tier.."-1")
                    update=string.format([[local worker=surface.find_entity(%q,{0,0})
if worker and worker.valid then
 worker.disabled_by_script=false
 worker.insert_fluid{name="ei-drill-fluid",amount=1000}
 worker.get_inventory(defines.inventory.crafter_input).insert{name=%q,count=100}
 worker.get_inventory(defines.inventory.crafter_input).insert{name="ei-geothermal-cutting-head",count=100}
 worker.get_inventory(defines.inventory.crafter_output).clear()
end]],name.."-worker",prefix..rig.casing.."-casing")
                elseif short=="survey-station" then
                    update=[[entity.disabled_by_script=false
entity.insert_fluid{name="ei-drill-fluid",amount=120}
entity.get_inventory(defines.inventory.crafter_input).insert{name="ei-geothermal-survey-token",count=1}]]
                elseif short=="exchanger" then update=processor("brine-to-steam")
                elseif short=="anomalous-separator" then update=processor("anomalous-separation")
                elseif short=="cultivation-vessel" then update=processor("cultivation")
                elseif kind=="generator" then
                    post=[[surface.create_entity{name="substation",position={6,0},force=main_entity.force}
local load=surface.create_entity{name="electric-energy-interface",position={8,4},force=main_entity.force}
load.power_production=0;load.power_usage=1000000000;load.electric_buffer_size=1000000000]]
                    update=string.format("entity.clear_fluid(2)\nentity.insert_fluid{name=%q,amount=1000,temperature=%s}",p.fluid_box.filter,tostring(p.maximum_temperature))
                elseif kind=="heat-pipe" then
                    post=[[for y=2,5 do surface.create_entity{name="heat-pipe",position={main_entity.position.x,main_entity.position.y+y},force=main_entity.force} end]]
                    update="entity.temperature=800"
                elseif kind=="fluid-turret" then
                    post=[[local target=surface.create_entity{name="ei-mantle-bloom-root",position={9,0},force="enemy"}]]
                    update=[[entity.insert_fluid{name="ei-geothermal-sterilant",amount=1000}
local target=surface.find_entity("ei-mantle-bloom-root",{9,0})
if target and target.valid then target.health=target.max_health end]]
                elseif kind=="assembling-machine" then
                    post="main_entity.disabled_by_script=true"
                    if short=="production-wellhead" or short=="vent-collector" then update="entity.set_fluid(2,{name='ei-geothermal-hot-brine',amount=500,temperature=300})"
                    elseif short=="reinjection-wellhead" then update="entity.set_fluid(1,{name='ei-geothermal-brine',amount=500,temperature=25})"
                    elseif short=="sealed-loop-head" then update="entity.set_fluid(1,{name='ei-geothermal-sealed-working-fluid',amount=500,temperature=25})\nentity.set_fluid(2,{name='ei-geothermal-hot-sealed-fluid',amount=500,temperature=400})"
                    elseif short=="quench-assembly" then update="entity.insert_fluid{name='water',amount=1000}\nentity.set_fluid(2,{name='steam',amount=100,temperature=165})" end
                end
                if short=="exchanger" or short=="anomalous-separator" or short=="cultivation-vessel" then
                    post=[[surface.create_entity{name="substation",position={6,0},force=main_entity.force}
local supply=surface.create_entity{name="electric-energy-interface",position={8,4},force=main_entity.force}
supply.power_usage=0;supply.power_production=10000000;supply.electric_buffer_size=10000000]]
                end
                local width=p.selection_box[2][1]-p.selection_box[1][1]
                local opts={camera_position={0,-0.25},camera_zoom=width>=7 and 0.72 or width>=5 and 0.95 or 1.25,
                    tiles={name="refined-concrete",area={{-10,-8},{12,12}}},direction=defines.direction.south,
                    init_update_count=180,post_init="surface.destroy_decoratives{area={{-10,-8},{12,12}}}\n"..post,
                    update="local surface=game.surfaces[1]\nlocal entity=surface.find_entity("..string.format("%q",name)..",{0,0})\nif entity and entity.valid then\n"..update.."\nend"}
                -- blueprint-ref: .codex/esir/blueprints/entity-presentation.md#purge-runtime-preview
                if name=="ei-geothermal-purge-turret" then
                    opts.mods={"exotic-space-industries-remembrance","foam-cannon-library"}
                    opts.direction=defines.direction.east
                    opts.camera_position={4.5,0}
                    opts.camera_zoom=1.1
                    opts.tiles.area={{-20,-16},{30,16}}
                end
                entries[#entries+1]=api.entity(name,{type=kind,hit=kind=="wall" and "wall" or "entity",
                    sound=kind=="fluid-turret" and "turret" or kind=="generator" and "steam" or "metal_large",
                    simulation=api.simulation.entity(name,opts),force={factoriopedia_simulation=true}})
            end
        end
    end
    for _,kind in ipairs{"simple-entity-with-force","unit"} do
        for name in pairs(data.raw[kind]) do
            if name:sub(1,16)=="ei-mantle-bloom-" then
                local post,update="",""
                if kind=="unit" then
                    post=[[local target=surface.create_entity{name="stone-wall",position={4,0},force="player"}
storage.ei_geothermal_scene_target=target
main_entity.commandable.set_command{type=defines.command.attack,target=target,distraction=defines.distraction.none}]]
                    -- Native placement may snap the wall away from the requested
                    -- coordinate. Retain its identity so attacks can loop safely.
                    update=[[local target=storage.ei_geothermal_scene_target
if target and target.valid then target.health=target.max_health end]]
                elseif name=="ei-mantle-bloom-cocoon" then
                    post=[[surface.create_entity{name="assembling-machine-2",position={0,0},force="player"}
main_entity.graphics_variation=9
storage.ei_geothermal_scene_frames=0]]
                    -- Preview-only progression, deliberately independent of live
                    -- rescue deadlines. The real machine stays visible throughout.
                    update=[[storage.ei_geothermal_scene_frames=storage.ei_geothermal_scene_frames+1
local cocoon=game.surfaces[1].find_entity("ei-mantle-bloom-cocoon",{0,0})
if cocoon and cocoon.valid then
 cocoon.graphics_variation=9+math.floor((storage.ei_geothermal_scene_frames%480)/120)
end]]
                end
                -- Small bodies need a closer native encyclopedia view. Keep the
                -- mobile attacker and its target together without changing art.
                local zoom=name=="ei-mantle-bloom-blight" and 4
                    or name=="ei-mantle-bloom-node" and 2.5 or kind=="unit" and 2 or 0.95
                entries[#entries+1]=api.entity(name,{type=kind,operational=true,hit="rock",sound="metal_small",
                    simulation=api.simulation.entity(name,{force="enemy",camera_zoom=zoom,
                        camera_position=kind=="unit" and {2,0} or {0,0},
                        tiles={name="stone-path",area={{-10,-8},{12,12}}},init_update_count=120,
                        post_init="surface.destroy_decoratives{area={{-10,-8},{12,12}}}\n"..post,update=update}),force={factoriopedia_simulation=true}})
            end
        end
    end
    return entries
end
