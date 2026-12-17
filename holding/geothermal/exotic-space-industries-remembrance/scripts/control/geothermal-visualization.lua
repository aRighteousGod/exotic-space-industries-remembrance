--==============================================================================
-- ESIR FILE MAP
-- owns: player-scoped geothermal overlays and read-only placement assessment
-- loaded_by: scripts/control/geothermal-gui.lua
-- cadence: cursor/position/lifecycle events; active overlays refresh at 60 ticks
-- forwarded_events: configure, on_action, on_cursor, on_position, on_selected, on_context, open, tool, pin, clear, tick, assess
-- storage_roots: storage.ei.geothermal.visualization
-- gui_ids: ei-geothermal-overlay-options, ei-geothermal-hazard-inspection-1, ei-geothermal-hazard-inspection-2, ei-geothermal-hazard-omitted
-- remote_interfaces: none
-- rebuild_on: player overlay intent or known-field changes
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local operations=require("scripts/control/geothermal-operations")
local presentation=require("scripts/control/geothermal-presentation")
local hazards=require("scripts/control/geothermal-hazards")
local scheduler=require("lib/runtime-scheduler")
local lib=require("lib/lib")
local model={}
local owners={}
local GUI="ei-geothermal-console"
local ROOT="ei-geothermal-overlay-options"
local layers={"extent","wells","spacing","faults","coverage","heat","hazards"}
local machines={"boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig","production-wellhead","reinjection-wellhead","sealed-loop-head","heat-export-head"}
local support_names={"ei-geothermal-service-skid","ei-geothermal-quench-assembly","ei-geothermal-containment-pylon"}
local well_names={"ei-geothermal-production-wellhead","ei-geothermal-reinjection-wellhead","ei-geothermal-sealed-loop-head","ei-geothermal-heat-export-head"}
for _,name in ipairs{"boring-rig","advanced-boring-rig","thermal-lance-rig","abyssal-boring-rig"} do well_names[#well_names+1]="ei-geothermal-"..name end

-- Candidate cells are an existing spatial index. Reading nine neighbouring
-- cells never admits new geology and does not scale with explored map size.
---@param player LuaPlayer
---@param position MapPosition
---@return GeothermalField[]
local function nearby_fields(player,position)
    local root=storage.ei and storage.ei.geothermal
    local known=root and root.surveys[player.force.index]
    local result={};if not known then return result end
    local cx,cy=math.floor(position.x/config.cell_size),math.floor(position.y/config.cell_size)
    for x=cx-1,cx+1 do for y=cy-1,cy+1 do
        local id=player.surface.index..":"..x..":"..y
        local field=root.fields[id]
        if field and known.fields[id] then result[#result+1]=field end
    end end
    return result
end

---@param player LuaPlayer
---@param position MapPosition
---@param radius number
---@param names string[]
---@param limit integer
---@return LuaEntity[]
local function nearby_entities(player,position,radius,names,limit)
    local found=player.surface.find_entities_filtered{position=position,radius=radius,name=names,force=player.force,limit=limit}
    table.sort(found,function(a,b) return a.unit_number<b.unit_number end)
    return found
end

---@param context table
function model.configure(context) owners=context end

---@return table
local function state()
    local root=geology.state()
    root.visualization=root.visualization or {players={},queue=scheduler.ensure_deadline_queue()}
    return root.visualization
end

---@param player LuaPlayer
---@return table
local function prefs(player)
    local s=state();local p=s.players[player.index]
    if not p then p={auto=true,layers={extent=true,wells=true,spacing=true,faults=true,coverage=true,heat=true},objects={},proposed=5};s.players[player.index]=p end
    if p.layers.hazards==nil then p.layers.hazards=false end
    return p
end

---@param player_index uint
function model.clear(player_index)
    local root=storage.ei and storage.ei.geothermal;local s=root and root.visualization
    local p=s and s.players[player_index];if not p then return end
    for _,object in ipairs(p.objects) do if object.valid then object.destroy() end end
    for _,panel in ipairs(p.panels or {}) do if panel.valid then panel.destroy() end end
    p.panels={}
    p.objects={};scheduler.deadline_remove(s.queue,player_index)
end

---@param player LuaPlayer
---@param p table
---@param kind string
---@param specification table
---@param modes string[]?
local function draw(player,p,kind,specification,modes)
    for _,mode in ipairs(modes or {"game","chart"}) do
        if #p.objects>=510 then p.omitted=true;return end
        local spec=table.deepcopy(specification);spec.players={player.index};spec.surface=player.surface;spec.render_mode=mode
        p.objects[#p.objects+1]=rendering[kind](spec)
    end
end

---@param player LuaPlayer
---@param tick MapTick
local function enqueue(player,tick)
    local queue=state().queue
    local index=queue.indices[player.index]
    local due=index and queue.nodes[index].due
    scheduler.deadline_put(queue,player.index,math.min(due or tick+1,tick+1))
end

---@param player LuaPlayer
---@param p table
---@param row table
local function inspection(player,p,row)
    local entity=row.entity
    if player.opened_gui_type~=defines.gui_type.entity or player.opened~=entity then return end
    local types=defines.relative_gui_type
    local anchors
    if entity.type=="assembling-machine" then anchors={types.assembling_machine_gui,types.assembling_machine_select_recipe_gui}
    elseif entity.type=="logistic-container" then anchors={types.container_gui}
    else
        local kind=types[entity.type:gsub("-","_").."_gui"]
        if kind then anchors={kind} end
    end
    p.panels={}
    for index=1,anchors and #anchors or 1 do
        local spec={type="frame",name="ei-geothermal-hazard-inspection-"..index,direction="vertical",caption={"ei-geothermal-ui.layer-hazards"}}
        if anchors then spec.anchor={gui=anchors[index],position=defines.relative_gui_position.right} end
        local panel=(anchors and player.gui.relative or player.gui.screen).add(spec)
        panel.style.width=300
        local label=panel.add{type="label",caption=row.text};label.style.single_line=false;label.style.maximal_width=270
        if p.threat_omitted then
            local notice=panel.add{type="label",caption={"ei-geothermal-ui.hazard-omitted"}}
            notice.style.single_line=false;notice.style.maximal_width=270
        end
        if not anchors then panel.location={8,math.max(80,player.display_resolution.height/player.display_scale-180)} end
        p.panels[#p.panels+1]=panel
    end
end

---@param player LuaPlayer
---@param tick MapTick
local function render(player,tick)
    local p=prefs(player);model.clear(player.index);p.omitted=false;p.threat_count=0
    if not player.connected then return end
    if p.force and p.force~=player.force.index then p.pinned=nil;p.plan=nil;p.sample=nil end
    p.force=player.force.index
    local root=geology.state();local known=root.surveys[player.force.index]
    -- Resolve at admission, after nested native GUI close/open events finish.
    -- This also supports inspected non-geothermal machinery without survey data.
    local viewer=root.viewers[player.index]
    local record=viewer and root.installations[viewer.installation]
    local selected=player.opened_gui_type==defines.gui_type.entity and lib.get_valid_entity(player.opened)
        or record and lib.get_valid_entity(record.entity) or lib.get_valid_entity(player.selected)
    local rows,omitted=hazards.collect(player,selected,p.layers.hazards,tick)
    p.threat_count=#rows;p.omitted=omitted;p.threat_omitted=omitted
    for _,row in ipairs(rows) do
        local position=row.entity.position
        draw(player,p,"draw_rectangle",{left_top={position.x-1.2,position.y-1.2},right_bottom={position.x+1.2,position.y+1.2},
            width=row.kind=="rescue" and 4 or 2,color={1,0.8,0.4},filled=false})
        local inspected=player.opened_gui_type==defines.gui_type.entity and player.opened==row.entity
        local text=row.priority==0 and row.text or (row.kind=="rescue" or row.kind=="contact")
            and {"ei-geothermal-ui.hazard-short-"..row.kind,row.seconds,row.stage}
        if text and not inspected then
            draw(player,p,"draw_text",{target={position.x,position.y-2},text=text,color={1,0.95,0.8},
                alignment="center",scale=0.85,scale_with_zoom=true},{"game"})
        end
        if row.priority==0 and (row.kind=="contact" or row.kind=="rescue") then inspection(player,p,row) end
    end
    local contextual=#rows>0
    local geological=(p.held or p.pinned) and known
    local fields={};local anchor=player.position
    for _,field in ipairs(geological and nearby_fields(player,anchor) or {}) do
        if field.id==p.pinned or lib.is_within_range_squared(anchor,field.position,384^2) then
            fields[#fields+1]=field
        end
    end
    table.sort(fields,function(a,b)
        if a.id==p.pinned or b.id==p.pinned then return a.id==p.pinned and b.id~=p.pinned end
        local da=(a.position.x-anchor.x)^2+(a.position.y-anchor.y)^2
        local db=(b.position.x-anchor.x)^2+(b.position.y-anchor.y)^2
        return da==db and a.id<b.id or da<db
    end)
    local shown={};local well_count=0
    for index=1,math.min(8,#fields) do
        local field=fields[index];local view=presentation.field(player.force,field,tick);shown[field.id]=true
        local color=view.confidence>=3 and {0.95,0.64,0.18,0.7} or {0.6,0.7,0.8,0.5}
        if p.layers.extent then draw(player,p,"draw_circle",{target=view.position,radius=view.radius,color=color,width=view.confidence>=3 and 3 or 1,filled=false,draw_on_ground=true}) end
        if p.layers.heat then
            draw(player,p,"draw_text",{target={view.position.x,view.position.y-4},text={"ei-geothermal-ui.overlay-field",view.id,
                view.confirmed and tostring(math.floor(view.reserve/math.max(1,view.capacity)*100)).."%" or {"ei-geothermal.estimated"},string.format("%.1f",view.sustainable/1e6)},color={1,0.85,0.5},alignment="center",scale=player.display_scale,scale_with_zoom=true})
        end
        if p.layers.faults and view.faults then
            for _,fault in ipairs(view.faults) do
                draw(player,p,"draw_line",{from={view.position.x-fault.x*view.radius,view.position.y-fault.y*view.radius},to={view.position.x+fault.x*view.radius,view.position.y+fault.y*view.radius},width=3,color={0.9,0.3,0.5,0.65},draw_on_ground=true})
            end
        end
        local visible_wells=nearby_entities(player,field.position,field.radius,well_names,65)
        if #visible_wells>64 then p.omitted=true end
        for _,entity in ipairs(visible_wells) do
            local id=entity.unit_number
            local record=root.installations[id]
            if record and record.field_id==field.id and lib.entity_check(record.entity) and record.entity.force==player.force then
                if well_count>=64 then p.omitted=true;break end
                well_count=well_count+1
                if p.layers.wells then
                    draw(player,p,"draw_circle",{target=record.entity.position,radius=2,width=2,color={0.3,0.9,1,0.8},filled=false})
                    local pair=record.pair and root.installations[record.pair]
                    if config.producers[record.kind] and pair and lib.entity_check(pair.entity) and pair.entity.force==player.force and pair.pair==id then
                        draw(player,p,"draw_line",{from=record.entity.position,to=pair.entity.position,width=2,color={0.3,0.9,1,0.8},draw_on_ground=true})
                    end
                end
                if p.layers.spacing and view.confidence>=3 and (config.producers[record.kind] or record.kind=="reinjection-wellhead") then
                    for _,band in ipairs{{24,{1,0.25,0.3,0.5}},{48,{1,0.75,0.25,0.5}},{128,{0.3,0.8,1,0.35}}} do
                        draw(player,p,"draw_circle",{target=record.entity.position,radius=band[1],width=1,color=band[2],filled=false,draw_on_ground=true})
                    end
                end
            end
        end
    end
    if geological and p.layers.coverage then
        local count=0
        for _,entity in ipairs(nearby_entities(player,anchor,256,support_names,17)) do
                if count>=16 then p.omitted=true;break end
                count=count+1
                draw(player,p,"draw_circle",{target=entity.position,radius=16,width=1,color={0.7,0.6,1,0.5},filled=false,draw_on_ground=true})
        end
    end
    if geological and p.sample and p.sample.surface==player.surface.index then
        draw(player,p,"draw_circle",{target=p.sample.position,radius=2,width=3,color={1,1,1},filled=false})
    end
    p.last_position={x=anchor.x,y=anchor.y};p.surface=player.surface.index
    p.omitted=p.omitted or #fields>8
    if p.omitted then
        if p.threat_omitted then
            -- Inspection already includes this advice. Otherwise keep it at UI
            -- scale, away from world countdowns, using the same panel lifetime.
            if #p.panels==0 and player.opened==nil and player.opened_gui_type==defines.gui_type.none then
                local width=math.min(340,player.display_resolution.width/player.display_scale-16)
                local panel=player.gui.screen.add{type="frame",name="ei-geothermal-hazard-omitted",direction="vertical"}
                panel.style.width=width
                local label=panel.add{type="label",caption={"ei-geothermal-ui.hazard-omitted"}}
                label.style.single_line=false;label.style.maximal_width=width-24
                -- Screen locations use physical pixels; style widths use UI units.
                local scale=player.display_scale
                panel.location={math.floor(8*scale),math.max(math.floor(80*scale),math.floor(player.display_resolution.height-132*scale))}
                p.panels[#p.panels+1]=panel
            end
        else
            -- Reserved room keeps geological notices within the object cap.
            p.objects[#p.objects+1]=rendering.draw_text{surface=player.surface,players={player.index},render_mode="game",
                target={anchor.x,anchor.y+3},text={"ei-geothermal-ui.overlay-omitted"},
                color={1,1,1},alignment="center",scale=0.8,scale_with_zoom=true}
        end
    end
    if p.held or p.pinned or p.layers.hazards or contextual then scheduler.deadline_put(state().queue,player.index,tick+60) end
end

-- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#threat-presentation
---@param event table
function model.on_context(event)
    local root=storage.ei and storage.ei.geothermal
    if not root then return end
    local bloom=storage.ei.mantle_bloom
    local s=root.visualization
    local p=s and s.players[event.player_index]
    -- Native anchors identify a GUI kind, not a machine. Remove stale text
    -- immediately on replacement/close; only recreation needs queue admission.
    if p then
        for _,panel in ipairs(p.panels or {}) do if panel.valid then panel.destroy() end end
        p.panels={}
    end
    if not p and not (bloom and next(bloom.colonies)) then return end
    local player=game.get_player(event.player_index);if not player then return end
    prefs(player)
    enqueue(player,event.tick)
end

---@param player LuaPlayer
---@param position MapPosition
---@param proposed string
---@param tick MapTick
---@return table
function model.assess(player,position,proposed,tick)
    local root=storage.ei and storage.ei.geothermal
    local result={position=position,surface=player.surface.index,proposed=proposed,service=0,quench=0,pylons=0,buildable=false}
    if not config.roles[proposed] then return result end
    result.buildable=player.surface.can_place_entity{name=proposed,position=position,force=player.force}
    for _,field in ipairs(nearby_fields(player,position)) do
        local view=presentation.field(player.force,field,tick)
        if view and lib.is_within_range_squared(position,view.position,view.radius^2) then
            result.field=view;break
        end
    end
    local field=result.field
    if field and field.confidence>=3 then
        local physical=root.fields[field.id]
        local counterpart=proposed=="ei-geothermal-production-wellhead" and "reinjection-wellhead" or proposed=="ei-geothermal-reinjection-wellhead" and "production-wellhead"
        local candidates=counterpart and nearby_entities(player,position,128,{"ei-geothermal-"..counterpart},257) or {}
        result.incomplete=#candidates>256
        for index,entity in ipairs(candidates) do
            if index>256 then break end
            local id=entity.unit_number
            local other=root.installations[id]
            local compatible=proposed=="ei-geothermal-reinjection-wellhead" and other and other.kind=="production-wellhead" or proposed=="ei-geothermal-production-wellhead" and other and other.kind=="reinjection-wellhead"
            if compatible and other.field_id==physical.id and not other.pair and lib.entity_check(other.entity) and other.entity.force==player.force then
                local distance=math.sqrt((position.x-other.entity.position.x)^2+(position.y-other.entity.position.y)^2)
                if distance<=128 and (not result.distance or distance<result.distance) then result.distance=distance;result.candidate=id;result.multiplier=config.spacing(distance) end
            end
        end
        for _,fault in ipairs(field.faults) do
            if math.abs((position.x-field.position.x)*fault.y-(position.y-field.position.y)*fault.x)<5 then result.fault=true end
        end
    end
    for _,entity in ipairs(nearby_entities(player,position,16,support_names,256)) do
        local id=entity.unit_number
        if lib.is_within_range_squared(position,entity.position,16^2) then
            local record=root.installations[id]
            if entity.name=="ei-geothermal-service-skid" then result.service=result.service+1
            elseif record and record.enabled and lib.entity_check(record.pump) and record.pump.energy>=10000 then
                if record.kind=="quench-assembly" and (record.quench_until or 0)>=tick then result.quench=result.quench+1 end
                if record.kind=="containment-pylon" and record.state=="containment-active" and (record.membrane_until or 0)>tick then result.pylons=result.pylons+1 end
            end
        end
    end
    return result
end

---@param player LuaPlayer
---@param tick MapTick
function model.open(player,tick)
    if player.gui.screen[ROOT] then player.gui.screen[ROOT].destroy() end
    owners.close(player);player.opened=nil
    local p=prefs(player)
    local root=player.gui.screen.add{type="frame",name=ROOT,direction="vertical",caption={"ei-geothermal-ui.overlay-options"}}
    root.style.width=math.min(460,player.display_resolution.width/player.display_scale-40)
    local body=root.add{type="scroll-pane",direction="vertical"};body.style.maximal_height=math.max(180,player.display_resolution.height/player.display_scale-160)
    local function tag(action,extra) local t=extra or {};t.parent_gui=GUI;t.visual=true;t.action=action;return t end
    body.add{type="checkbox",caption={"ei-geothermal-ui.automatic-guidance"},state=p.auto,tags=tag("auto")}
    for _,layer in ipairs(layers) do body.add{type="checkbox",caption={"ei-geothermal-ui.layer-"..layer},state=p.layers[layer],tags=tag("layer",{layer=layer})} end
    local legend=body.add{type="label",caption={"ei-geothermal-ui.overlay-legend"}};legend.style.single_line=false;legend.style.maximal_width=410
    local items={};for _,name in ipairs(machines) do items[#items+1]={"entity-name.ei-geothermal-"..name} end
    body.add{type="drop-down",items=items,selected_index=p.proposed,tags=tag("proposed")}
    body.add{type="button",caption={"ei-geothermal-ui.assess-location"},tags=tag("tool")}
    if p.sample then
        local sample=p.sample;local f=sample.field
        local text={"",{"ei-geothermal-ui.assessment",sample.position.x,sample.position.y,sample.buildable and {"ei-geothermal-ui.buildable"} or {"ei-geothermal-ui.not-buildable"}},
            f and {"ei-geothermal-ui.assessment-field",f.id,f.confidence>=3 and {"ei-geothermal.confirmed"} or {"ei-geothermal.estimated"},f.layers[1].depth or {"ei-geothermal.unresolved"}} or {"ei-geothermal-ui.assessment-unknown"},
            sample.incomplete and {"ei-geothermal-ui.assessment-incomplete"} or sample.distance and {"ei-geothermal.spacing-prediction",string.format("%.1f",sample.distance),math.floor(sample.multiplier*100)} or {"ei-geothermal.spacing-no-pair"},
            {"ei-geothermal-ui.assessment-coverage",sample.service,sample.quench,sample.pylons},
            {"ei-geothermal-ui."..(sample.fault and "assessment-fault" or "assessment-no-fault")}}
        local result=body.add{type="label",caption=text};result.style.single_line=false;result.style.maximal_width=410
    end
    if p.omitted then local omitted=body.add{type="label",caption={"ei-geothermal-ui.overlay-omitted"}};omitted.style.single_line=false;omitted.style.maximal_width=410 end
    body.add{type="button",caption={"ei-geothermal-ui.clear-overlays"},tags=tag("clear")}
    local footer=root.add{type="flow",direction="horizontal"}
    footer.add{type="button",caption={"ei-geothermal-ui.control-center"},tags=tag("center")}
    footer.add{type="button",caption={"gui.close"},tags=tag("close")}
    root.force_auto_center();player.opened=root
end

---@param player LuaPlayer
---@param group integer?
---@param tick MapTick
function model.tool(player,group,tick)
    if not player.clear_cursor() then player.print{"ei-geothermal-ui.clear-cursor"};return end
    if not player.cursor_stack then return end
    local p=prefs(player);p.plan={group=group,force=player.force.index}
    owners.close(player);if player.gui.screen[ROOT] then player.gui.screen[ROOT].destroy() end;player.opened=nil
    player.cursor_stack.set_stack{name=group and "ei-geothermal-group-tool" or "ei-geothermal-planning-tool",count=1}
    player.print{group and "ei-geothermal-ui.group-area-help" or "ei-geothermal-ui.planning-help"}
end

---@param player LuaPlayer
---@param field_id string
---@param tick MapTick
function model.pin(player,field_id,tick)
    local field=presentation.field(player.force,geology.state().fields[field_id],tick)
    if not field then return end
    local p=prefs(player)
    owners.map_field(player,field_id,tick)
    p.pinned=field_id;p.force=player.force.index;enqueue(player,tick)
end

---@param event table
function model.on_cursor(event)
    local player=game.get_player(event.player_index);if not player then return end
    local stack=player.cursor_stack;local ghost=player.cursor_ghost
    local name=stack and stack.valid_for_read and stack.name or ghost and ghost.name
    local root=storage.ei and storage.ei.geothermal
    if not (name and config.roles[name]) and not (root and root.visualization and root.visualization.players[player.index]) then return end
    local p=prefs(player)
    p.held=p.auto and name and config.roles[name] and config.roles[name]~="conversion" and name or nil
    if name~="ei-geothermal-planning-tool" and name~="ei-geothermal-group-tool" then p.plan=nil end
    enqueue(player,event.tick)
end

---@param event table
function model.on_position(event)
    local root=storage.ei and storage.ei.geothermal;local s=root and root.visualization
    local p=s and s.players[event.player_index];if not p then return end
    local player=game.get_player(event.player_index);if not player then return end
    if p.surface~=player.surface.index then
        p.pinned=nil;p.sample=nil;p.surface=player.surface.index;enqueue(player,event.tick)
        if player.gui.screen[ROOT] then model.open(player,event.tick) end
    elseif not (p.held or p.pinned or p.layers.hazards) then return
    elseif not p.last_position or not lib.is_within_range_squared(player.position,p.last_position,16^2) then enqueue(player,event.tick) end
end

---@param event table
---@return boolean
function model.on_selected(event)
    if event.item~="ei-geothermal-planning-tool" and event.item~="ei-geothermal-group-tool" then return false end
    local player=game.get_player(event.player_index);if not player then return true end
    local p=prefs(player);if not p.plan or p.plan.force~=player.force.index then return true end
    if p.plan.group then
        local members={};local include=event.name~=defines.events.on_player_alt_selected_area
        for _,entity in ipairs(event.entities) do if lib.entity_check(entity) and entity.force==player.force and config.roles[entity.name] then
            operations.register(entity);members[entity.unit_number]=include
        end end
        operations.edit_group(player.force.index,p.plan.group,nil,members)
        player.print{"ei-geothermal-ui.group-area-updated",#lib.sorted_scalar_keys(members)}
    else
        local area=event.area;local position={x=math.floor((area.left_top.x+area.right_bottom.x)/2)+0.5,y=math.floor((area.left_top.y+area.right_bottom.y)/2)+0.5}
        p.sample=model.assess(player,position,"ei-geothermal-"..machines[p.proposed],event.tick)
        if p.sample.field then p.pinned=p.sample.field.id end
        enqueue(player,event.tick);model.open(player,event.tick)
    end
    return true
end

---@param event table
---@return boolean
function model.on_action(event)
    local e=event.element;if not e or not e.valid or not e.tags.visual then return false end
    local player=game.get_player(event.player_index);if not player then return true end
    local p=prefs(player);local action=e.tags.action
    if action=="auto" then p.auto=e.state;model.on_cursor(event)
    elseif action=="layer" and p.layers[e.tags.layer]~=nil then p.layers[e.tags.layer]=e.state;enqueue(player,event.tick)
    elseif action=="proposed" then p.proposed=e.selected_index;p.sample=nil;model.open(player,event.tick)
    elseif action=="tool" then model.tool(player,nil,event.tick)
    elseif action=="clear" then p.pinned=nil;p.held=nil;p.sample=nil;p.layers.hazards=false;model.clear(player.index)
    elseif action=="center" then player.gui.screen[ROOT].destroy();owners.center(player,event.tick)
    elseif action=="close" then player.gui.screen[ROOT].destroy();player.opened=nil end
    return true
end

---@param tick MapTick
function model.tick(tick)
    local root=storage.ei and storage.ei.geothermal;local s=root and root.visualization
    if not s then return end
    for _=1,2 do
        local id=scheduler.deadline_pop_due(s.queue,tick);if not id then break end
        local player=game.get_player(id)
        if player and player.connected then render(player,tick) else model.clear(id) end
    end
end

return model
