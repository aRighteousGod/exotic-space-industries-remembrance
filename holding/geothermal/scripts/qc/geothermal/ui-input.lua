-- Private native-input observer. Production GUI handlers receive genuine events;
-- this fixture never calls them to manufacture mouse/keyboard acceptance.
local spec=require("__esir-qc-native-tests__.fixture-config")
local geothermal=require("scripts/control/geothermal")
local gui=require("scripts/control/geothermal-gui")
local operations=require("scripts/control/geothermal-operations")
local action_depth=0
local function observe(event,tag,before,context)
    local f=storage.ei and storage.ei.geothermal_ui_capture
    if not f or not spec.parameters.interactive or f.complete then return end
    f.input=f.input or {events={},flags={}}
    local input=f.input
    local bore=geothermal.geology.state().bores[f.rig.bore_id]
    local player=game.get_player(event.player_index)
    local viewer=geothermal.geology.state().viewers[event.player_index]
    input.events[#input.events+1]={event=event.name,input_name=event.input_name,action=tag and tag.action,tick=event.tick,target=bore.target,nested=context.nested}
    local action=tag and tag.action
    if event.input_name=="ei-geothermal-console" and input.flags.reopened then
        assert(context.mode=="native" and context.opened_is_native_target,"Shortcut witness must begin in the native machine window")
        assert(viewer and viewer.installation==input.closed_installation and viewer.mode~="native","Shortcut did not return to reopened installation")
        input.flags.shortcut=true
    elseif event.name==defines.events.on_gui_closed and not context.nested and context.installation and input.flags.recipe_back then
        input.pending_close=context.installation
    elseif event.name==defines.events.on_gui_opened and not context.nested and input.flags.closed and event.entity
        and event.entity.unit_number==input.closed_installation then
        assert(viewer and viewer.installation==input.closed_installation,"Physical reopening lost the console")
        input.flags.reopened=true
    elseif event.name==defines.events.on_gui_click and action=="native" then
        local record=geothermal.geology.state().installations[tag.installation]
        assert(player.opened==record.entity and viewer and viewer.mode=="native","Physical Machine action failed")
        input.flags.machine=true
        if record==f.vessel then
            input.recipe_watch=true
            local recipe=record.entity.get_recipe();input.recipe_before=recipe and recipe.name or false
        end
    elseif event.name==defines.events.on_gui_click and action=="return-console" then
        assert(viewer and viewer.installation==tag.installation and viewer.mode~="native","Physical Back action failed")
        input.flags.back=true
        if input.flags.recipe and tag.installation==f.vessel.id then input.flags.recipe_back=true end
    elseif event.name==defines.events.on_gui_text_changed and action=="target" then
        assert(bore.target==before,"Draft unexpectedly committed")
        input.flags.draft=true
    elseif event.name==defines.events.on_gui_confirmed and action=="target" then
        assert(bore.target==2700,"Enter did not apply expected target")
        input.flags.enter=true
    elseif event.name==defines.events.on_gui_click and action=="apply-target" then
        assert(bore.target==2900 and not bore.bypass,"Apply did not commit and clear bypass")
        input.flags.apply=true
    elseif event.name==defines.events.on_gui_click and action=="cancel-review" then input.flags.review=true
    elseif event.name==defines.events.on_gui_click and action=="create-group" then
        for _,group in pairs(operations.state().groups) do
            if group.name=="Field operations" and next(group.members) then input.flags.group=true end
        end
    elseif event.name==defines.events.on_gui_click and action=="apply-batch" then
        local user=geothermal.geology.state().ui[event.player_index].center
        if user.batch then input.batch=user.batch end
    elseif event.name==defines.events.on_gui_checked_state_changed and tag and tag.visual then input.flags.overlay=true
    elseif event.name==defines.events.on_player_selected_area and event.item=="ei-geothermal-planning-tool" then
        local p=geothermal.geology.state().visualization.players[event.player_index]
        input.flags.planning=p and p.sample~=nil
    end
    helpers.write_file("geothermal-ui-input-events.json",helpers.table_to_json(input),false)
end
for _,id in ipairs{defines.events.on_gui_click,defines.events.on_gui_text_changed,defines.events.on_gui_confirmed,
    defines.events.on_gui_checked_state_changed,defines.events.on_gui_selection_state_changed,defines.events.on_player_selected_area,
    defines.events.on_gui_opened,defines.events.on_gui_closed,"ei-geothermal-console"} do
    local previous=script.get_event_handler(id)
    script.on_event(id,function(event)
        local f=storage.ei and storage.ei.geothermal_ui_capture
        local tag=event.element and event.element.valid and event.element.tags or nil
        local bore=f and geothermal.geology.state().bores[f.rig.bore_id]
        local before=bore and bore.target
        local viewer=geothermal.geology.state().viewers[event.player_index]
        local player=game.get_player(event.player_index)
        local record=viewer and geothermal.geology.state().installations[viewer.installation]
        local context={nested=action_depth>0,installation=viewer and viewer.installation,mode=viewer and viewer.mode,
            opened_is_native_target=record and player.opened==record.entity or false}
        action_depth=action_depth+1
        if previous then previous(event) end
        action_depth=action_depth-1
        observe(event,tag,before,context)
    end)
end
remote.add_interface("esir-geothermal-ui-input",{step=function(tick)
    local f=storage.ei and storage.ei.geothermal_ui_capture
    local player=game.players[1]
    if not f or not player or f.complete then return end
    if not f.input_started then
        f.input_started=true
        gui.open(player,f.rig,tick,true)
        helpers.write_file("geothermal-ui-input-ready.json",helpers.table_to_json{run_id=spec.run_id,tick=tick},false)
        return
    end
    local input=f.input
    if not input then return end
    if input.pending_close then
        assert(player.opened==nil and not geothermal.geology.state().viewers[player.index],"Standalone native closure left a window or obsolete viewer")
        input.closed_installation=input.pending_close;input.pending_close=nil;input.flags.closed=true
    end
    -- Recipe choice belongs to the native selector, which emits no mod recipe
    -- selection event. Observe its result; this fixture never sets that recipe.
    if input.recipe_watch and f.vessel.entity.valid and player.opened==f.vessel.entity then
        local recipe=f.vessel.entity.get_recipe()
        if recipe and recipe.name~=input.recipe_before then input.flags.recipe=true;input.chosen_recipe=recipe.name end
    end
    local batch=input.batch and operations.state().batches[input.batch]
    if batch and batch.completed==batch.total and batch.applied>0 then input.flags.batch=true end
    for _,key in ipairs{"draft","enter","apply","review","group","batch","overlay","planning",
        "machine","recipe","back","recipe_back","closed","reopened","shortcut"} do
        if not input.flags[key] then return end
    end
    game.take_screenshot{player=player,resolution=player.display_resolution,path="geothermal-ui/input-complete.png",show_gui=true,force_render=true}
    helpers.write_file("geothermal-ui.json",helpers.table_to_json{
        passed=true,run_id=spec.run_id,input_hash=spec.input_hash,actual_locale=player.locale,
        actual_scale=player.display_scale,frames={{path="geothermal-ui/input-complete.png",scene="physical-input"}},
        checks={{name="native-mouse-and-keyboard-actions",passed=true}},input=input,
        resolution=player.display_resolution},false)
    f.complete=true
end})
