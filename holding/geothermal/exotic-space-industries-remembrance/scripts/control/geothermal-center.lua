--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal control-center layouts, selections and group previews
-- loaded_by: scripts/control/geothermal-gui.lua
-- cadence: GUI events and once-per-second visible-row refresh
-- forwarded_events: configure, open, refresh, on_action, on_display_changed
-- storage_roots: storage.ei.geothermal.ui, storage.ei.geothermal.viewers
-- gui_ids: ei-geothermal-dashboard
-- remote_interfaces: none
-- rebuild_on: explicit view/filter/page changes
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local operations=require("scripts/control/geothermal-operations")
local presentation=require("scripts/control/geothermal-presentation")
local lib=require("lib/lib")
local model={}
local owners={}
local GUI="ei-geothermal-console"
local ROOT="ei-geothermal-dashboard"
local views={"overview","installations","reservoirs","containment"}

---@param callbacks table
function model.configure(callbacks) owners=callbacks end

---@param player LuaPlayer
---@return table
local function prefs(player)
    local state=geology.state();state.ui=state.ui or {};state.ui[player.index]=state.ui[player.index] or {sections={}}
    local user=state.ui[player.index]
    if user.center and user.center.force_index~=player.force.index then user.center=nil end
    user.center=user.center or {view="overview",page=1,filter={},selected={},force_index=player.force.index}
    return user.center
end

---@param action string
---@param extra table?
---@return table
local function tags(action,extra)
    local result=extra or {};result.parent_gui=GUI;result.center=true;result.action=action;return result
end

---@param parent LuaGuiElement
---@param text LocalisedString
---@return LuaGuiElement
local function label(parent,text)
    local e=parent.add{type="label",caption=text};e.style.single_line=false;e.style.horizontally_stretchable=true
    local root=parent
    while root.parent and root.name~=ROOT do root=root.parent end
    local width=root.tags.layout_width or 1040
    e.style.maximal_width=math.max(180,width-(width<900 and 60 or 280));return e
end

---@param parent LuaGuiElement
---@param action string
---@param caption LocalisedString
---@param extra table?
---@return LuaGuiElement
local function button(parent,action,caption,extra)
    return parent.add{type="button",caption=caption,tags=tags(action,extra),tooltip={"ei-geothermal-ui.tip-center-"..action}}
end

---@param selection table<uint,boolean>
---@return uint[]
local function selected_ids(selection) return lib.sorted_scalar_keys(selection) end

---@param player LuaPlayer
---@param user table
---@return table[]
local function detected(player,user)
    local result={};local state=storage.ei.mantle_bloom
    if not state or not player.force.technologies["ei-geothermal-subcrustal-containment"].researched then return result end
    for _,id in ipairs(lib.sorted_scalar_keys(state.encasements)) do
        local encased=state.encasements[id]
        if encased.deadline and lib.entity_check(encased.entity) and encased.entity.force==player.force
            and (not user.filter.surface or encased.entity.surface.index==user.filter.surface) then
            result[#result+1]={kind="rescue",id=id,entity=encased.entity,deadline=encased.deadline}
        end
    end
    for _,id in ipairs(lib.sorted_scalar_keys(state.colonies)) do
        local colony=state.colonies[id];local surface=game.surfaces[colony.surface_index]
        if surface and (not user.filter.surface or surface.index==user.filter.surface)
            and player.force.is_chunk_charted(surface,{math.floor(colony.origin.x/32),math.floor(colony.origin.y/32)}) then
            result[#result+1]={kind="colony",id=id}
        end
    end
    return result
end

---@param player LuaPlayer
---@param field_id string
---@param parent LuaGuiElement
---@param tick MapTick
---@return table
local function diagram(player,field_id,parent,tick)
    local field=presentation.field(player.force,geology.state().fields[field_id],tick)
    local e={};if not field then label(parent,{"ei-geothermal.unresolved"});return e end
    label(parent,{"ei-geothermal-ui.diagram-title"}).style.font="default-bold"
    e.budget=label(parent,"")
    e.reserve=parent.add{type="progressbar",value=0,style="ei_status_progressbar"};e.reserve.style.horizontally_stretchable=true
    e.capacity=label(parent,"");e.status=label(parent,"")
    label(parent,{"ei-geothermal.shared-budget-note"})
    e.layers={}
    for index=1,5 do
        local strip=parent.add{type="frame",direction="vertical",style="inside_shallow_frame"}
        strip.style.horizontally_stretchable=true
        e.layers[index]=label(strip,"")
    end
    e.limits=label(parent,"");label(parent,{"ei-geothermal-ui.diagram-schematic"})
    local actions=parent.add{type="flow",direction="horizontal"}
    button(actions,"map",{"ei-geothermal.map"},{field=field_id})
    button(actions,"pin",{"ei-geothermal-ui.pin-field"},{field=field_id})
    button(actions,"plan",{"ei-geothermal-ui.assess-location"},{field=field_id})
    button(parent,"field-installations",{"ei-geothermal-ui.inspect-field-installations"},{field=field_id})
    return e
end

---@param player LuaPlayer
---@param tick MapTick
---@param options table?
function model.open(player,tick,options)
    local user=prefs(player);options=options or {}
    for key,value in pairs(options) do user[key]=value end
    local filter=user.filter
    if filter.surface and not game.surfaces[filter.surface] then filter.surface=nil end
    if filter.group and not operations.group(player.force.index,filter.group) then filter.group=nil end
    if user.group_target and not operations.group(player.force.index,user.group_target) then user.group_target=nil end
    if filter.field and not presentation.field(player.force,geology.state().fields[filter.field],tick) then filter.field=nil end
    for id in pairs(user.selected) do if not operations.entry(id,player.force.index) then user.selected[id]=nil end end
    owners.close(player);player.opened=nil
    local width=math.min(1040,math.floor(player.display_resolution.width/player.display_scale)-40)
    local compact=width<900
    local root=player.gui.screen.add{type="frame",name=ROOT,direction="vertical",tags={layout_width=width}};root.style.width=width
    local title=root.add{type="flow",direction="horizontal"}
    title.add{type="label",caption={"ei-geothermal-ui.center-title"},style="frame_title"}
    local spacer=title.add{type="empty-widget",style="ei_titlebar_draggable_spacer"};spacer.drag_target=root
    title.add{type="sprite-button",sprite="utility/close",style="frame_action_button",tags=tags("close")}
    local toolbar=root.add{type="flow",direction="horizontal"}
    toolbar.add{type="button",caption={"ei-geothermal-ui.show-launcher"},
        tooltip={"ei-geothermal-ui.show-launcher-tooltip"},toggled=owners.launcher_visible(player),
        tags={parent_gui=GUI,action="toggle-launcher"}}
    local content=root.add{type="flow",direction=compact and "vertical" or "horizontal"}
    content.style.horizontally_stretchable=true
    local nav=content.add{type="frame",direction="vertical",style="inside_shallow_frame"};nav.style.width=compact and width-28 or 220
    local view_items={};local chosen=1
    for index,view in ipairs(views) do view_items[index]={"ei-geothermal-ui.view-"..view};if user.view==view then chosen=index end end
    nav.add{type="drop-down",items=view_items,selected_index=chosen,tags=tags("view")}.style.horizontally_stretchable=true
    local filters=nav.add{type="flow",direction=compact and "horizontal" or "vertical"}
    local surface_ids={false};local surface_items={{"ei-geothermal-ui.all-planets"}};local surface_selected=1
    for _,surface in pairs(game.surfaces) do if geology.planet(surface) then
        surface_ids[#surface_ids+1]=surface.index;surface_items[#surface_items+1]=surface.localised_name or {"space-location-name."..geology.planet(surface)}
        if user.filter.surface==surface.index then surface_selected=#surface_items end
    end end
    filters.add{type="drop-down",items=surface_items,selected_index=surface_selected,tags=tags("surface")}.style.width=190
    local group_ids={false};local group_items={{"ei-geothermal-ui.all-groups"}};local group_selected=1
    local state=operations.state()
    if state then for _,id in ipairs(lib.sorted_scalar_keys(state.groups)) do local group=state.groups[id]
        if group.force_index==player.force.index then
            group_ids[#group_ids+1]=id;group_items[#group_items+1]={"",group.name," #",id}
            if user.filter.group==id then group_selected=#group_items end
        end
    end end
    filters.add{type="drop-down",items=group_items,selected_index=group_selected,tags=tags("group")}.style.width=190
    local roles={false,"exploration","wells","conversion","service","containment","biotechnology"}
    local role_items={{"ei-geothermal-ui.all-roles"}};local role_selected=1
    for index=2,#roles do role_items[index]={"ei-geothermal-ui.role-"..roles[index]};if user.filter.role==roles[index] then role_selected=index end end
    nav.add{type="drop-down",items=role_items,selected_index=role_selected,tags=tags("role")}.style.width=190
    if user.filter.field then
        label(nav,{"ei-geothermal-ui.filter-field",user.filter.field})
        button(nav,"clear-field",{"ei-geothermal-ui.clear-field"})
    end
    nav.add{type="checkbox",caption={"ei-geothermal-ui.problems-only"},tooltip={"ei-geothermal-ui.problems-only"},state=user.filter.problem==true,tags=tags("problem")}
    button(nav,"refresh",{"ei-geothermal.refresh"})
    button(nav,"help",{"ei-geothermal-ui.help"})
    button(nav,"overlays",{"ei-geothermal-ui.overlay-options"})
    local pane=content.add{type="scroll-pane",direction="vertical"};pane.style.horizontally_stretchable=true
    pane.style.width=width-(compact and 28 or 256)
    pane.horizontal_scroll_policy="never"
    pane.style.maximal_height=math.max(160,player.display_resolution.height/player.display_scale-(compact and 376 or 166))
    local e={rows={},nav=nav,pane=pane}
    e.heading=label(pane,{"ei-geothermal-ui.view-"..user.view});e.heading.style.font="default-bold"
    e.summary=label(pane,"");e.sample=label(pane,"");e.feedback=label(pane,"")
    local ids=operations.ids(player.force.index,user.filter)
    local viewer={mode="center",force_index=player.force.index,next_tick=tick+60,elements=e,ids=ids,
        surfaces=surface_ids,groups=group_ids,roles=roles,fields={},rows={},page=user.page,view=user.view}
    local known=geology.state().surveys[player.force.index]
    if user.view=="reservoirs" then
        local selected_fields={}
        for _,id in ipairs(viewer.ids) do local record=geology.state().installations[id];if record and record.field_id then selected_fields[record.field_id]=true end end
        local constrained=user.filter.group or user.filter.role or user.filter.problem
        ids={}
        for _,id in ipairs(lib.sorted_scalar_keys(known and known.fields or {})) do
            local field=geology.state().fields[id]
            if field and (not user.filter.surface or field.surface_index==user.filter.surface)
                and (not user.filter.field or user.filter.field==id) and (not constrained or selected_fields[id]) then ids[#ids+1]=id end
        end
    elseif user.view=="containment" then ids=detected(player,user) end
    local pages=math.max(1,math.ceil(#ids/20));user.page=math.max(1,math.min(user.page,pages));viewer.page=user.page
    if #ids==0 then label(pane,{"ei-geothermal-ui.empty-"..user.view}) end
    if user.view=="overview" then
        label(pane,{"ei-geothermal-ui.overview-explanation"})
        button(pane,"show-installations",{"ei-geothermal-ui.inspect-installations"})
        button(pane,"show-reservoirs",{"ei-geothermal-ui.inspect-reservoirs"})
        button(pane,"show-containment",{"ei-geothermal-ui.inspect-containment"})
    end
    for index=(user.page-1)*20+1,math.min(#ids,user.page*20) do
        local id=ids[index];local row=pane.add{type="frame",direction="vertical",style="inside_shallow_frame"};row.style.horizontally_stretchable=true
        local text=label(row,"")
        if user.view=="reservoirs" then
            viewer.fields[#viewer.fields+1]=id
            local controls=row.add{type="flow",direction="horizontal"}
            button(controls,"field",{"ei-geothermal.field-report"},{field=id});button(controls,"map",{"ei-geothermal.map"},{field=id})
            e.rows[#e.rows+1]={kind="field",id=id,label=text}
        elseif user.view=="containment" then
            if id.kind=="rescue" then button(row,"rescue-map",{"ei-geothermal.map"},{entity=id.id})
            else button(row,"colony",{"ei-geothermal.colony-report"},{colony=id.id}) end
            e.rows[#e.rows+1]={kind=id.kind,id=id.id,label=text}
        else
            viewer.rows[#viewer.rows+1]=id
            local controls=row.add{type="flow",direction="horizontal"}
            local check=controls.add{type="checkbox",caption={"ei-geothermal-ui.select"},state=user.selected[id]==true,tags=tags("select",{id=id})}
            button(controls,"inspect",{"ei-geothermal-ui.inspect"},{id=id});button(controls,"entity-map",{"ei-geothermal.map"},{id=id})
            e.rows[#e.rows+1]={kind="installation",id=id,label=text,check=check}
        end
    end
    local navigation=pane.add{type="flow",direction="horizontal"}
    button(navigation,"page",{"ei-geothermal-ui.previous"},{page=user.page-1}).enabled=user.page>1
    label(navigation,{"ei-geothermal-ui.page",user.page,pages,#ids})
    button(navigation,"page",{"ei-geothermal-ui.next"},{page=user.page+1}).enabled=user.page<pages
    if user.view=="reservoirs" then
        local present=false;for _,id in ipairs(ids) do if user.field==id then present=true end end
        user.field=present and user.field or ids[(user.page-1)*20+1]
        if user.field then e.diagram=diagram(player,user.field,pane,tick);viewer.field=user.field end
    elseif user.view=="overview" or user.view=="installations" then
        local select=pane.add{type="flow",direction="horizontal"}
        button(select,"select-page",{"ei-geothermal-ui.select-page"});button(select,"select-all",{"ei-geothermal-ui.select-all"});button(select,"clear",{"ei-geothermal-ui.clear-selection"})
        e.selection=label(pane,"")
        local commands=pane.add{type="flow",direction="horizontal"}
        button(commands,"preview",{"ei-geothermal-ui.start-eligible"},{intent="start"})
        button(commands,"preview",{"ei-geothermal-ui.stop-eligible"},{intent="stop"})
        local rate=pane.add{type="flow",direction="horizontal"}
        e.rate=rate.add{type="textfield",text="100",numeric=true,allow_decimal=false,allow_negative=false};e.rate.style.width=70
        label(rate,{"ei-geothermal-ui.normal-percent"})
        button(rate,"preview",{"ei-geothermal-ui.set-extraction"},{intent="request"})
        e.preview=pane.add{type="frame",direction="vertical",style="inside_shallow_frame"};e.preview.visible=false
        e.preview_text=label(e.preview,"");button(e.preview,"apply-batch",{"ei-geothermal-ui.apply-selection"});button(e.preview,"cancel-batch",{"gui.cancel"})
        label(pane,{"ei-geothermal-ui.group-management"}).style.font="default-bold"
        local target_items=table.deepcopy(group_items);target_items[1]={"ei-geothermal-ui.choose-group"}
        local target_selected=1
        user.group_target=user.group_target or user.filter.group
        for index,id in ipairs(group_ids) do if id==user.group_target then target_selected=index end end
        pane.add{type="drop-down",items=target_items,selected_index=target_selected,tags=tags("group-target")}
        e.name=pane.add{type="textfield",text=user.name_draft or "",tags=tags("group-name")};e.name.style.width=240;e.name.tooltip={"ei-geothermal-ui.group-name-hint"}
        local management=pane.add{type="flow",direction="horizontal"}
        button(management,"create-group",{"ei-geothermal-ui.create-group"})
        button(management,"rename-group",{"ei-geothermal-ui.rename-group"})
        button(management,"delete-group",{"ei-geothermal-ui.delete-group"})
        local membership=pane.add{type="flow",direction="horizontal"}
        button(membership,"add-members",{"ei-geothermal-ui.add-members"})
        button(membership,"remove-members",{"ei-geothermal-ui.remove-members"})
        button(pane,"select-area",{"ei-geothermal-ui.select-area"})
    end
    root.force_auto_center();player.opened=root
    geology.state().viewers[player.index]=viewer;model.refresh(player,viewer,tick)
end

---@param player LuaPlayer
---@param viewer table
---@param tick MapTick
function model.refresh(player,viewer,tick)
    local root=player.gui.screen[ROOT]
    if not root or not root.valid or player.force.index~=viewer.force_index then owners.close(player);return end
    local user=prefs(player);local e=viewer.elements
    local summary=operations.summary(player.force.index,helpers.table_to_json(user.filter),viewer.ids,tick,player.index)
    e.summary.caption=summary and {"ei-geothermal-ui.summary",summary.count,summary.operating,
        string.format("%.2f",summary.output/1e6),string.format("%.2f",summary.sustainable/1e6),string.format("%.2f",summary.electric/1e6)} or {"ei-geothermal-ui.sampling"}
    e.sample.caption=summary and {"ei-geothermal-ui.sample-age",math.floor((tick-summary.tick)/60),
        summary.instrumented>0 and math.floor(summary.stress) or {"ei-geothermal.unresolved"},
        summary.instrumented>0 and tostring(math.floor(summary.condition)).."%" or {"ei-geothermal.unresolved"}} or ""
    for _,row in ipairs(e.rows) do
        if row.kind=="installation" then
            local entry=operations.entry(row.id,player.force.index);local record=geology.state().installations[row.id]
            if entry then
                local state=record and {"ei-geothermal.state-"..presentation.snapshot(player,record,tick).status} or operations.status(entry)
                row.label.caption={"ei-geothermal-ui.installation-row",entry.entity.localised_name,entry.entity.surface.localised_name or {"space-location-name."..geology.planet(entry.entity.surface)},
                    math.floor(entry.entity.position.x),math.floor(entry.entity.position.y),state}
            else row.label.caption={"ei-geothermal-ui.invalid-target"} end
            row.check.state=user.selected[row.id]==true
        elseif row.kind=="field" then
            local field=presentation.field(player.force,geology.state().fields[row.id],tick)
            row.label.caption=field and {"ei-geothermal.dashboard-field",field.id,{"space-location-name."..field.planet},
                field.confirmed and {"ei-geothermal.confirmed"} or {"ei-geothermal.estimated"},string.format("%.2f",field.sustainable/1e6)} or {"ei-geothermal.unresolved"}
        elseif row.kind=="rescue" then
            local encased=storage.ei.mantle_bloom.encasements[row.id]
            row.label.caption=encased and lib.entity_check(encased.entity) and {"ei-geothermal-ui.rescue-row",encased.entity.localised_name,math.max(0,math.ceil(((encased.deadline or tick)-tick)/60))} or {"ei-geothermal-ui.rescue-cleared"}
        elseif row.kind=="colony" then
            local colony=storage.ei.mantle_bloom.colonies[row.id]
            row.label.caption=colony and {"ei-geothermal.colony-summary",colony.id,config.bloom_stage(colony.biomass),math.floor(colony.biomass),colony.occupied,colony.organ_count,colony.mobile_count,lib.table_size and lib.table_size(colony.roots) or #lib.sorted_scalar_keys(colony.roots)} or {"ei-geothermal.colony-cleared"}
        end
    end
    if e.selection then e.selection.caption={"ei-geothermal-ui.selection-count",#selected_ids(user.selected)} end
    local batch=user.batch and operations.state().batches[user.batch]
    if batch and batch.force_index==player.force.index then
        local details={"ei-geothermal-ui.batch-progress",batch.completed,batch.total,batch.applied}
        local text={"",details}
        for _,reason in ipairs(lib.sorted_scalar_keys(batch.results)) do text[#text+1]={"ei-geothermal-ui.batch-reason",{"ei-geothermal-ui."..reason},batch.results[reason]} end
        e.feedback.caption=text
    end
    local field=viewer.field and presentation.field(player.force,geology.state().fields[viewer.field],tick)
    if field and e.diagram and e.diagram.budget then
        local d=e.diagram
        d.budget.caption={"ei-geothermal-ui.diagram-budget",string.format("%.2f",field.sustainable/1e6),field.confirmed and string.format("%.2f",field.output/1e6) or {"ei-geothermal.unresolved"}}
        d.reserve.visible=field.confirmed
        if field.confirmed then d.reserve.value=lib.clamp(field.reserve/math.max(1,field.capacity),0,1) end
        d.capacity.caption=field.confirmed and {"ei-geothermal-ui.reserve-values",string.format("%.2f",field.reserve/1e9),string.format("%.2f",field.capacity/1e9),math.floor(field.reserve/math.max(1,field.capacity)*100)} or {"ei-geothermal.report-test-bore"}
        d.status.caption=field.confirmed and {"ei-geothermal.dashboard-operation",math.floor(field.reserve/math.max(1,field.capacity)*100),string.format("%.2f",field.output/1e6),math.floor(field.stress),field.damage} or ""
        for index,layer in ipairs(field.layers) do d.layers[index].caption={"ei-geothermal.layer-report",{"ei-geothermal.layer-"..layer.id},layer.depth or {"ei-geothermal.unresolved"},layer.power and string.format("%.2f",layer.power/1e6) or {"ei-geothermal.unresolved"}} end
        d.limits.caption=field.limit and {"ei-geothermal.field-limits",field.limit,field.absolute or {"ei-geothermal.unresolved"},field.biological==false and {"ei-geothermal.none-detected"} or field.biological or {"ei-geothermal.unresolved"}} or {"ei-geothermal.report-tomography"}
    end
end

---@param event table
---@return boolean
function model.on_action(event)
    local element=event.element
    if not element or not element.valid or not element.tags.center then return false end
    local player=game.get_player(event.player_index);if not player then return true end
    local viewer=geology.state().viewers[player.index]
    if not viewer or viewer.mode~="center" or viewer.force_index~=player.force.index then owners.close(player);return true end
    local user=prefs(player);local tag=element.tags;local action=tag.action;local e=viewer.elements
    if action=="close" then owners.close(player);return true end
    if action=="help" then remote.call("informatron","informatron_open_to_page",{player_index=player.index,interface="exotic-industries-informatron",page_name="geothermal"});return true end
    if action=="view" then user.view=views[element.selected_index];user.page=1
    elseif action=="show-installations" then user.view="installations";user.page=1
    elseif action=="show-reservoirs" then user.view="reservoirs";user.page=1
    elseif action=="show-containment" then user.view="containment";user.page=1
    elseif action=="surface" then user.filter.surface=viewer.surfaces[element.selected_index] or nil;user.page=1;user.selected={}
    elseif action=="group" then user.filter.group=viewer.groups[element.selected_index] or nil;user.page=1;user.selected={}
    elseif action=="group-target" then user.group_target=viewer.groups[element.selected_index] or nil;return true
    elseif action=="role" then user.filter.role=viewer.roles[element.selected_index] or nil;user.page=1;user.selected={}
    elseif action=="problem" then user.filter.problem=element.state;user.page=1;user.selected={}
    elseif action=="page" then user.page=tag.page
    elseif action=="field" then user.field=tag.field
    elseif action=="field-installations" then user.filter.field=tag.field;user.view="installations";user.page=1;user.selected={}
    elseif action=="clear-field" then user.filter.field=nil;user.page=1;user.selected={}
    elseif action=="select" then user.selected[tag.id]=element.state or nil;model.refresh(player,viewer,event.tick);return true
    elseif action=="select-page" or action=="select-all" then
        for _,id in ipairs(action=="select-page" and viewer.rows or viewer.ids) do user.selected[id]=true end
        model.refresh(player,viewer,event.tick);return true
    elseif action=="clear" then user.selected={};model.refresh(player,viewer,event.tick);return true
    elseif action=="inspect" or action=="entity-map" then
        local entry=operations.entry(tag.id,player.force.index)
        if entry then if action=="inspect" then owners.inspect(player,entry.entity,event.tick) else owners.map_entity(player,entry.entity,event.tick) end end
        return true
    elseif action=="map" then owners.map_field(player,tag.field,event.tick);return true
    elseif action=="pin" or action=="plan" or action=="overlays" then
        owners.visual(player,action,tag.field,event.tick);return true
    elseif action=="colony" then
        local colony=storage.ei.mantle_bloom and storage.ei.mantle_bloom.colonies[tag.colony]
        if colony then owners.colony(player,colony.origin,game.surfaces[colony.surface_index],event.tick) end
        return true
    elseif action=="rescue-map" then
        local encased=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[tag.entity]
        if encased and lib.entity_check(encased.entity) and encased.entity.force==player.force then owners.map_entity(player,encased.entity,event.tick) end
        return true
    elseif action=="preview" then
        local ids=selected_ids(user.selected);local counts={};local eligible=0
        for _,id in ipairs(ids) do
            local reason=not operations.entry(id,player.force.index) and "invalid-target" or operations.eligibility(geology.state().installations[id],tag.intent,player.force.index)
            if reason then counts[reason]=(counts[reason] or 0)+1 else eligible=eligible+1 end
        end
        local value=lib.clamp_number(e.rate.text,0,100,100)/100;e.rate.text=tostring(value*100)
        viewer.preview={ids=ids,action=tag.intent,value=value}
        local command=tag.intent=="request" and {"ei-geothermal-ui.preview-request",value*100} or {"ei-geothermal-ui.preview-"..tag.intent}
        local text={"",command,"\n",{"ei-geothermal-ui.preview-counts",#ids,eligible}}
        for _,reason in ipairs(lib.sorted_scalar_keys(counts)) do text[#text+1]={"ei-geothermal-ui.batch-reason",{"ei-geothermal-ui."..reason},counts[reason]} end
        e.preview_text.caption=text;e.preview.visible=true;e.pane.scroll_to_element(e.preview,"top-third");return true
    elseif action=="cancel-batch" then viewer.preview=nil;e.preview.visible=false;return true
    elseif action=="apply-batch" then
        if viewer.preview then
            local preview=viewer.preview;local batch=operations.submit(player,preview.ids,preview.action,preview.value,event.tick)
            user.batch=batch and batch.id;viewer.preview=nil;e.preview.visible=false
        end
        model.refresh(player,viewer,event.tick);return true
    elseif action=="create-group" or action=="rename-group" then
        if action=="rename-group" and not operations.group(player.force.index,user.group_target) then e.feedback.caption={"ei-geothermal-ui.choose-group"};return true end
        local group,reason=operations.edit_group(player.force.index,action=="rename-group" and user.group_target or nil,e.name.text,action=="create-group" and user.selected or nil)
        if reason then e.feedback.caption={"ei-geothermal-ui."..reason};return true end
        user.group_target=group.id;user.page=1
    elseif action=="delete-group" then
        if not operations.group(player.force.index,user.group_target) then e.feedback.caption={"ei-geothermal-ui.choose-group"};return true end
        operations.edit_group(player.force.index,user.group_target,nil,nil,true)
        if user.filter.group==user.group_target then user.filter.group=nil end
        user.group_target=nil;user.page=1
    elseif action=="add-members" or action=="remove-members" then
        local members={};for id in pairs(user.selected) do members[id]=action=="add-members" end
        if not operations.group(player.force.index,user.group_target) then e.feedback.caption={"ei-geothermal-ui.choose-group"};return true end
        operations.edit_group(player.force.index,user.group_target,nil,members);user.selected={}
    elseif action=="select-area" then
        local group=operations.group(player.force.index,user.group_target)
        if group then owners.select_group(player,group.id,event.tick) else e.feedback.caption={"ei-geothermal-ui.choose-group"} end
        return true
    elseif action=="group-name" then user.name_draft=element.text;return true
    end
    model.open(player,event.tick)
    return true
end

---@param event table
function model.on_display_changed(event)
    local player=game.get_player(event.player_index);local viewer=geology.state().viewers[event.player_index]
    if player and viewer and viewer.mode=="center" then model.open(player,event.tick) end
end

return model
