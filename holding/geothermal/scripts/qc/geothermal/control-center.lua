-- Native UI/model contracts. Physical mouse interaction and layout are separate.
local geothermal=require("scripts/control/geothermal")
local operations=require("scripts/control/geothermal-operations")
local presentation=require("scripts/control/geothermal-presentation")
local visual=require("scripts/control/geothermal-visualization")
local gui=require("scripts/control/geothermal-gui")
local scheduler=require("lib/runtime-scheduler")
local mod_gui=require("__core__/lualib/mod-gui")
local prefix="ei-geothermal-"

return function(f,tick,check)
    local player=game.get_player(1);local state=geothermal.geology.state()
    local function find(root,action)
        if root.tags and root.tags.action==action then return root end
        for _,child in pairs(root.children) do local found=find(child,action);if found then return found end end
    end
    gui.on_player_event{player_index=player.index,tick=tick}
    local flow=mod_gui.get_button_flow(player);local launcher=flow["ei-geothermal-button"]
    check("launcher-in-native-top-left-flow",launcher and launcher.type=="sprite-button"
        and launcher.sprite=="item-group/ei-geothermal" and launcher.parent==flow)
    gui.sync_launcher(player)
    check("launcher-reconciliation-keeps-single-button",flow["ei-geothermal-button"]==launcher)
    local click=script.get_event_handler(defines.events.on_gui_click)
    click{element=launcher,player_index=player.index,tick=tick}
    local center=player.gui.screen["ei-geothermal-dashboard"]
    check("launcher-dispatch-opens-control-center",center and state.viewers[player.index].mode=="center")
    local toggle=assert(find(center,"toggle-launcher"))
    check("launcher-toggle-default-on",toggle.toggled and state.ui[player.index].launcher)
    click{element=toggle,player_index=player.index,tick=tick}
    check("launcher-hide-keeps-center-open",not flow["ei-geothermal-button"] and not toggle.toggled
        and center.valid and player.opened==center and state.ui[player.index].launcher==false)
    gui.on_player_event{player_index=player.index,tick=tick}
    check("launcher-hidden-survives-player-reconciliation",not flow["ei-geothermal-button"])
    gui.close(player);player.opened=nil;player.selected=nil
    gui.on_toggle{player_index=player.index,tick=tick}
    center=player.gui.screen["ei-geothermal-dashboard"]
    check("launcher-hidden-key-binding-reopens-center",center and state.viewers[player.index].mode=="center")
    toggle=assert(find(center,"toggle-launcher"))
    click{element=toggle,player_index=player.index,tick=tick}
    check("launcher-restored-from-open-center",flow["ei-geothermal-button"]~=nil and toggle.toggled and center.valid)
    gui.close(player)
    local surface=f.surface;local entities={}
    surface.request_to_generate_chunks({560,96},2);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{area={{520,40},{640,140}}}) do entity.destroy{raise_destroy=true} end
    local function create(name,x,y)
        local entity=assert(surface.create_entity{name=prefix..name,position={x,y},force=player.force,raise_built=true})
        entities[#entities+1]=entity;operations.register(entity)
        local record=state.installations[entity.unit_number]
        if record then scheduler.deadline_remove(state.queue,record.id) end
        return entity,record
    end
    local _,producer=create("production-wellhead",552,96)
    local _,receiver=create("reinjection-wellhead",600,96)
    local native=create("exchanger",552,120)
    native.set_recipe(prefix.."brine-to-steam");native.crafting_progress=0.25
    for index=1,native.fluids_count do local filter=native.get_fluid_filter(index)
        if filter then native.set_fluid(index,{name=filter.name,amount=7,temperature=filter.name==prefix.."hot-brine" and 300 or 25}) end
    end
    local function native_snapshot()
        local fluids={};for index=1,native.fluids_count do fluids[index]=native.get_fluid(index) or false end
        return helpers.table_to_json{recipe=native.get_recipe().name,progress=native.crafting_progress,finished=native.products_finished,
            fluids=fluids,disabled=native.disabled_by_script,minable=native.minable_flag}
    end
    local native_before=native_snapshot();operations.register(native)
    check("center-native-adoption-does-not-create-well",operations.entry(native.unit_number)~=nil and state.installations[native.unit_number]==nil)
    local group=assert(operations.edit_group(player.force.index,nil,"試験区画 α",{[producer.id]=true,[receiver.id]=true}))
    local overlap=assert(operations.edit_group(player.force.index,nil,"Second group",{[producer.id]=true}))
    check("center-overlap-keeps-unique-identity",#operations.ids(player.force.index,{group=group.id})==2 and #operations.ids(player.force.index,{group=overlap.id})==1)
    local long=assert(operations.edit_group(player.force.index,nil,string.rep("熱",81)))
    check("center-unicode-name-keeps-whole-characters",long.name==string.rep("熱",80))
    local function finish(batch)
        for _=1,32 do if batch.completed==batch.total then break end;operations.tick(tick) end
        check("center-batch-completes-"..batch.id,batch.completed==batch.total)
    end
    producer.enabled=true;producer.request=1;producer.permitted=1.5
    local stop=operations.submit(player,{producer.id,producer.id},"stop",nil,tick)
    local rate=operations.submit(player,{producer.id},"request",0.75,tick)
    finish(stop);finish(rate)
    check("center-rate-does-not-supersede-stop",not producer.enabled and producer.request==0.75 and stop.total==1 and stop.applied==1)
    local old=operations.submit(player,{producer.id},"request",0.25,tick)
    local latest=operations.submit(player,{producer.id},"request",0.9,tick)
    finish(old);finish(latest)
    check("center-latest-extraction-intent-wins",producer.request==0.9 and old.results.superseded==1)
    local older_running=operations.submit(player,{producer.id},"start",nil,tick)
    local newer_running=operations.submit(player,{producer.id},"stop",nil,tick)
    finish(older_running);finish(newer_running)
    check("center-latest-running-intent-wins",older_running.results.superseded==1 and older_running.applied==0
        and newer_running.results["already-satisfied"]==1 and not producer.enabled)
    producer.request=1.5
    local start=operations.submit(player,{producer.id},"start",nil,tick);finish(start)
    check("center-start-cannot-resume-retained-overdrive",not producer.enabled and start.results["individual-recovery"]==1)
    producer.circuit.input_enabled=true;producer.request=1
    local skip=operations.submit(player,{producer.id,native.unit_number},"request",0.5,tick);finish(skip)
    check("center-skips-circuit-and-native-owners",producer.request==1 and skip.results["circuit-owned"]==1 and skip.results["native-only"]==1)
    check("center-admission-and-command-preserve-native-custody",native_snapshot()==native_before)
    producer.circuit.input_enabled=false
    local bore=state.bores[producer.bore_id];bore.capped=true
    start=operations.submit(player,{producer.id},"start",nil,tick);finish(start)
    check("center-start-never-uncaps",bore.capped and not producer.enabled)
    bore.capped=false
    for _=1,14 do local batch=operations.submit(player,{producer.id},"request",0.5,tick);finish(batch) end
    local receipts=0;for _,batch in pairs(operations.state().batches) do if batch.force_index==player.force.index and batch.completed==batch.total then receipts=receipts+1 end end
    check("center-receipts-bounded-after-completion",receipts==10,receipts)
    local pending_batch=operations.submit(player,{producer.id},"request",0.5,tick)
    local existing=operations.state();local entries=existing.entries
    existing.version=1;existing.completed_receipts=nil
    operations.initialize(tick)
    check("center-receipt-schema-preserves-pending-command",existing.version==2 and existing.entries==entries
        and existing.batches[pending_batch.id]==pending_batch and pending_batch.completed==0
        and #existing.completed_receipts[player.force.index]==10)
    finish(pending_batch)
    check("center-receipt-schema-remains-bounded",#existing.completed_receipts[player.force.index]==10)

    local field=assert(geothermal.geology.candidate(surface,1,0,true))
    field.position={x=576,y=96};field.radius=128;field.last_tick=tick;field.reserve=field.reserve_capacity/2
    local previous=state.fields[field.id];state.fields[field.id]=field
    local knowledge=geothermal.geology.knowledge(player.force.index);local prior_knowledge=knowledge.fields
    knowledge.fields={[field.id]={confirmed=true,surveyed=tick}}
    local technology=player.force.technologies[prefix.."reservoir-tomography"];local prior_tech=technology.researched;technology.researched=true
    producer.field_id=field.id;receiver.field_id=field.id;field.wells={[producer.id]=true,[receiver.id]=true}
    local before=helpers.table_to_json(field)
    local preview=presentation.field(player.force,field,tick+600)
    preview.position.x=-999;preview.faults[1].x=-999
    local assessment=visual.assess(player,producer.entity.position,prefix.."production-wellhead",tick)
    check("planner-48-tile-pair",assessment.distance==48 and assessment.multiplier==1,{distance=assessment.distance,field=assessment.field and assessment.field.id,surface=player.surface.name})
    for _,distance in ipairs{23.99,24,48,128,128.01} do
        local sample=visual.assess(player,{x=receiver.entity.position.x-distance,y=receiver.entity.position.y},prefix.."production-wellhead",tick)
        check("planner-spacing-boundary-"..distance,distance>128 and not sample.distance or distance<=128 and sample.distance and math.abs(sample.distance-distance)<0.001
            and sample.multiplier==(distance<=24 and 0.5 or 1),{distance=sample.distance,field=sample.field and sample.field.id})
    end
    local skid=create("service-skid",560,64)
    check("planner-service-exactly-16",visual.assess(player,{x=skid.position.x+16,y=skid.position.y},prefix.."production-wellhead",tick).service==1)
    check("planner-service-beyond-16",visual.assess(player,{x=skid.position.x+16.01,y=skid.position.y},prefix.."production-wellhead",tick).service==0)
    check("planner-snapshot-does-not-mutate-geology",helpers.table_to_json(field)==before)
    operations.summary(player.force.index,"qc-overlap",{producer.id,receiver.id},tick,player.index)
    for _=1,4 do operations.tick(tick) end
    local summary=operations.summary(player.force.index,"qc-overlap",{producer.id,receiver.id},tick,player.index)
    check("center-summary-counts-shared-field-once",summary and summary.sustainable==field.sustainable and summary.capacity==field.reserve_capacity)
    local sample_key=operations.state().viewer_summary[player.index]
    gui.close(player)
    check("center-close-retires-summary-interest",not operations.state().summaries[sample_key])
    local pending={};for index=1,128 do pending[index]=producer.id end
    operations.summary(player.force.index,"qc-pending",pending,tick,player.index)
    local epoch=operations.state().summary_epoch;operations.remove(4294967295)
    check("center-unrelated-removal-preserves-pending-summary",operations.state().summary_epoch==epoch)
    sample_key=operations.state().viewer_summary[player.index]
    gui.close(player);operations.tick(tick)
    check("center-close-cancels-unfinished-sample",not operations.state().summaries[sample_key])
    operations.summary(player.force.index,"qc-shared",pending,tick,player.index)
    operations.summary(player.force.index,"qc-shared",pending,tick,987654)
    gui.close(player)
    for _=1,8 do operations.tick(tick) end
    local shared=operations.state().summaries[operations.state().viewer_summary[987654]]
    check("center-second-viewer-keeps-sample",shared and not shared.pending and shared.watchers[987654])
    operations.release_summary(987654)
    operations.summary(player.force.index,"qc-distinct",{producer.id},tick,player.index)
    operations.summary(player.force.index,"qc-distinct",{producer.id,receiver.id},tick,987654)
    check("center-different-rosters-never-share-summary",operations.state().viewer_summary[player.index]~=operations.state().viewer_summary[987654])
    for _=1,4 do operations.tick(tick) end
    check("center-distinct-roster-counts",operations.state().summaries[operations.state().viewer_summary[player.index]].value.count==1
        and operations.state().summaries[operations.state().viewer_summary[987654]].value.count==2)
    operations.release_summary(987654);gui.close(player)
    operations.edit_group(player.force.index,group.id,nil,nil,true)
    check("center-delete-group-preserves-machine-and-overlap",producer.entity.valid and operations.group(player.force.index,overlap.id).members[producer.id])
    gui.dashboard(player,tick)
    local user=state.ui[player.index].center
    user.filter.group=group.id;user.filter.surface=4294967295;user.group_target=group.id
    gui.dashboard(player,tick)
    check("center-refresh-normalizes-deleted-filter-ids",not user.filter.group and not user.filter.surface and not user.group_target)
    check("center-native-stalled-machine-in-problem-filter",(function()
        for _,id in ipairs(operations.ids(player.force.index,{problem=true})) do if id==native.unit_number then return true end end
        return false
    end)())
    gui.close(player)
    operations.summary(player.force.index,"qc-native-only",{native.unit_number},tick,player.index)
    for _=1,4 do operations.tick(tick) end
    local native_summary=operations.summary(player.force.index,"qc-native-only",{native.unit_number},tick,player.index)
    check("center-native-only-no-invented-condition",native_summary and native_summary.instrumented==0 and native_summary.count==1)
    gui.close(player)
    local vessel,cultivation=create("cultivation-vessel",620,64)
    vessel.set_recipe(nil);geothermal.wells.step(cultivation,tick)
    local caption,working=operations.status(operations.entry(vessel.unit_number))
    check("center-cultivation-native-shortage-after-runtime-update",cultivation.state=="operating" and not working
        and presentation.status(cultivation)=="native-power-shortage",caption)
    visual.open(player,tick)
    local personal=state.visualization.players[player.index]
    local old_options=player.gui.screen["ei-geothermal-overlay-options"]
    personal.sample={surface=4294967295,position={x=0,y=0}};personal.surface=4294967295;personal.held=nil;personal.pinned=nil
    visual.on_position{player_index=player.index,tick=tick}
    check("planner-surface-change-clears-unpinned-sample",not personal.sample)
    check("planner-surface-change-rebuilds-visible-assessment",not old_options.valid and player.gui.screen["ei-geothermal-overlay-options"]~=nil)
    player.gui.screen["ei-geothermal-overlay-options"].destroy();player.opened=nil
    gui.open(player,producer,tick,true)
    local old_console=player.gui.screen["ei-geothermal-console"]
    state.ui_version=nil;geothermal.initialize(tick,false)
    check("legacy-console-schema-upgrade-retires-stale-elements",not old_console.valid and not state.viewers[player.index]
        and state.ui_version==2 and operations.group(player.force.index,overlap.id).members[producer.id])
    for _,entity in ipairs(entities) do if entity.valid then entity.destroy{raise_destroy=true} end end
    check("center-destruction-removes-membership",not operations.group(player.force.index,overlap.id).members[producer.id])
    operations.edit_group(player.force.index,overlap.id,nil,nil,true);operations.edit_group(player.force.index,long.id,nil,nil,true)
    state.fields[field.id]=previous;knowledge.fields=prior_knowledge;technology.researched=prior_tech
end
