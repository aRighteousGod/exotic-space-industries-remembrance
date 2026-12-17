-- Native crafting controls, operator trip custody and Bloom suspension ownership.
-- Only the encasement preparation uses a controlled clock; work intervals are real.
local geothermal=require("scripts/control/geothermal")
local gui=require("scripts/control/geothermal-gui")
local scheduler=require("lib/runtime-scheduler")
local config=require("lib/geothermal-config")
local presentation=require("scripts/control/geothermal-presentation")
local wells,bloom=geothermal.wells,geothermal.bloom
local prefix="ei-geothermal-"
local model={}
local function work(entity) return entity.products_finished+entity.crafting_progress end
local function find(root,action)
    if root.tags and root.tags.action==action then return root end
    for _,child in pairs(root.children) do local found=find(child,action);if found then return found end end
end
local function action(f,name,tick,state)
    local player=game.get_player(1)
    gui.open(player,f.record,tick,true)
    local element=assert(find(player.gui.screen["ei-geothermal-console"],name=="cultivation-bypass" and "review" or name),name)
    if state~=nil and name~="cultivation-bypass" then element.state=state end
    gui.on_action{element=element,player_index=player.index,tick=tick}
    if name=="cultivation-bypass" then gui.on_action{element=find(player.gui.screen["ei-geothermal-console"],"arm"),player_index=player.index,tick=tick} end
    gui.close(player);wells.step(f.record,tick)
end
local function encase(f,tick)
    bloom.contact(f.entity,f.colony,tick-config.contact_ticks)
    bloom.contact(f.entity,f.colony,tick)
    return assert(bloom.state().encasements[f.entity.unit_number])
end
function model.begin(surface,tick,check)
    local f={start=tick}
    -- Isolate this authored crafting/rescue scene from generated native enemies.
    -- Bloom remains hostile and every fixture target stays destructible.
    for _,entity in ipairs(surface.find_entities_filtered{area={{640,-440},{864,-216}},force="enemy"}) do entity.destroy() end
    f.entity=assert(surface.create_entity{name=prefix.."cultivation-vessel",position={752,-328},force="player",raise_built=true})
    f.record=assert(geothermal.geology.state().installations[f.entity.unit_number])
    -- The fixture steps this installation explicitly, retaining real native craft ticks.
    scheduler.deadline_remove(geothermal.geology.state().queue,f.record.id)
    game.forces.player.recipes[prefix.."cultivation"].enabled=true
    game.forces.player.technologies[prefix.."well-servicing"].researched=true
    f.entity.set_recipe(prefix.."cultivation")
    for _,ingredient in ipairs(prototypes.recipe[prefix.."cultivation"].ingredients) do
        if ingredient.type=="fluid" then
            for index=1,f.entity.fluids_count do
                local filter=f.entity.get_fluid_filter(index)
                if filter and filter.name==ingredient.name then f.entity.set_fluid(index,{name=ingredient.name,amount=ingredient.amount*20}) end
            end
        else f.entity.get_inventory(defines.inventory.crafter_input).insert{name=ingredient.name,count=ingredient.amount*20} end
    end
    surface.create_entity{name="substation",position={759,-328},force="player"}
    local power=assert(surface.create_entity{name="electric-energy-interface",position={759,-334},force="player"})
    power.power_usage=0;power.power_production=5e6;power.electric_buffer_size=5e6
    local driver=assert(surface.create_entity{name="constant-combinator",position={756,-323},force="player"})
    local behavior=driver.get_or_create_control_behavior();f.signals=behavior.get_section(1) or behavior.add_section()
    local terminal=wells.circuit_endpoint(f.record)
    driver.get_wire_connector(defines.wire_connector_id.circuit_red,true).connect_to(terminal.get_wire_connector(defines.wire_connector_id.circuit_red,true))
    check("cultivation-native-fixture-ready",f.entity.get_recipe().name==prefix.."cultivation" and not geothermal.contained(f.record,tick))
    f.work=work(f.entity)
    return f
end
function model.step(f,tick,check)
    if f.complete then return end
    if not f.entity.valid then
        check("cultivation-vessel-survives-authored-scene",false,{elapsed=tick-f.start})
        f.complete=true;return
    end
    local elapsed=tick-f.start
    wells.step(f.record,tick)
    if elapsed==120 then
        check("cultivation-native-craft-progress",work(f.entity)>f.work)
        action(f,"shutdown",tick);f.work=work(f.entity)
    elseif elapsed==240 then
        check("cultivation-gui-shutdown-stops-craft",work(f.entity)==f.work and f.entity.disabled_by_script)
        action(f,"start",tick)
    elseif elapsed==360 then
        check("cultivation-gui-start-resumes-craft",work(f.entity)>f.work)
        f.record.circuit.input_enabled=true;wells.step(f.record,tick);f.work=work(f.entity)
    elseif elapsed==540 then
        check("cultivation-circuit-disable-stops-craft",work(f.entity)==f.work and f.entity.disabled_by_script)
        f.signals.set_slot(1,{value={type="virtual",name="signal-E",quality="normal",comparator="="},min=1})
    elseif elapsed==720 then
        check("cultivation-circuit-enable-resumes-craft",work(f.entity)>f.work and not f.entity.disabled_by_script)
        f.record.circuit.input_enabled=false
        f.colony=assert(bloom.release(f.entity.surface,{x=740,y=-328},f.entity.force,tick,24e6))
        scheduler.deadline_remove(bloom.state().queue,f.colony.id)
        f.encased=encase(f,tick);action(f,"start",tick);f.work=work(f.entity)
        check("cultivation-start-preserves-cocoon-ownership",f.entity.disabled_by_script and not f.entity.minable_flag)
    elseif elapsed==840 then
        check("cultivation-encased-native-craft-stopped",work(f.entity)==f.work)
        action(f,"shutdown",tick)
        f.encased.cocoon.die(game.forces.player)
        check("cultivation-rescue-keeps-current-shutdown",f.entity.disabled_by_script)
    elseif elapsed==960 then
        check("cultivation-shutdown-rescue-no-native-work",work(f.entity)==f.work and f.entity.disabled_by_script and f.entity.minable_flag)
        action(f,"start",tick)
    elseif elapsed==1080 then
        check("cultivation-rescue-explicit-start-resumes-craft",work(f.entity)>f.work and not f.entity.disabled_by_script)
        f.colonies=table_size(bloom.state().colonies)
        action(f,"cultivation-bypass",tick,true);f.work=work(f.entity)
    elseif elapsed==1140 then
        check("cultivation-bypass-latches-trip",f.record.cultivation_tripped and not f.record.cultivation_bypass and f.entity.disabled_by_script
            and table_size(bloom.state().colonies)==f.colonies+1)
        check("cultivation-native-teleport",f.entity.teleport({752,-330},nil,true))
        f.record=assert(geothermal.geology.state().installations[f.entity.unit_number])
        scheduler.deadline_remove(geothermal.geology.state().queue,f.record.id)
        check("cultivation-teleport-preserves-breach-trip",f.record.cultivation_tripped and not f.record.enabled and f.entity.disabled_by_script)
        f.encased=encase(f,tick)
    elseif elapsed==1200 then
        f.encased.cocoon.die(game.forces.player)
        check("cultivation-rescue-preserves-preexisting-trip",f.entity.disabled_by_script)
        f.record.circuit.input_enabled=true
    elseif elapsed==1320 then
        local signal=wells.circuit_endpoint(f.record).get_signal({type="virtual",name="signal-E"},defines.wire_connector_id.circuit_red,defines.wire_connector_id.circuit_green)
        check("cultivation-circuit-cannot-clear-breach-trip",signal>0 and f.record.enabled and f.record.cultivation_tripped
            and f.entity.disabled_by_script and work(f.entity)==f.work,{enable_signal=signal})
        f.record.circuit.input_enabled=false;action(f,"reset-cultivation",tick)
    elseif elapsed==1500 then
        check("cultivation-explicit-restart-after-breach",not f.record.cultivation_tripped and work(f.entity)>f.work and not f.entity.disabled_by_script
            and table_size(bloom.state().colonies)==f.colonies+1)
        action(f,"shutdown",tick);f.entity.set_recipe(nil);action(f,"start",tick)
    elseif elapsed==1560 then
        check("cultivation-powered-missing-recipe-visible",f.entity.status==defines.entity_status.no_recipe
            and f.record.state=="operating" and presentation.status(f.record)=="choose-recipe")
        action(f,"shutdown",tick);f.complete=true
    end
end
return model
