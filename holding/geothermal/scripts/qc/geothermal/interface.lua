-- Programmatic native GUI/lifecycle evidence. A stale tag snapshot represents
-- a delayed view; actual two-client synchronization is a separate acceptance row.
local gui=require("scripts/control/geothermal-gui")
local geothermal=require("scripts/control/geothermal")
local geology=geothermal.geology
local wells=geothermal.wells
local center_fixture=require("scripts/control/qc-geothermal-control-center")
local prefix="ei-geothermal-"

return function(f,tick,check)
    local first=game.get_player(1)
    local state=geology.state();local record=f.rigs[4].record;local bore=f.rigs[4].bore
    local function workers(stage)
        for _,entry in ipairs(f.rigs) do
            assert(entry.record.entity.valid and entry.record.worker.valid,
                "Navigation changed independent drilling custody at "..stage..", rig tier "..entry.rig.tier)
        end
    end
    workers("begin")
    local technology=first.force.technologies[prefix.."abyssal-tomography"];local researched=technology.researched
    technology.researched=true
    gui.open(first,record,tick,true)
    local a=first.gui.screen["ei-geothermal-console"]
    check("native-gui-opens-console",a and a.valid,{entity_valid=record.entity.valid,
        entity_force=record.entity.valid and record.entity.force.name,player_force=first.force.name})
    if not a then return end
    local function find(root,action)
        if root.tags and root.tags.action==action then return root end
        for _,child in pairs(root.children) do local found=find(child,action);if found then return found end end
    end
    local function enter_native(installation,label)
        gui.open(first,installation,tick,true)
        gui.on_action{element=find(first.gui.screen["ei-geothermal-console"],"native"),player_index=first.index,tick=tick}
        check("native-machine-before-"..label,first.opened==installation.entity
            and state.viewers[first.index] and state.viewers[first.index].mode=="native")
    end
    local review=find(a,"review");gui.on_action{element=review,player_index=first.index,tick=tick}
    local old_review=table.deepcopy(state.viewers[first.index].review)
    local old_target=bore.target
    local target=find(a,"target");target.text="12600"
    gui.on_action{element=target,player_index=first.index,tick=tick}
    check("native-gui-target-draft-does-not-commit",bore.target==old_target)
    gui.refresh(first,record,tick+1)
    check("native-gui-refresh-preserves-draft",target.text=="12600")
    gui.on_action{element=find(a,"apply-target"),player_index=first.index,tick=tick}
    check("native-gui-target-apply",bore.target==12600)
    state.viewers[first.index].review=old_review
    gui.on_action{element=find(a,"arm"),player_index=first.index,tick=tick}
    check("native-gui-stale-target-cannot-arm",not bore.bypass)
    gui.on_action{element=review,player_index=first.index,tick=tick}
    gui.on_action{element=find(a,"arm"),player_index=first.index,tick=tick}
    check("native-gui-current-target-can-arm",bore.bypass)
    bore.target=200;bore.bypass=false;technology.researched=researched
    gui.close(first)
    check("native-gui-close-removes-viewer",not state.viewers[first.index])

    local known=geology.knowledge(first.force.index)
    for index=1,25 do
        local field=table.deepcopy(f.commission_field);field.id="qc-ui-"..index;field.wells={}
        state.fields[field.id]=field;known.fields[field.id]={surveyed=tick,confirmed=index%2==0}
    end
    gui.dashboard(first,tick,1,"qc-ui-2")
    local view=state.viewers[first.index]
    check("native-dashboard-page-bounded",view.mode=="center" and #view.fields==20)
    gui.refresh_dashboard(first,view,tick)
    check("native-dashboard-layer-report",view.elements.diagram.layers[5].valid)
    gui.dashboard(first,tick,2)
    check("native-dashboard-second-page",state.viewers[first.index].page==2 and #state.viewers[first.index].fields<=20)
    gui.close(first)
    for index=1,25 do state.fields["qc-ui-"..index]=nil;known.fields["qc-ui-"..index]=nil end

    local source=f.rigs[2].record;local original=state.bores[source.bore_id]
    local original_direction=source.entity.direction
    local worker_id=source.worker.unit_number
    local progress=source.worker.crafting_progress
    check("native-rig-player-rotation",source.entity.rotate{by_player=first})
    check("native-rig-worker-rotates-immediately",source.worker.direction==source.entity.direction
        and source.worker.unit_number==worker_id and source.worker.crafting_progress==progress)
    source.entity.direction=original_direction
    wells.update_orientation(source)
    check("native-rig-scripted-rotation-reconciles",source.worker.direction==original_direction)
    original.bypass=true;source.override=true;source.permitted=1.5
    local original_fluid=source.entity.get_fluid(1)
    source.entity.set_fluid(1,{name="ei-drill-fluid",amount=100})
    local clone=assert(source.entity.clone{position={x=500,y=16}})
    local cloned=assert(state.installations[clone.unit_number]);local new_bore=state.bores[cloned.bore_id]
    check("native-clone-new-bore-zero-depth",new_bore.id~=original.id and new_bore.depth==0)
    check("native-clone-no-dangerous-authorization",not new_bore.bypass and not cloned.override and cloned.permitted==1)
    check("native-clone-no-fluid-duplication",not clone.get_fluid(1))
    geothermal.on_settings_pasted{source=source.entity,destination=clone,tick=tick}
    check("programmatic-settings-paste-safe-limits",not new_bore.bypass and not cloned.override and cloned.permitted==1)
    local inventory=game.create_inventory(1);inventory[1].set_stack{name="blueprint"}
    inventory[1].create_blueprint{surface=source.entity.surface,force=source.entity.force,area=source.entity.bounding_box}
    local entities=inventory[1].get_blueprint_entities() or {};local public,helper=0,false
    for _,entry in ipairs(entities) do
        if entry.name==source.entity.name then public=public+1 end
        if entry.name:find("worker",1,true) or entry.name==prefix.."bore-site" then helper=true end
        check("native-blueprint-no-bore-payload-"..entry.entity_number,not entry.tags or not entry.tags.geothermal)
    end
    check("native-blueprint-only-placing-rig",public==1 and not helper)
    inventory.destroy()
    original.bypass=false;source.override=false;source.permitted=1
    if original_fluid then source.entity.set_fluid(1,original_fluid) else source.entity.clear_fluid(1) end
    clone.destroy{raise_destroy=true}
    check("native-clone-removal-retains-new-site",state.bores[new_bore.id]==new_bore and not state.installations[cloned.id])

    local containment=first.force.technologies[prefix.."subcrustal-containment"]
    local prior=containment.researched;containment.researched=true
    -- This is a GUI fixture; do not depend on an unrelated open's chunk requests.
    f.surface.request_to_generate_chunks({460,144},1);f.surface.force_generate_chunk_requests()
    local ground={};for x=452,468 do for y=136,152 do ground[#ground+1]={name="refined-concrete",position={x,y}} end end
    f.surface.set_tiles(ground)
    local colony=assert(geothermal.bloom.release(f.surface,{x=460,y=144},first.force,tick,24e6))
    gui.colony_report(first,{x=460,y=144},f.surface,tick)
    local colony_view=state.viewers[first.index]
    check("native-colony-report-root-identity",colony_view and colony_view.colony==colony.id and #first.gui.screen["ei-geothermal-dashboard"].roots.children==1)
    gui.close(first);containment.researched=prior
    for id in pairs(colony.roots) do local member=storage.ei.mantle_bloom.members[id];if member and member.entity.valid then member.entity.die(game.forces.neutral) end end
    center_fixture(f,tick,check)
    workers("control-center")

    -- Exercise native opened events for every console-owning body. Click delivery
    -- is programmatic; window identity and all open/close events are engine-owned.
    local console_only={['sterile-barrier']=true,['production-wellhead']=true,['reinjection-wellhead']=true,
        ['sealed-loop-head']=true,['relief-stack']=true,['vent-collector']=true,['containment-pylon']=true}
    f.surface.request_to_generate_chunks({1160,1100},3);f.surface.force_generate_chunk_requests()
    for index,kind in ipairs{"survey-station","boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig",
        "production-wellhead","reinjection-wellhead","sealed-loop-head","heat-export-head","service-skid",
        "relief-stack","vent-collector","containment-pylon","sterile-barrier","quench-assembly","cultivation-vessel"} do
        local entity=assert(f.surface.create_entity{name=prefix..kind,position={x=1040+index*12,y=1100},force=first.force,raise_built=true})
        local installation=assert(wells.from_entity(entity))
        first.teleport(entity.position,entity.surface)
        gui.open(first,installation,tick,true)
        local root=first.gui.screen["ei-geothermal-console"]
        local disabled=entity.disabled_by_script
        if console_only[kind] then
            check("native-machine-console-only-button-disabled-"..kind,not find(root,"native").enabled)
            gui.on_action{element=find(root,"native"),player_index=first.index,tick=tick}
            check("native-machine-console-only-keeps-console-"..kind,root.valid and first.opened==root)
        else
        gui.on_action{element=find(root,"native"),player_index=first.index,tick=tick}
        local native=first.gui.relative["ei-geothermal-console"]
        check("native-machine-handoff-"..kind,first.opened==entity and native and find(native,"return-console")~=nil,
            {opened_type=first.opened_gui_type,mode=state.viewers[first.index] and state.viewers[first.index].mode,
                reachable=first.can_reach_entity(entity),operable=entity.operable,
                opened_is_console=first.opened==first.gui.screen["ei-geothermal-console"],
                entity_type=defines.gui_type.entity,custom_type=defines.gui_type.custom,none_type=defines.gui_type.none})
        check("native-machine-preserves-operation-"..kind,entity.disabled_by_script==disabled)
        if entity.type=="assembling-machine" then
            local picker=first.gui.relative["ei-geothermal-console-recipe"]
            check("native-machine-recipe-picker-return-"..kind,picker and find(picker,"return-console")~=nil
                and picker.anchor.gui==defines.relative_gui_type.assembling_machine_select_recipe_gui)
        end
        if native then
            gui.tick(tick+60)
            check("native-machine-return-survives-refresh-"..kind,native.valid and first.opened==entity)
            gui.on_action{element=find(native,"return-console"),player_index=first.index,tick=tick}
            check("native-machine-back-button-"..kind,first.gui.screen["ei-geothermal-console"]~=nil
                and state.viewers[first.index].installation==installation.id)
        end
        gui.open(first,installation,tick,true)
        gui.on_action{element=find(first.gui.screen["ei-geothermal-console"],"native"),player_index=first.index,tick=tick}
        gui.on_toggle{player_index=first.index,tick=tick}
        check("native-machine-keybinding-"..kind,state.viewers[first.index] and state.viewers[first.index].installation==installation.id
            and state.viewers[first.index].mode~="native")
        gui.open(first,installation,tick,true)
        gui.on_action{element=find(first.gui.screen["ei-geothermal-console"],"native"),player_index=first.index,tick=tick}
        first.opened=nil
        -- Simulate a saved latch from the old implementation; it must be inert.
        state.ui[first.index].native_return=installation.id
        first.opened=entity
        check("native-machine-close-reopen-"..kind,state.viewers[first.index] and state.viewers[first.index].installation==installation.id
            and state.viewers[first.index].mode~="native" and not state.ui[first.index].native_return)

        if kind=="boring-rig" then
            first.teleport({x=entity.position.x+128,y=entity.position.y},entity.surface)
            gui.open(first,installation,tick,true)
            check("native-machine-rejection-precondition",entity.operable and not first.can_reach_entity(entity))
            gui.on_action{element=find(first.gui.screen["ei-geothermal-console"],"native"),player_index=first.index,tick=tick}
            local fallback=first.gui.screen["ei-geothermal-console"]
            check("native-machine-setter-rejection-restores-console",fallback and first.opened==fallback
                and state.viewers[first.index].mode~="native" and entity.disabled_by_script==disabled)
            first.teleport(entity.position,entity.surface)
            gui.on_action{element=find(fallback,"native"),player_index=first.index,tick=tick}
            check("native-machine-reachable-after-rejection",first.opened==entity and state.viewers[first.index].mode=="native")
            first.gui.relative["ei-geothermal-console"].destroy()
            first.gui.relative["ei-geothermal-console-recipe"].destroy()
            gui.tick(tick+60)
            check("native-machine-repairs-missing-return-strips",first.opened==entity
                and first.gui.relative["ei-geothermal-console"] and first.gui.relative["ei-geothermal-console-recipe"])
            entity.force=game.forces.neutral;gui.tick(tick+120)
            check("native-machine-target-force-change-closes",not state.viewers[first.index] and not first.gui.relative["ei-geothermal-console"])
            entity.force=first.force
            enter_native(installation,"unrelated-window")
            local chest=assert(f.surface.create_entity{name="wooden-chest",position={entity.position.x+5,entity.position.y},force=first.force})
            first.opened=chest
            check("native-machine-unrelated-window-closes",not state.viewers[first.index] and not first.gui.screen["ei-geothermal-console"]
                and not first.gui.relative["ei-geothermal-console"] and not first.gui.relative["ei-geothermal-console-recipe"])
            first.opened=nil;chest.destroy()
            gui.open(first,installation,tick,true)
            check("native-machine-reopens-after-unrelated-window",state.viewers[first.index].installation==installation.id)
            enter_native(installation,"disconnect-handler")
            gui.on_player_lifecycle{name=defines.events.on_player_left_game,player_index=first.index,tick=tick}
            check("native-machine-disconnect-handler-closes",not state.viewers[first.index] and not first.gui.screen["ei-geothermal-console"]
                and not first.gui.relative["ei-geothermal-console"] and not first.gui.relative["ei-geothermal-console-recipe"])
            enter_native(installation,"player-force-change")
            local other=game.create_force("geothermal-navigation-other")
            local force=first.force;first.force=other
            check("native-machine-player-force-change-closes",not state.viewers[first.index]
                and not first.gui.relative["ei-geothermal-console"] and not first.gui.relative["ei-geothermal-console-recipe"])
            first.force=force
            gui.open(first,installation,tick,true)
            check("native-machine-reopens-after-player-lifecycle",state.viewers[first.index].installation==installation.id)
        elseif kind=="cultivation-vessel" then
            gui.open(first,installation,tick,true)
            gui.on_action{element=find(first.gui.screen["ei-geothermal-console"],"native"),player_index=first.index,tick=tick}
            entity.set_recipe(prefix.."cultivation");gui.tick(tick+60)
            check("native-machine-cultivation-recipe-selected",entity.get_recipe().name==prefix.."cultivation" and first.opened==entity)
            entity.set_recipe(nil);gui.tick(tick+120)
            check("native-machine-cultivation-recipe-cleared",entity.get_recipe()==nil and first.gui.relative["ei-geothermal-console-recipe"])
            entity.set_recipe(prefix.."cultivation")
            gui.on_action{element=find(first.gui.relative["ei-geothermal-console"],"return-console"),player_index=first.index,tick=tick}
            check("native-machine-cultivation-back-retains-recipe",first.gui.screen["ei-geothermal-console"]
                and entity.get_recipe().name==prefix.."cultivation" and entity.disabled_by_script==disabled)
        end
        end
        gui.open(first,installation,tick,true)
        root=first.gui.screen["ei-geothermal-console"]
        entity.operable=false
        gui.on_action{element=find(root,"native"),player_index=first.index,tick=tick}
        check("native-machine-unavailable-retains-console-"..kind,root.valid and first.opened==root and not entity.operable)
        entity.operable=true
        if kind=="heat-export-head" then
            gui.on_action{element=find(root,"native"),player_index=first.index,tick=tick}
            entity.destroy{raise_destroy=true};gui.tick(tick+60)
            check("native-machine-destruction-closes",not state.viewers[first.index] and not first.gui.relative["ei-geothermal-console"])
        end
        gui.close(first);first.opened=nil;if entity.valid then entity.destroy{raise_destroy=true} end
        workers(kind)
    end
end
