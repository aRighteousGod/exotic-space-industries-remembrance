--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal launcher, entity console, force dashboard and operator authorization
-- loaded_by: control.lua, scripts/control/geothermal.lua
-- cadence: GUI events and open-viewer refresh at 60 ticks
-- forwarded_events: configure, initialize, sync_launcher, on_player_event, close, refresh, open, refresh_colony, colony_report, refresh_dashboard, dashboard, on_opened, on_closed, on_action, on_toggle, on_display_changed, on_player_lifecycle, on_cursor, on_position, on_selected, on_selected_entity_changed, on_threat_changed, tick
-- storage_roots: storage.ei.geothermal.viewers, storage.ei.geothermal.ui
-- gui_ids: ei-geothermal-button, ei-geothermal-console, ei-geothermal-console-recipe, ei-geothermal-dashboard
-- remote_interfaces: none
-- rebuild_on: open session and entity lifecycle
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Entity-relative console and explicit field dashboard. Closed sessions perform no work.
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local wells=require("scripts/control/geothermal-wells")
local bloom=require("scripts/control/mantle-bloom")
local operations=require("scripts/control/geothermal-operations")
local presentation=require("scripts/control/geothermal-presentation")
local center=require("scripts/control/geothermal-center")
local visual=require("scripts/control/geothermal-visualization")
local lib=require("lib/lib")
local mod_gui=require("__core__/lualib/mod-gui")
local model={}
local GUI="ei-geothermal-console"
local DASHBOARD="ei-geothermal-dashboard"
local BUTTON="ei-geothermal-button"
local owners={}
-- LuaControl.opened raises on_gui_opened synchronously. Suppress only that
-- setter's callback, never a later click or a persisted player preference.
---@type table<uint, uint>
local native_handoff={}
local native_anchors={
    ["assembling-machine"]=defines.relative_gui_type.assembling_machine_gui,
    ["heat-pipe"]=defines.relative_gui_type.heat_pipe_gui,
}
---@param record WellInstallation
---@return boolean
local function native_available(record)
    local entity=record.entity
    -- Scripted heads have no native recipe to configure. Their inherited empty
    -- recipe picker is not a useful destination. Cultivation owns real recipes.
    return native_anchors[entity.type]~=nil and entity.operable and
        (entity.type~="assembling-machine" or entity.get_recipe()~=nil or record.kind=="cultivation-vessel")
end
-- Sealed circulation and heat export require their own physical completion heads.
local routes={"steam","brine","intrusion","anomalous"}

---@param player LuaPlayer
---@return table
local function preferences(player)
    local state=geology.state();state.ui=state.ui or {};state.ui[player.index]=state.ui[player.index] or {sections={}}
    state.ui[player.index].native_return=nil -- Retire the old skip-next-open latch.
    return state.ui[player.index]
end

-- blueprint-ref: .codex/esir/blueprints/geothermal.md#launcher
-- Personal visibility survives window closure and reload. Hidden launchers do
-- not create mod-gui containers; the contextual key binding remains available.
---@param player LuaPlayer
function model.sync_launcher(player)
    local user=preferences(player)
    if user.launcher==nil then user.launcher=true end
    local top=player.gui.top;local frame=top.mod_gui_top_frame
    local flow=top.mod_gui_button_flow or (frame and frame.mod_gui_inner_frame)
    local existing=flow and flow[BUTTON]
    if not user.launcher then
        if existing then existing.destroy() end
        return
    end
    if not existing then
        mod_gui.get_button_flow(player).add{type="sprite-button",name=BUTTON,
            sprite="item-group/ei-geothermal",style=mod_gui.button_style,
            tooltip={"",{"ei-geothermal-ui.center-title"},"\n__CONTROL__ei-geothermal-console__"},
            tags={parent_gui=GUI,action="open-center"}}
    end
end

---@param event EventData.on_player_created|EventData.on_player_joined_game|EventData.on_singleplayer_init|EventData.on_player_respawned|EventData.on_cutscene_cancelled|EventData.on_cutscene_finished
function model.on_player_event(event)
    local player=game.get_player(event.player_index)
    if player then model.sync_launcher(player) end
end

---@param parent LuaGuiElement
---@param name string
---@param caption LocalisedString?
---@return LuaGuiElement
local function label(parent,name,caption)
    local result=parent.add{type="label",name=name,caption=caption or ""}
    result.style.single_line=false;result.style.maximal_width=400
    return result
end

---@param parent LuaGuiElement
---@param record WellInstallation
---@param action string
---@param caption LocalisedString
---@return LuaGuiElement
local function button(parent,record,action,caption)
    local result=parent.add{type="button",caption=caption,tags={parent_gui=GUI,installation=record.id,action=action}}
    result.tooltip={"ei-geothermal-ui.tip-"..action}
    return result
end

---@param context table
function model.configure(context)
    owners=context
    local callbacks={close=model.close,center=function(player,tick) center.open(player,tick) end,
        launcher_visible=function(player) return preferences(player).launcher~=false end,
        inspect=function(player,entity,tick)
            local record=wells.from_entity(entity)
            if record then model.open(player,record,tick,true) else model.close(player);player.opened=entity end
        end,
        map_entity=function(player,entity,tick)
            if lib.entity_check(entity) and entity.force==player.force then
                model.close(player);player.opened=nil
                player.set_controller{type=defines.controllers.remote,surface=entity.surface,position=entity.position}
                player.zoom=0.8
            end
        end,
        map_field=function(player,id,tick)
            local field=presentation.field(player.force,geology.state().fields[id],tick)
            if field and game.surfaces[field.surface_index] then
                model.close(player);player.opened=nil
                player.set_controller{type=defines.controllers.remote,surface=field.surface_index,position=field.position}
                player.zoom=math.max(0.02,math.min(0.5,(player.display_resolution.height-220*player.display_scale)/(field.radius*2*32)))
            end
        end,
        colony=model.colony_report,
        select_group=function(player,id,tick) visual.tool(player,id,tick) end,
        visual=function(player,action,id,tick)
            if action=="pin" then visual.pin(player,id,tick)
            elseif action=="plan" then visual.tool(player,nil,tick)
            else visual.open(player,tick) end
        end}
    center.configure(callbacks);visual.configure(callbacks)
end
---@param id uint
---@param action string
---@return table
local function tags(id,action) return {parent_gui=GUI,installation=id,action=action} end

---@param player LuaPlayer
function model.close(player)
    operations.release_summary(player.index)
    for _,parent in ipairs{player.gui.relative,player.gui.screen} do
        if parent[GUI] then parent[GUI].destroy() end
        if parent[GUI.."-recipe"] then parent[GUI.."-recipe"].destroy() end
        if parent[DASHBOARD] then parent[DASHBOARD].destroy() end
    end
    local s=geology.state();if s.viewers then s.viewers[player.index]=nil end
end

---@param tick MapTick
function model.initialize(tick)
    local state=geology.state()
    for _,player in pairs(game.players) do model.sync_launcher(player) end
    if state.ui_version==2 then return end
    -- Legacy panels contain a different element/session shape. Retire only GUI
    -- state on this module-owned upgrade, preserving groups and underground work.
    for _,player in pairs(game.players) do
        model.close(player);visual.clear(player.index)
        local options=player.gui.screen["ei-geothermal-overlay-options"];if options then options.destroy() end
    end
    state.viewers={};state.ui_version=2
end

---@param root LuaGuiElement
---@param detached boolean
local function titlebar(root,detached)
    local title=root.add{type="flow",direction="horizontal"}
    title.add{type="label",caption={"item-group-name.ei-geothermal"},style="frame_title"}
    local spacer=title.add{type="empty-widget",style=detached and "ei_titlebar_draggable_spacer" or "ei_titlebar_nondraggable_spacer"}
    if detached then spacer.drag_target=root end
    title.add{type="sprite-button",sprite="utility/close",style="frame_action_button",tags={parent_gui=GUI,action="close"}}
end

---@param parent LuaGuiElement
---@param record WellInstallation
---@param key string
---@param prefs table
---@return LuaGuiElement
local function section(parent,record,key,prefs)
    local header=parent.add{type="button",caption={"ei-geothermal-ui.section-"..key},style="ei_button",
        tags={parent_gui=GUI,installation=record.id,action="section",section=key}}
    header.style.horizontally_stretchable=true;header.tooltip={"ei-geothermal-ui.expand-section"}
    local frame=parent.add{type="frame",name=key,direction="vertical",style="inside_shallow_frame"}
    frame.style.horizontally_stretchable=true;frame.style.padding=6
    frame.visible=key=="operation" or prefs.sections[key]==true
    local bore=record.bore_id~=nil
    local applicable=key=="operation" or key=="automation" or key=="reservoir" and (bore or record.kind=="survey-station")
        or key=="service" and bore or key=="advanced" and (bore or record.kind=="cultivation-vessel")
    if not applicable then header.visible=false;frame.visible=false end
    return frame
end

---@param player LuaPlayer
---@param record WellInstallation
---@param tick MapTick
function model.refresh(player,record,tick)
    local root=player.gui.relative[GUI] or player.gui.screen[GUI]
    local viewer=geology.state().viewers[player.index]
    local view=presentation.snapshot(player,record,tick)
    if not root or not root.valid or not viewer or not viewer.elements or not view then model.close(player);return end
    local e=viewer.elements;local bore=view.bore;local field=view.field
    if not e.geology_warning then
        -- Lazy panel-shape reconciliation keeps native machine handoffs intact.
        local draft=e.target and e.target.valid and e.target.text
        model.open(player,record,tick,root.parent==player.gui.screen)
        local replacement=geology.state().viewers[player.index]
        if draft and replacement and replacement.elements.target then replacement.elements.target.text=draft end
        return
    end
    e.status.caption={"ei-geothermal.state",{"ei-geothermal.state-"..view.status}}
    e.advice.caption=view.advice
    e.rescue.caption=view.rescue and {"ei-geothermal-ui.hazard-rescue",record.entity.localised_name,view.rescue,view.rescue_stage}
        or view.contact and {"ei-geothermal-ui.hazard-contact",record.entity.localised_name,view.contact} or ""
    e.rescue.visible=view.rescue~=nil or view.contact~=nil
    e.geology_warning.visible=field and field.confirmed and field.stress>=40 or false
    e.service_warning.visible=record.starved==true
    e.authority.caption={"ei-geothermal-ui.authority",{"ei-geothermal-ui."..(view.circuit and "circuit-owner" or "manual-owner")}}
    e.manual.visible=view.circuit;e.manual_stop.visible=view.circuit
    e.start.enabled=not view.circuit and not record.enabled and not (bore and (bore.capped or bore.lost or bore.damaged)) and not record.cultivation_tripped
    e.shutdown.enabled=not view.circuit and record.enabled
    e.start.caption={"ei-geothermal-ui.start-"..(config.rigs[record.entity.name] and "drill" or record.kind=="survey-station" and "survey" or config.producers[record.kind] and "well" or "machine")}
    e.shutdown.caption={"ei-geothermal-ui.stop-"..(config.rigs[record.entity.name] and "drill" or record.kind=="survey-station" and "survey" or config.producers[record.kind] and "well" or "machine")}
    e.progress.visible=bore~=nil or record.operation~=nil
    if bore then
        e.depth.caption={"ei-geothermal.depth",bore.depth,bore.target,view.boundary,{"ei-geothermal.state-"..view.boundary_reason}}
        e.progress.value=lib.clamp(bore.depth/math.max(100,bore.target),0,1)
    elseif record.operation and record.kind=="survey-station" then e.progress.value=record.entity.crafting_progress end
    if e.target then
        e.target_note.caption={"ei-geothermal-ui.target-draft",bore.target,math.floor(lib.clamp_number(e.target.text,100,config.rigs[record.entity.name].reach,100)/100)*100}
        e.apply_target.enabled=tonumber(e.target.text)~=nil
    end
    if e.request then
        e.request.set_slider_minimum_maximum(0,record.permitted*100)
        e.request.slider_value=record.request*100;e.request.enabled=not view.circuit
        e.request_value.caption={"ei-geothermal-ui.extraction-values",math.floor(record.request*100),math.floor(record.permitted*100),string.format("%.2f",record.output/1e6)}
        e.overdrive.state=record.permitted>1
    end
    e.field.caption=field and {"ei-geothermal-ui.field-summary",field.id,field.confirmed and {"ei-geothermal.confirmed"} or {"ei-geothermal.estimated"},string.format("%.2f",field.sustainable/1e6)} or {"ei-geothermal.no-field"}
    e.reserve.visible=field and field.confirmed or false
    e.reserve_text.caption=field and field.confirmed and {"ei-geothermal-ui.reserve-values",string.format("%.2f",field.reserve/1e9),string.format("%.2f",field.capacity/1e9),math.floor(field.reserve/math.max(1,field.capacity)*100)} or {"ei-geothermal.report-test-bore"}
    if field and field.confirmed then e.reserve.value=lib.clamp(field.reserve/math.max(1,field.capacity),0,1) end
    e.stress.caption=field and field.confirmed and {"ei-geothermal.stress",math.floor(field.stress),string.format("%+.2f",field.trend),math.floor(field.circulation)} or ""
    if field then
        local layer=field.layers[record.layer or field.accessible or 1]
        e.temperature.caption={"ei-geothermal-ui.temperature",layer and layer.temperature or {"ei-geothermal.unresolved"}}
        local causes={""}
        for _,cause in ipairs(lib.sorted_scalar_keys(field.causes or {})) do
            if field.causes[cause]>0 then causes[#causes+1]={"ei-geothermal.cause-rate",{"ei-geothermal.cause-"..cause},string.format("%.2f",field.causes[cause])} end
        end
        e.causes.caption=#causes>1 and causes or {"ei-geothermal-ui.no-active-causes"}
        if e.geology_warning.visible then
            local principal,largest="recovery",0
            for _,cause in ipairs(lib.sorted_scalar_keys(field.causes or {})) do
                if field.causes[cause]>largest then principal=cause;largest=field.causes[cause] end
            end
            local action={"ei-geothermal-ui.action-"..principal}
            e.geology_warning.caption={"ei-geothermal-ui.warning-geology",math.floor(field.stress),string.format("%+.2f",field.trend),
                record.override and {"ei-geothermal.override-armed"} or {"ei-geothermal.governor-automatic"},e.causes.caption,action}
            if view.status=="operating" or view.status=="commissioning" then e.advice.caption=action end
        end
    else e.temperature.caption="";e.causes.caption="" end
    e.service.caption={"ei-geothermal.service",math.floor(record.condition),string.format("%.2f",record.treatment_debt),string.format("%.3f",record.service_debt),string.format("%.2f",record.output/1e6)}
    e.condition.value=lib.clamp(record.condition/100,0,1)
    e.governor.caption={"ei-geothermal.governor",record.override and {"ei-geothermal.override-armed"} or {"ei-geothermal.governor-automatic"},math.floor(record.commissioned/60),math.floor(config.commissioning_ticks/60),record.starved and {"ei-geothermal.supplies-missing"} or {"ei-geothermal.supplies-ready"}}
    e.spacing.caption=record.spacing and {"ei-geothermal.spacing-prediction",string.format("%.1f",record.spacing),math.floor(config.spacing(record.spacing)*100)} or {"ei-geothermal.spacing-no-pair"}
    e.spacing.visible=record.kind=="production-wellhead" and player.force.technologies["ei-geothermal-reservoir-tomography"].researched
    local diagnostic,reason=presentation.allowed(player,record,"automation")
    e.circuit_input.enabled=diagnostic;e.circuit_output.enabled=diagnostic
    e.circuit_input.state=record.circuit.input_enabled;e.circuit_output.state=record.circuit.enabled
    e.automation_note.caption=reason or {"ei-geothermal-ui.circuit-rules"}
    for index,picker in ipairs(e.signals) do picker.enabled=diagnostic;picker.elem_value={type="virtual",name=record.circuit.signals[index]} end
    if view.circuit then
        local endpoint=lib.entity_check(record.proxy) and record.kind=="heat-export-head" and record.proxy or record.entity
        local red,green=defines.wire_connector_id.circuit_red,defines.wire_connector_id.circuit_green
        e.live_signals.caption={"ei-geothermal-ui.live-signals",endpoint.get_signal({type="virtual",name="signal-E"},red,green),endpoint.get_signal({type="virtual",name="signal-Q"},red,green),endpoint.get_signal({type="virtual",name="signal-Z"},red,green)}
    else e.live_signals.caption="" end
    for action,control in pairs(e.engineering) do
        local allowed,note=presentation.allowed(player,record,action)
        control.enabled=allowed;control.tooltip=note or {"ei-geothermal-ui.tip-"..action}
        if action=="deep-completion" and bore and bore.deep_completion then control.enabled=false;control.tooltip={"ei-geothermal-ui.already-completed"} end
        if action=="stimulate" and field and geology.state().fields[field.id].stimulated then control.enabled=false;control.tooltip={"ei-geothermal-ui.already-completed"} end
        if action=="mineral-recovery" then control.state=record.mineral_recovery==true end
    end
    if e.route then
        local available,items,selected={},{},0
        for _,route in ipairs(routes) do if presentation.allowed(player,record,"route_"..route) then
            available[#available+1]=route;items[#items+1]={"ei-geothermal.route-"..route}
            if route==record.route then selected=#items end
        end end
        e.route.items=items;e.route.selected_index=selected;viewer.routes=available
    end
    if e.reopen then e.reopen.visible=bore and bore.capped and not bore.lost and not bore.damaged or false end
    if e.reset then e.reset.visible=record.cultivation_tripped==true end
    for intent,control in pairs(e.risks) do
        local armed=intent=="bypass" and bore and bore.bypass or intent=="override" and record.override or intent=="cultivation-bypass" and record.cultivation_bypass
        control.caption={"ei-geothermal-ui."..(armed and "disarm-" or "review-")..intent}
    end
    local stage=bloom.local_stage(record.entity.surface,record.entity.position)
    e.colony.enabled=stage>0 and player.force.technologies["ei-geothermal-subcrustal-containment"].researched
    e.colony.tooltip={"ei-geothermal-ui.tip-bloom-report"}
end

---@param player LuaPlayer
---@param record WellInstallation
---@param tick MapTick
---@param detached boolean?
function model.open(player,record,tick,detached)
    if not record or not lib.entity_check(record.entity) or record.entity.force~=player.force then return end
    detached=detached or record.entity.type~="assembling-machine" or player.display_resolution.width/player.display_scale<1500
        or not record.entity.get_recipe()
    if detached then player.opened=nil end
    model.close(player)
    local spec={type="frame",name=GUI,direction="vertical"}
    if not detached then spec.anchor={gui=defines.relative_gui_type.assembling_machine_gui,position=defines.relative_gui_position.right} end
    local root=(detached and player.gui.screen or player.gui.relative).add(spec)
    local width=math.min(440,player.display_resolution.width/player.display_scale-40)
    root.style.width=width;titlebar(root,detached)
    local summary=root.add{type="frame",name="summary",direction="vertical",style="inside_shallow_frame"}
    label(summary,"identity",{"entity-name."..record.entity.name}).style.font="default-bold"
    local e={engineering={},risks={},signals={}}
    e.status=label(summary,"status");e.status.style.font="default-bold"
    e.rescue=label(summary,"rescue");e.rescue.style.font_color={1,0.6,0.2}
    e.advice=label(summary,"advice");e.authority=label(summary,"authority")
    local body=root.add{type="scroll-pane",name="body",direction="vertical"}
    body.style.maximal_height=math.max(100,math.min(540,player.display_resolution.height/player.display_scale-260))
    body.style.horizontally_stretchable=true
    body.horizontal_scroll_policy="never"
    e.geology_warning=label(body,"geology_warning");e.geology_warning.style.font_color={1,0.8,0.5}
    e.service_warning=label(body,"service_warning",{"ei-geothermal-ui.warning-service"})
    local prefs=preferences(player);local op=section(body,record,"operation",prefs)
    local bore=geology.state().bores[record.bore_id]
    e.depth=label(op,"depth");e.depth.visible=bore~=nil
    e.progress=op.add{type="progressbar",name="progress",value=0,style="ei_status_progressbar"};e.progress.style.horizontally_stretchable=true
    local controls=op.add{type="flow",direction="horizontal"}
    e.start=button(controls,record,"start",{"ei-geothermal.start"});e.shutdown=button(controls,record,"shutdown",{"ei-geothermal.shutdown"})
    e.manual=button(op,record,"manual",{"ei-geothermal-ui.take-manual"})
    e.manual_stop=button(op,record,"manual-stop",{"ei-geothermal-ui.manual-stop"})
    if record.kind=="survey-station" then button(op,record,"survey",{"ei-geothermal.survey"}) end
    if config.rigs[record.entity.name] then
        label(op,"target_label",{"ei-geothermal.target"})
        local row=op.add{type="flow",direction="horizontal"}
        e.target=row.add{type="textfield",name="target",text=tostring(bore.target),numeric=true,allow_decimal=false,allow_negative=false,tags=tags(record.id,"target")};e.target.style.width=100
        e.target.tooltip={"ei-geothermal-ui.tip-target"}
        e.apply_target=button(row,record,"apply-target",{"ei-geothermal-ui.apply-target"})
        e.target_note=label(op,"target_note")
    end
    if config.producers[record.kind] then
        label(op,"request_label",{"ei-geothermal.request"})
        e.request=op.add{type="slider",minimum_value=0,maximum_value=150,value=record.request*100,value_step=5,tags=tags(record.id,"request")}
        e.request.tooltip={"ei-geothermal-ui.tip-request"};e.request.style.horizontally_stretchable=true
        e.request_value=label(op,"request_value")
        e.overdrive=op.add{type="checkbox",caption={"ei-geothermal.overdrive"},state=record.permitted>1,tags=tags(record.id,"overdrive"),tooltip={"ei-geothermal-ui.tip-overdrive"}}
    end
    local available_routes={}
    if record.kind=="production-wellhead" then
        local items={};local selected=1
        for _,route in ipairs(routes) do if presentation.allowed(player,record,"route_"..route) then
            available_routes[#available_routes+1]=route;items[#items+1]={"ei-geothermal.route-"..route}
            if route==record.route then selected=#items end
        end end
        e.route=op.add{type="drop-down",items=items,selected_index=selected,tags=tags(record.id,"route"),tooltip={"ei-geothermal-ui.tip-route"}}
        label(op,"routes_note",{"ei-geothermal-ui.routes-note"})
    end
    local reservoir=section(body,record,"reservoir",prefs)
    e.field=label(reservoir,"field");e.field.tooltip={"ei-geothermal-ui.tip-field"}
    e.temperature=label(reservoir,"temperature")
    e.reserve=reservoir.add{type="progressbar",value=0,style="ei_status_progressbar"};e.reserve.style.horizontally_stretchable=true
    e.reserve_text=label(reservoir,"reserve_text");e.reserve_text.tooltip={"ei-geothermal-ui.tip-reserve"}
    e.stress=label(reservoir,"stress");e.stress.tooltip={"ei-geothermal-ui.tip-stress"}
    e.causes=label(reservoir,"causes")
    e.spacing=label(reservoir,"spacing");e.spacing.tooltip={"ei-geothermal-ui.tip-spacing"}
    button(reservoir,record,"dashboard",{"ei-geothermal.field-report"})
    local service=section(body,record,"service",prefs)
    e.condition=service.add{type="progressbar",value=1,style="ei_status_progressbar"};e.condition.style.horizontally_stretchable=true
    e.service=label(service,"service");e.service.tooltip={"ei-geothermal-ui.tip-service"}
    e.governor=label(service,"governor");e.governor.tooltip={"ei-geothermal-ui.tip-governor"}
    local automation=section(body,record,"automation",prefs)
    e.automation_note=label(automation,"note");e.live_signals=label(automation,"live")
    e.circuit_output=automation.add{type="checkbox",caption={"ei-geothermal.circuit-output"},state=record.circuit.enabled,tags=tags(record.id,"circuit-output"),tooltip={"ei-geothermal-ui.tip-circuit-output"}}
    e.circuit_input=automation.add{type="checkbox",caption={"ei-geothermal.circuit-input"},state=record.circuit.input_enabled,tags=tags(record.id,"circuit-input"),tooltip={"ei-geothermal-ui.tip-circuit-input"}}
    local outputs=automation.add{type="table",column_count=2}
    for index,name in ipairs(record.circuit.signals) do
        label(outputs,"signal_label_"..index,{"ei-geothermal.signal-"..index})
        e.signals[index]=outputs.add{type="choose-elem-button",elem_type="signal",signal={type="virtual",name=name},tags={parent_gui=GUI,action="signal",installation=record.id,slot=index},tooltip={"ei-geothermal.signal-"..index}}
    end
    local advanced=section(body,record,"advanced",prefs)
    if bore then
        e.engineering.cap=button(advanced,record,"cap",{"ei-geothermal.cap"})
        e.engineering.stimulate=button(advanced,record,"stimulate",{"ei-geothermal.stimulate"})
        e.engineering["deep-completion"]=button(advanced,record,"deep-completion",{"ei-geothermal.deep-completion"})
        e.reopen=button(advanced,record,"reopen",{"ei-geothermal-ui.reopen"})
    end
    if record.kind=="production-wellhead" then
        e.engineering["mineral-recovery"]=advanced.add{type="checkbox",caption={"ei-geothermal.mineral-recovery"},state=record.mineral_recovery==true,tags=tags(record.id,"mineral-recovery")}
    end
    local intents={}
    if config.rigs[record.entity.name] then intents[#intents+1]="bypass" end
    if config.producers[record.kind] then intents[#intents+1]="override" end
    if record.kind=="cultivation-vessel" then intents[#intents+1]="cultivation-bypass";e.reset=button(advanced,record,"reset-cultivation",{"ei-geothermal-ui.reset-cultivation"}) end
    for _,intent in ipairs(intents) do
        local control=button(advanced,record,"review",{"ei-geothermal-ui.review-"..intent})
        control.tags={parent_gui=GUI,installation=record.id,action="review",intent=intent};control.tooltip={"ei-geothermal-ui.tip-"..intent};e.risks[intent]=control
    end
    e.review=advanced.add{type="frame",name="review",direction="vertical",style="inside_shallow_frame"};e.review.visible=false
    e.review.style.padding=6;e.review.style.horizontally_stretchable=true
    e.review_text=label(e.review,"warning")
    e.review_text.style.maximal_width=math.max(200,width-70)
    e.arm=button(e.review,record,"arm",{"ei-geothermal-ui.arm"});button(e.review,record,"cancel-review",{"gui.cancel"})
    e.feedback=label(body,"feedback")
    local footer=root.add{type="flow",direction="horizontal"}
    button(footer,record,"dashboard",{"ei-geothermal-ui.control-center"})
    button(footer,record,"help",{"ei-geothermal-ui.help"})
    local native=button(root,record,"native",{"ei-geothermal-ui.native-window"})
    native.style.horizontally_stretchable=true
    native.enabled=native_available(record)
    if not native.enabled then native.tooltip={"ei-geothermal-ui.native-unavailable"}
    elseif config.rigs[record.entity.name] then
        native.tooltip={"",{"ei-geothermal-ui.tip-native"},"\n\n",{"ei-geothermal-ui.drill-supplies-description"}}
    end
    e.colony=button(body,record,"bloom-report",{"ei-geothermal.colony-report"})
    if detached then root.force_auto_center();player.opened=root end
    geology.state().viewers[player.index]={installation=record.id,next_tick=tick+60,detached=detached,elements=e,routes=available_routes,force_index=player.force.index,surface_index=player.surface.index}
    model.refresh(player,record,tick)
end

---@param player LuaPlayer
---@param record WellInstallation
local function ensure_native_return(player,record)
    local anchor=native_anchors[record.entity.type]
    -- Reload/configuration and native recipe transitions may retire one anchor.
    -- Recreate presentation only; never assign opened or touch machine custody.
    for index,target in ipairs{anchor,record.entity.type=="assembling-machine" and defines.relative_gui_type.assembling_machine_select_recipe_gui or nil} do
        local name=index==1 and GUI or GUI.."-recipe"
        if not player.gui.relative[name] then
            local root=player.gui.relative.add{type="frame",name=name,direction="vertical",
                anchor={gui=target,position=defines.relative_gui_position.bottom,name=record.entity.name}}
            local back=button(root,record,"return-console",{"ei-geothermal-ui.return-console"})
            back.style.horizontally_stretchable=true
        end
    end
end

---@param player LuaPlayer
---@param record WellInstallation
---@param tick MapTick
local function open_native(player,record,tick)
    if not native_available(record) then
        geology.state().viewers[player.index].elements.feedback.caption={"ei-geothermal-ui.native-unavailable"}
        return
    end
    -- Close the old opened target before destroying its console, including when
    -- the same native entity is already behind a relative panel.
    player.opened=nil;model.close(player)
    native_handoff[player.index]=record.id
    local ok=pcall(function() player.opened=record.entity end)
    native_handoff[player.index]=nil
    if not ok or player.opened~=record.entity then
        model.open(player,record,tick,true)
        geology.state().viewers[player.index].elements.feedback.caption={"ei-geothermal-ui.native-unavailable"}
        return
    end
    -- A small return strip stays attached to the native window at every UI scale.
    -- It never replaces player.opened or owns native inventory/recipe state.
    ensure_native_return(player,record)
    geology.state().viewers[player.index]={mode="native",installation=record.id,next_tick=tick+60,force_index=player.force.index,surface_index=player.surface.index}
end

---@param player LuaPlayer
---@param viewer table
---@param tick MapTick
function model.refresh_colony(player,viewer,tick)
    local root=player.gui.screen[DASHBOARD];local state=storage.ei.mantle_bloom
    local colony=state and state.colonies[viewer.colony]
    if not root or not root.valid or viewer.force_index~=player.force.index then model.close(player);return end
    if not colony then root.summary.caption={"ei-geothermal.colony-cleared"};root.roots.clear();return end
    local ids=lib.sorted_scalar_keys(colony.roots)
    root.summary.caption={"ei-geothermal.colony-summary",colony.id,config.bloom_stage(colony.biomass),math.floor(colony.biomass),
        colony.occupied,colony.organ_count,colony.mobile_count,#ids}
    local retained={}
    for _,id in ipairs(ids) do
        local member=state.members[id];local entity=member and lib.get_valid_entity(member.entity)
        if entity then
            local name="root-"..id;retained[name]=true
            local control=root.roots[name] or root.roots.add{type="button",name=name,
                tags={parent_gui=GUI,action="root-map",colony=colony.id,root=id}}
            control.caption={"ei-geothermal.root-position",id,math.floor(entity.position.x),math.floor(entity.position.y)}
        end
    end
    for _,child in ipairs(root.roots.children) do if not retained[child.name] then child.destroy() end end
end

---@param player LuaPlayer
---@param position MapPosition
---@param surface LuaSurface
---@param tick MapTick
function model.colony_report(player,position,surface,tick)
    if not player.force.technologies["ei-geothermal-subcrustal-containment"].researched then return end
    local colony=bloom.nearby_colony(surface,position)
    if not colony then player.print{"ei-geothermal.colony-not-detected"};return end
    model.close(player)
    player.opened=nil
    local root=player.gui.screen.add{type="frame",name=DASHBOARD,direction="vertical",caption={"ei-geothermal.colony-report"}}
    root.style.maximal_width=math.min(700,player.display_resolution.width/player.display_scale-40)
    local summary=root.add{type="label",name="summary",caption=""};summary.style.single_line=false;summary.style.maximal_width=650
    local scroll=root.add{type="scroll-pane",name="roots",direction="vertical"};scroll.style.maximal_height=math.max(100,math.min(400,player.display_resolution.height/player.display_scale-260))
    local advice=root.add{type="label",caption={"ei-geothermal.colony-root-advice"}};advice.style.single_line=false;advice.style.maximal_width=650
    root.add{type="button",caption={"gui.close"},tags={parent_gui=GUI,action="close-dashboard"}}
    root.force_auto_center();player.opened=root
    local viewer={mode="colony",colony=colony.id,force_index=player.force.index,next_tick=tick+60};geology.state().viewers[player.index]=viewer
    model.refresh_colony(player,viewer,tick)
end

---@param player LuaPlayer
---@param viewer table
---@param tick MapTick
function model.refresh_dashboard(player,viewer,tick)
    if viewer.mode=="center" then center.refresh(player,viewer,tick)
    else model.dashboard(player,tick,viewer.page,viewer.selected) end
end

---@param event EventData.on_gui_opened
function model.on_opened(event)
    local player=game.get_player(event.player_index);if not player then return end
    visual.on_context(event)
    local element=event.element
    if element and element.valid and (element.name==GUI or element.name==DASHBOARD or element.name=="ei-geothermal-overlay-options") then return end
    model.close(player)
    local entity=lib.get_valid_entity(event.entity);local record=wells.from_entity(entity)
    if record and native_handoff[player.index]==record.id then return end
    if record then model.open(player,record,event.tick,entity~=record.entity) end
end
---@param event EventData.on_gui_closed
function model.on_closed(event)
    local player=game.get_player(event.player_index);if not player then return end
    visual.on_context(event)
    model.close(player)
    local overlay=player.gui.screen["ei-geothermal-overlay-options"]
    if overlay and event.element==overlay then overlay.destroy() end
    if player.gui.screen[DASHBOARD] then player.gui.screen[DASHBOARD].destroy() end
end

---@param event EventData.on_gui_click|EventData.on_gui_checked_state_changed|EventData.on_gui_text_changed|EventData.on_gui_value_changed|EventData.on_gui_selection_state_changed|EventData.on_gui_elem_changed
---@return boolean handled
function model.on_action(event)
    local element=event.element;if not element or not element.valid or element.tags.parent_gui~=GUI then return false end
    if visual.on_action(event) or center.on_action(event) then return true end
    local player=game.get_player(event.player_index);if not player then return true end
    local tag=element.tags;local action=tag.action
    if action=="open-center" then center.open(player,event.tick);return true end
    if action=="toggle-launcher" then
        local user=preferences(player);user.launcher=user.launcher==false
        model.sync_launcher(player);element.toggled=user.launcher
        return true
    end
    if action=="close" then model.close(player);return true end
    if action=="close-dashboard" then model.on_closed(event);return true end
    if action=="dashboard" then model.dashboard(player,event.tick);return true end
    if action=="dashboard-page" then model.dashboard(player,event.tick,tag.page);return true end
    if action=="field-report" then model.dashboard(player,event.tick,tag.page,tag.field);return true end
    if action=="root-map" then
        local state=storage.ei.mantle_bloom;local member=state and state.members[tag.root]
        local viewer=geology.state().viewers[player.index]
        if viewer and viewer.mode=="colony" and viewer.force_index==player.force.index and viewer.colony==tag.colony and member and member.colony==tag.colony and lib.entity_check(member.entity) then
            player.set_controller{type=defines.controllers.remote,surface=member.entity.surface,position=member.entity.position}
            player.zoom=0.7
        end
        return true
    end
    if action=="map" then
        local field=geology.state().fields[tag.field]
        if field and geology.knowledge(player.force.index).fields[field.id] then
            if player.surface.index~=field.surface_index then
                player.set_controller{type=defines.controllers.remote,surface=game.surfaces[field.surface_index],position=field.position}
            end
            player.set_controller{type=defines.controllers.remote,surface=field.surface_index,position=field.position}
            player.zoom=0.6
            local confidence=geology.confidence(player.force,field)
            rendering.draw_circle{color={r=1,g=0.5,b=0.1,a=0.6},radius=confidence>=3 and field.radius or math.ceil(field.radius/32)*32,width=3,filled=false,
                target=field.position,surface=field.surface_index,players={player.index},time_to_live=3600,draw_on_ground=true}
            if confidence>=3 then
                for _,fault in ipairs(field.faults) do
                    rendering.draw_line{color={r=1,g=0.3,b=0.2,a=0.7},width=4,
                        from={field.position.x-fault.x*field.radius,field.position.y-fault.y*field.radius},
                        to={field.position.x+fault.x*field.radius,field.position.y+fault.y*field.radius},
                        surface=field.surface_index,players={player.index},time_to_live=3600,draw_on_ground=true}
                end
            end
        end
        return true
    end
    local record=geology.state().installations[tag.installation]
    if not record or not lib.entity_check(record.entity) or record.entity.force~=player.force then model.close(player);return true end
    local viewer=geology.state().viewers[player.index]
    if action=="return-console" then
        if viewer and viewer.mode=="native" and viewer.installation==record.id then model.open(player,record,event.tick,true) end
        return true
    end
    if not viewer or viewer.installation~=record.id or not viewer.elements then return true end
    local e=viewer.elements
    local bore,field=wells.context(record)
    if action=="bloom-report" then model.colony_report(player,record.entity.position,record.entity.surface,event.tick);return true end
    if action=="section" then
        local root=player.gui.relative[GUI] or player.gui.screen[GUI]
        local section_frame=root and root.body[tag.section]
        if section_frame then section_frame.visible=not section_frame.visible;preferences(player).sections[tag.section]=section_frame.visible end
        return true
    elseif action=="help" then
        remote.call("informatron","informatron_open_to_page",{player_index=player.index,interface="exotic-industries-informatron",page_name="geothermal"})
        return true
    elseif action=="native" then
        open_native(player,record,event.tick);return true
    elseif action=="target" and event.name~=defines.events.on_gui_confirmed then
        model.refresh(player,record,event.tick);return true
    elseif action=="review" then
        local intent=tag.intent
        if not e.risks[intent] then return true end
        local armed=intent=="bypass" and bore and bore.bypass or intent=="override" and record.override or intent=="cultivation-bypass" and record.cultivation_bypass
        if armed then
            if intent=="bypass" then bore.bypass=false elseif intent=="override" then record.override=false else record.cultivation_bypass=false end
            viewer.review=nil;e.review.visible=false
        else
            viewer.review=presentation.review(player,record,intent,event.tick,owners.contained(record,event.tick))
            local review=viewer.review
            e.review_text.caption={"ei-geothermal-ui.review-warning-"..intent,review.target or 0,review.boundary or 0,
                {"ei-geothermal.state-"..(review.reason or "no-field")},review.contained and {"ei-geothermal.containment-ready"} or {"ei-geothermal.containment-missing"}}
            e.review.visible=true
            local root=player.gui.relative[GUI] or player.gui.screen[GUI]
            if root then root.body.scroll_to_element(e.review) end
        end
    elseif action=="cancel-review" then viewer.review=nil;e.review.visible=false
    elseif action=="arm" then
        local review=viewer.review
        local current=review and presentation.review(player,record,review.action,event.tick,owners.contained(record,event.tick))
        local valid=current~=nil
        if valid then for key,value in pairs(review) do if current[key]~=value then valid=false;break end end end
        if valid and review.action=="bypass" then
            valid=bore~=nil and config.rigs[record.entity.name]~=nil and current.reason~="unresolved-boundary" and current.reason~="test-bore"
            if valid then bore.bypass=true end
        elseif valid and review.action=="override" then record.override=true
        elseif valid and review.action=="cultivation-bypass" then record.cultivation_bypass=true end
        e.feedback.caption={"ei-geothermal-ui."..(valid and "authorization-armed" or "review-expired")}
        viewer.review=nil;e.review.visible=false
    elseif action=="manual" or action=="manual-stop" then
        operations.touch(record.id);record.circuit.input_enabled=false
        if action=="manual-stop" then operations.command(record,"stop") end
    elseif (action=="start" or action=="shutdown" or action=="request") and record.circuit.input_enabled then
        e.feedback.caption={"ei-geothermal-ui.circuit-owned"}
    elseif action=="shutdown" then operations.touch(record.id,"running");operations.command(record,"stop")
    elseif action=="start" then
        if not (bore and (bore.capped or bore.lost or bore.damaged)) and not record.cultivation_tripped then
            operations.touch(record.id,"running");operations.command(record,"start")
        end
    elseif action=="reopen" and bore and bore.capped and not bore.lost and not bore.damaged then
        operations.touch(record.id,"running");bore.capped=false;record.enabled=true;record.commissioned=0
    elseif action=="reset-cultivation" and record.kind=="cultivation-vessel" and record.cultivation_tripped then
        operations.touch(record.id,"running");record.cultivation_tripped=nil;record.cultivation_bypass=false;record.enabled=true
    elseif action=="survey" then wells.start_survey(record,event.tick)
    elseif (action=="apply-target" or action=="target") and bore and e.target and config.rigs[record.entity.name] then
        if tonumber(e.target.text) then
            bore.target=math.floor(lib.clamp_number(e.target.text,100,config.rigs[record.entity.name].reach,100)/100)*100;bore.bypass=false
            e.target.text=tostring(bore.target);viewer.review=nil;e.review.visible=false
            e.feedback.caption={"ei-geothermal-ui.target-applied",bore.target}
        end
    elseif action=="request" then operations.touch(record.id,"extraction");record.request=math.min(record.permitted,math.max(0,element.slider_value/100))
    elseif action=="overdrive" then record.permitted=element.state and 1.5 or 1;record.request=math.min(record.request,record.permitted)
    elseif action=="route" and record.kind=="production-wellhead" then
        local route=viewer.routes[element.selected_index]
        local requirement=({brine="reservoir-circulation",sealed="sealed-circulation",intrusion="thermal-intrusion-drilling",anomalous="anomalous-thermal-conversion",heat="industrial-geothermal-heat"})[route]
        if route and (not requirement or player.force.technologies["ei-geothermal-"..requirement].researched) then record.route=route;record.commissioned=0 end
    elseif action=="cap" and bore then
        if player.remove_item{name="ei-geothermal-bore-cap",count=1}==1 then
            operations.touch(record.id,"running");bore.capped=true;bore.damaged=false;bore.bypass=false;record.enabled=false;record.override=false
            e.feedback.caption={"ei-geothermal-ui.engineering-applied"}
        else e.feedback.caption={"ei-geothermal-ui.missing-item",{"item-name.ei-geothermal-bore-cap"}} end
    elseif action=="stimulate" and field and player.force.technologies["ei-geothermal-enhanced-geothermal-systems"].researched then
        if not field.stimulated and player.remove_item{name="ei-geothermal-stimulation-pack",count=1}==1 then
            geology.recover(field,event.tick)
            field.stimulated=true;field.pending_impulses=field.pending_impulses or {}
            field.pending_impulses.stimulation=(field.pending_impulses.stimulation or 0)+20
            e.feedback.caption={"ei-geothermal-ui.engineering-applied"}
        elseif not field.stimulated then e.feedback.caption={"ei-geothermal-ui.missing-item",{"item-name.ei-geothermal-stimulation-pack"}} end
    elseif action=="circuit-output" and player.force.technologies["ei-geothermal-well-servicing"].researched then record.circuit.enabled=element.state
    elseif action=="mineral-recovery" and record.kind=="production-wellhead" and player.force.technologies["ei-geothermal-hydrothermal-mineral-recovery"].researched then record.mineral_recovery=element.state
    elseif action=="deep-completion" and bore and not bore.deep_completion and player.force.technologies["ei-geothermal-deep-thermal-confinement"].researched then
        if player.remove_item{name="ei-geothermal-deep-completion",count=1}==1 then bore.deep_completion=true;e.feedback.caption={"ei-geothermal-ui.engineering-applied"}
        else e.feedback.caption={"ei-geothermal-ui.missing-item",{"item-name.ei-geothermal-deep-completion"}} end
    elseif action=="circuit-input" and player.force.technologies["ei-geothermal-well-servicing"].researched then operations.touch(record.id);record.circuit.input_enabled=element.state
    elseif action=="signal" and player.force.technologies["ei-geothermal-well-servicing"].researched then
        local signal=element.elem_value
        if signal and signal.type=="virtual" and prototypes.virtual_signal[signal.name] then record.circuit.signals[tag.slot]=signal.name end
    end
    model.refresh(player,record,event.tick);return true
end

---@param event CustomInputEvent
function model.on_toggle(event)
    local player=game.get_player(event.player_index);if not player then return end
    local entity=lib.get_valid_entity(player.opened);local record=wells.from_entity(entity)
    if not record then entity=lib.get_valid_entity(player.selected);record=wells.from_entity(entity) end
    if record then model.open(player,record,event.tick,true)
    elseif entity and entity.force.name==config.force_name then model.colony_report(player,entity.position,entity.surface,event.tick)
    else model.dashboard(player,event.tick) end
end
---@param tick MapTick
function model.tick(tick)
    visual.tick(tick)
    local s=storage.ei and storage.ei.geothermal;if not s or not s.viewers or not next(s.viewers) then return end
    for index,viewer in pairs(s.viewers) do
        if tick>=viewer.next_tick then
            local player=game.get_player(index);local record=s.installations[viewer.installation]
            if not player or not player.connected then if player then model.close(player) else s.viewers[index]=nil end
            elseif viewer.surface_index and player.surface.index~=viewer.surface_index then model.close(player)
            elseif viewer.mode=="center" then viewer.next_tick=tick+60;center.refresh(player,viewer,tick)
            elseif viewer.mode=="dashboard" then viewer.next_tick=tick+60;model.refresh_dashboard(player,viewer,tick)
            elseif viewer.mode=="colony" then viewer.next_tick=tick+60;model.refresh_colony(player,viewer,tick)
            elseif not record or not lib.entity_check(record.entity) then model.close(player)
            elseif viewer.mode=="native" then
                viewer.next_tick=tick+60
                if player.opened~=record.entity or player.force.index~=viewer.force_index or record.entity.force~=player.force then model.close(player)
                else ensure_native_return(player,record) end
            else viewer.next_tick=tick+60;model.refresh(player,record,tick) end
        end
    end
end
---@param player LuaPlayer
---@param tick MapTick
---@param page integer?
---@param selected string?
function model.dashboard(player,tick,page,selected)
    local options=page and {view="reservoirs",page=page,field=selected} or nil
    center.open(player,tick,options)
end

---@param event table
function model.on_display_changed(event)
    center.on_display_changed(event)
    local player=game.get_player(event.player_index);local viewer=geology.state().viewers[event.player_index]
    if player and viewer and viewer.installation and viewer.mode~="native" then
        local root=player.gui.relative[GUI] or player.gui.screen[GUI]
        if root then root.style.width=math.min(440,player.display_resolution.width/player.display_scale-40)
            root.body.style.maximal_height=math.max(100,math.min(540,player.display_resolution.height/player.display_scale-260)) end
    end
end

model.on_cursor=visual.on_cursor
model.on_position=visual.on_position
model.on_selected=visual.on_selected
model.on_selected_entity_changed=visual.on_context

---@param entity LuaEntity
---@param tick MapTick
function model.on_threat_changed(entity,tick)
    for _,player in pairs(game.connected_players) do
        if player.surface==entity.surface and lib.is_within_range_squared(player.position,entity.position,128^2) then
            visual.on_context{player_index=player.index,tick=tick}
        end
    end
end

---@param event table
function model.on_player_lifecycle(event)
    local player=game.get_player(event.player_index)
    visual.clear(event.player_index)
    if player then
        model.close(player)
        local options=player.gui.screen["ei-geothermal-overlay-options"];if options then options.destroy() end
    end
    local root=storage.ei and storage.ei.geothermal
    if root and root.ui and root.ui[event.player_index] and event.name==defines.events.on_player_changed_force then root.ui[event.player_index].center=nil end
    local p=root and root.visualization and root.visualization.players[event.player_index]
    if p then p.pinned=nil;p.plan=nil;p.sample=nil;p.held=nil;p.force=player and player.force.index end
end
return model
