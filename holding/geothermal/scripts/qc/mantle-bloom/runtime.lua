-- Managed native fixture, never shipped by the gameplay pack.
local bloom=require("scripts/control/mantle-bloom")
local config=require("lib/geothermal-config")
local colony_fixture=require("scripts/control/qc-bloom-colonies")
local persistence_fixture=require("scripts/control/qc-bloom-persistence")
local protection_fixture=require("scripts/control/qc-bloom-protection")
local natural_fixture=require("scripts/control/qc-bloom-natural-growth")
local settings_fixture=require("scripts/control/qc-bloom-settings")
local presentation_fixture=require("scripts/control/qc-bloom-presentation")
local sterilization_fixture=require("scripts/control/qc-bloom-sterilization")
local front_fixture=require("scripts/control/qc-bloom-purge-front")
local native_support=require("__esir-qc-native-tests__.support")
local checks={}
local f={}
local function check(name,passed,detail) checks[#checks+1]={name=name,passed=not not passed,detail=detail} end
local function conservation(colony,label)
    local mass=colony.stock
    for _,member in pairs(bloom.state().members) do if member.colony==colony.id then mass=mass+member.mass end end
    check(label.."-forms-sum",math.abs(mass-colony.biomass)<0.001,{mass=mass,biomass=colony.biomass})
    check(label.."-lifetime-ledger",math.abs(colony.seed_biomass+colony.consumed_biomass-colony.lost_biomass-colony.biomass)<0.001)
end
remote.add_interface("esir-native-tests",{step=function(tick)
    if native_support.phase()~="candidate" then return {complete=persistence_fixture.restore(tick,check),checks=checks} end
    if native_support.config.checkpoint then return {complete=persistence_fixture.checkpoint(tick,check),checks=checks} end
    if not f.start then
        f.start=tick;f.surface=game.planets.nauvis.surface
        local surface=f.surface
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{-28,-8},{8,28}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
        local tiles={};for x=-28,8 do for y=-8,28 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles);surface.set_hidden_tile({-8,8},"grass-1")
        local quality=prototypes.quality.legendary and "legendary" or "normal"
        f.machine=assert(surface.create_entity{name="assembling-machine-2",position={-4,8},quality=quality,force="player"})
        f.machine.set_recipe("iron-gear-wheel")
        f.machine.get_inventory(defines.inventory.crafter_input).insert{name="iron-plate",count=20}
        f.identity=f.machine.unit_number;f.quality=f.machine.quality.name
        f.items=f.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")
        f.recipe=f.machine.get_recipe().name
        f.original_disabled=f.machine.disabled_by_script;f.original_minable=f.machine.minable_flag
        f.exchanger=assert(surface.create_entity{name="ei-geothermal-exchanger",position={-4,-3},force="player"})
        f.exchanger.set_recipe("ei-geothermal-brine-to-steam")
        f.exchanger.disabled_by_script=true;f.exchanger.minable_flag=false
        f.exchanger.set_fluid(1,{name="ei-geothermal-hot-brine",amount=50,temperature=300})
        f.fluid=f.exchanger.get_fluid(1)
        f.chest=assert(surface.create_entity{name="steel-chest",position={-3,2},force="player"})
        f.chest.insert{name="iron-plate",count=1000}
        f.colony=assert(bloom.release(surface,{x=-8,y=8},game.forces.player,tick,24e6))
        check("separate-bloom-force",f.colony and game.forces[config.force_name]~=game.forces.enemy)
        check("initial-stage-one",f.colony.stage==1 and f.colony.biomass==96)
        conservation(f.colony,"initial")
        -- Authored contact patch for timing/custody; natural spread has its own fixture.
        local stock=f.colony.stock
        local patch=assert(bloom.qc.spawn(f.colony,"blight",{x=-3.5,y=0.5},1,tick))
        local key="-4:0"
        f.colony.cell_order[#f.colony.cell_order+1]=key
        f.colony.cells[key]={entity=patch,root=next(f.colony.roots),index=#f.colony.cell_order}
        f.colony.occupied=f.colony.occupied+1
        bloom.state().members[patch.unit_number].cell=key
        check("authored-contact-patch-conserves-mass",f.colony.stock==stock-1 and f.colony.biomass==96
            and bloom.state().members[patch.unit_number].colony==f.colony.id)
        for _,entity in ipairs{f.machine,f.exchanger,f.chest} do bloom.contact(entity,f.colony,tick) end
        f.protected=assert(surface.create_entity{name="steel-chest",position={3,20},force="player"})
        f.protected.destructible=false
        check("indestructible-excluded",not bloom.can_encase(f.protected))
        f.natural=natural_fixture.begin(surface,tick,check)
        f.presentation=presentation_fixture.begin(surface,tick,check)
    end
    local elapsed=tick-f.start
    presentation_fixture.step(f.presentation,tick,check)
    if elapsed<=12720 then natural_fixture.step(f.natural,tick,check,conservation) end
    if elapsed==1740 then
        check("contact-before-30s",not bloom.state().encasements[f.machine.unit_number].cocoon)
    elseif elapsed==1860 then
        local s=bloom.state()
        local first=s.encasements[f.machine.unit_number];local second=s.encasements[f.exchanger.unit_number]
        check("native-cocoon-after-contact",first and first.cocoon and first.cocoon.valid)
        check("native-fluid-machine-cocoon",second and second.cocoon and second.cocoon.valid)
        local chest=s.encasements[f.chest.unit_number]
        check("native-passive-machine-cocoon",chest and chest.cocoon and chest.cocoon.valid)
        check("native-rescue-window-180s",first and first.deadline-first.started==config.contact_ticks+config.rescue_ticks)
        check("native-operation-disabled",f.machine.disabled_by_script and not f.machine.minable_flag)
        check("native-entity-identity-kept",f.machine.unit_number==f.identity and f.machine.quality.name==f.quality)
        check("native-recipe-kept",f.machine.get_recipe().name==f.recipe)
        check("native-inventory-kept",f.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==f.items)
        conservation(f.colony,"encased")
        if first and first.cocoon then first.cocoon.die(game.forces.player) end
        if second and second.cocoon then second.cocoon.die(game.forces.player) end
        check("native-rescue-restores-only-owned-flags",f.machine.disabled_by_script==f.original_disabled and f.machine.minable_flag==f.original_minable)
        check("native-rescue-preserves-preexisting-flags",f.exchanger.disabled_by_script and not f.exchanger.minable_flag)
        local fluid=f.exchanger.get_fluid(1)
        check("native-rescue-fluid-custody",fluid and fluid.name==f.fluid.name and fluid.amount==f.fluid.amount and fluid.temperature==f.fluid.temperature)
        check("native-rescue-keeps-inventory",f.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==f.items)
        check("native-rescue-keeps-quality",f.machine.quality.name==f.quality)
        -- Move rescued equipment out of feeding reach; this is an explicit fixture
        -- isolation step, not a gameplay rescue side effect.
        f.machine.teleport({-24,24});f.exchanger.teleport({-24,8})
        conservation(f.colony,"rescued")
    elseif elapsed==12540 then
        check("consumption-before-deadline",f.chest.valid)
    elseif elapsed==12780 then
        check("native-consumption-after-180s",not f.chest.valid)
        check("bounded-chest-material-value",f.colony.consumed_biomass==8,f.colony.consumed_biomass)
        conservation(f.colony,"consumed")
        local tile=f.surface.get_tile(-8,8)
        check("native-foundation-preserved",tile.name=="refined-concrete" and tile.hidden_tile=="grass-1")
        -- A separate controlled-contact probe prepares disable cleanup without
        -- pretending that this artificial clock jump verifies native timing.
        bloom.contact(f.machine,f.colony,tick-config.contact_ticks)
        bloom.contact(f.machine,f.colony,tick)
        check("disable-cleanup-fixture-encased",not f.machine.minable_flag)
        settings.global["ei-geothermal-mantle-bloom"]={value=false}
    elseif elapsed==13020 then
        check("disable-restores-surviving-machine",f.machine.valid and f.machine.minable_flag==f.original_minable and f.machine.disabled_by_script==f.original_disabled)
        check("disable-retired-owned-hostiles",next(bloom.state().members)==nil and next(bloom.state().colonies)==nil)
        check("disable-cleared-encasements",next(bloom.state().encasements)==nil)
        check("disable-cleared-contact-art",f.surface.count_entities_filtered{name="ei-mantle-bloom-contact"}==0)
        settings.global["ei-geothermal-mantle-bloom"]={value=true}
        f.surface.request_to_generate_chunks({32,64},1);f.surface.force_generate_chunk_requests()
        for _,entity in ipairs(f.surface.find_entities_filtered{area={{16,50},{48,80}},type={"tree","simple-entity","resource"}}) do entity.destroy() end
        local tiles={};for x=16,48 do for y=50,80 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        f.surface.set_tiles(tiles)
        f.purge_colony=assert(bloom.release(f.surface,{x=32,y=64},game.forces.player,tick,24e6))
        local id=next(f.purge_colony.roots);f.purge_root=bloom.state().members[id].entity
        f.purge_key=f.surface.index..":"..math.floor(f.purge_root.position.x)..":"..math.floor(f.purge_root.position.y)
        f.purge_turret=assert(f.surface.create_entity{name="ei-geothermal-purge-turret",position={20,64},direction=defines.direction.east,force="player"})
        f.purge_turret.set_fluid(1,{name="ei-geothermal-sterilant",amount=500,temperature=25})
    elseif elapsed==14220 then
        check("native-purge-turret-kills-root",not f.purge_root.valid)
        check("native-purge-marks-sterile-ground",(bloom.state().sterilized[f.purge_key] or 0)>tick)
        check("native-purge-treats-empty-neighbor",(bloom.state().sterilized[f.surface.index..":34:66"] or 0)>tick)
        check("native-purge-consumes-real-fluid",f.purge_turret.get_fluid_count("ei-geothermal-sterilant")<500)
        check("native-sterilant-does-not-start-fire",f.surface.count_entities_filtered{area={{16,50},{48,80}},type="fire"}==0)
        local inert=0
        for _,item in ipairs(f.surface.find_entities_filtered{area={{16,50},{48,80}},type="item-entity"}) do
            if item.stack.valid_for_read and item.stack.name=="ei-geothermal-inert-mantle-biomass" then inert=inert+item.stack.count end
        end
        check("native-sterilized-root-inert-harvest",inert>0,inert)
        conservation(f.purge_colony,"purged")
        colony_fixture(f.surface,tick,check,conservation)
        protection_fixture(f.surface,tick,check)
        sterilization_fixture(f.surface,tick,check)
        f.settings=settings_fixture.begin(f.surface,tick,check)
        f.front=front_fixture.begin(f.surface,tick,check)
    end
    local settings_complete=f.settings and settings_fixture.step(f.settings,tick,check)
    local front_complete=f.front and front_fixture.step(f.front,tick,check)
    if settings_complete and front_complete then return {complete=true,checks=checks} end
    return {complete=false}
end})
