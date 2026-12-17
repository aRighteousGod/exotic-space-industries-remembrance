--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal monitoring index, force groups and bounded routine commands
-- loaded_by: scripts/control/geothermal.lua, scripts/control/geothermal-gui.lua
-- cadence: lifecycle events; at most 32 queued records per dispatcher tick
-- forwarded_events: initialize, state, status, register, remove, entry, touch, group, edit_group, ids, eligibility, command, submit, release_summary, summary, tick, merge_forces, remove_surface
-- storage_roots: storage.ei.geothermal.operations
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: module schema admission only
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local wells=require("scripts/control/geothermal-wells")
local lib=require("lib/lib")
local scheduler=require("lib/runtime-scheduler")
local presentation=require("scripts/control/geothermal-presentation")
local model={}
local prefix="ei-geothermal-"
local native_status_names={}
for name,value in pairs(defines.entity_status) do native_status_names[value]=name:gsub("_","-") end
local working_states={operating=true,drilling=true,reinjection=true,surveying=true,contained=true,
    servicing=true,["containment-active"]=true,["quench-ready"]=true,["capturing-vent"]=true}

---@param entry GeothermalMonitor
---@return LocalisedString, boolean
function model.status(entry)
    local record=geology.state().installations[entry.id]
    if record then
        local name=presentation.status(record)
        return {"ei-geothermal.state-"..name},working_states[name]==true
    end
    local entity=entry.entity
    local status=entity.status
    local working=status==defines.entity_status.working or status==defines.entity_status.normal
        or entity.type=="generator" and entity.energy_generated_last_tick>0
    return {"entity-status."..(native_status_names[status] or "normal")},working
end

---@class GeothermalMonitor
---@field id uint
---@field entity LuaEntity
---@field force_index uint
---@field surface_index uint
---@field role string
---@field revision integer Explicit operator intent; stale queued work cannot overwrite it.
---@field revisions table<string,integer> Independent running and extraction intent revisions.
---@field registration uint64 Native destruction registration for this canonical body.

---@class GeothermalGroup
---@field id integer
---@field force_index uint
---@field name string
---@field members table<uint,boolean>

---@class GeothermalBatch
---@field id integer
---@field force_index uint
---@field player_index uint
---@field action string
---@field value number?
---@field total integer
---@field completed integer
---@field applied integer
---@field results table<string,integer>
---@field tick MapTick

---@class GeothermalOperations
---@field version integer
---@field entries table<uint,GeothermalMonitor>
---@field groups table<integer,GeothermalGroup>
---@field batches table<integer,GeothermalBatch>
---@field completed_receipts table<uint,integer[]> At most ten completed IDs per force.
---@field summaries table<string,table>
---@field queue table
---@field next_id integer
---@field summary_epoch integer Roster or group mutation invalidates pending aggregates.
---@field destruction table<uint64,uint>
---@field viewer_summary table<uint,string>?
---@field viewer_selection table<uint,table>?

---@return GeothermalOperations?
function model.state()
    local root=storage.ei and storage.ei.geothermal
    return root and root.operations
end

---@param batch GeothermalBatch
local function retain_receipt(batch)
    local state=model.state()
    local completed=state.completed_receipts[batch.force_index] or {}
    state.completed_receipts[batch.force_index]=completed
    completed[#completed+1]=batch.id
    -- This list never exceeds eleven entries. Completion must not scan every
    -- in-flight batch inside the bounded dispatcher.
    if #completed>10 then state.batches[table.remove(completed,1)]=nil end
end

---@param tick MapTick
function model.initialize(tick)
    local root=geology.state()
    if root.operations then
        if (root.operations.version or 0)<2 then
            local state=root.operations;state.completed_receipts={}
            -- One-time repair of development saves; never rebuild geology or
            -- retire pending command snapshots during a schema upgrade.
            for _,id in ipairs(lib.sorted_scalar_keys(state.batches)) do
                local batch=state.batches[id]
                if batch.completed==batch.total then retain_receipt(batch) end
            end
            state.version=2
        end
        return
    end
    root.operations={version=2,entries={},groups={},batches={},completed_receipts={},summaries={},summary_epoch=0,destruction={},queue=scheduler.ensure_queue(),next_id=0}
    local state=root.operations
    for _,id in ipairs(lib.sorted_scalar_keys(root.installations)) do model.register(root.installations[id].entity) end
    -- One-time old-save discovery is name-filtered and surface-queued. Admission
    -- never calls wells.register and therefore cannot seize native recipe custody.
    for _,surface in pairs(game.surfaces) do
        if geology.planet(surface) then scheduler.queue_push(state.queue,{kind="discover",surface=surface.index}) end
    end
end

---@param entity LuaEntity?
function model.register(entity)
    local state=model.state()
    if not state or not lib.entity_check(entity) or not entity.unit_number or not config.roles[entity.name] or not geology.planet(entity.surface) then return end
    local old=state.entries[entity.unit_number]
    if old and old.force_index~=entity.force.index then
        for _,group in pairs(state.groups) do if group.force_index~=entity.force.index then group.members[entity.unit_number]=nil end end
    end
    state.entries[entity.unit_number]={id=entity.unit_number,entity=entity,force_index=entity.force.index,
        surface_index=entity.surface.index,role=config.roles[entity.name],revision=old and old.revision or 0,
        revisions=old and old.revisions or {running=0,extraction=0},
        registration=old and old.registration or script.register_on_object_destroyed(entity)}
    state.summary_epoch=state.summary_epoch+1
    state.destruction[state.entries[entity.unit_number].registration]=entity.unit_number
end

---@param id uint
function model.remove(id)
    local state=model.state();if not state then return end
    local entry=state.entries[id]
    if not entry then return end
    state.destruction[entry.registration]=nil
    state.entries[id]=nil
    state.summary_epoch=state.summary_epoch+1
    for _,group in pairs(state.groups) do group.members[id]=nil end
end

---@param id uint
---@param force_index uint?
---@return GeothermalMonitor?
function model.entry(id,force_index)
    local state=model.state();local entry=state and state.entries[id]
    if not entry or not lib.entity_check(entry.entity) then return end
    if force_index and entry.entity.force.index~=force_index then return end
    return entry
end

---@param id uint
---@param channel string?
function model.touch(id,channel)
    local entry=model.entry(id)
    if entry then
        entry.revision=entry.revision+1
        for key,value in pairs(entry.revisions) do if not channel or key==channel then entry.revisions[key]=value+1 end end
    end
end

---@param force_index uint
---@param id integer?
---@return GeothermalGroup?
function model.group(force_index,id)
    local state=model.state();local group=state and state.groups[id]
    return group and group.force_index==force_index and group or nil
end

---@param force_index uint
---@param id integer?
---@param name string?
---@param members table<uint,boolean>?
---@param remove boolean?
---@return GeothermalGroup?, string?
function model.edit_group(force_index,id,name,members,remove)
    local state=model.state();if not state then return nil,"unavailable" end
    local group=id and model.group(force_index,id)
    if id and not group then return nil,"invalid-target" end
    if remove then
        if not group then return nil,"invalid-target" end
        state.groups[id]=nil;state.summary_epoch=state.summary_epoch+1;return nil
    end
    if name then
        local characters={}
        for character in name:match("^%s*(.-)%s*$"):gmatch("[%z\1-\127\194-\244][\128-\191]*") do
            if #characters==80 then break end
            characters[#characters+1]=character
        end
        name=table.concat(characters)
        if name=="" then return nil,"group-name-required" end
        for other_id,other in pairs(state.groups) do
            if other_id~=id and other.force_index==force_index and other.name==name then return nil,"group-name-used" end
        end
    end
    if not group then
        if not name then return nil,"group-name-required" end
        state.next_id=state.next_id+1;group={id=state.next_id,force_index=force_index,name=name,members={}}
        state.groups[group.id]=group
    elseif name then group.name=name end
    if members then for member,include in pairs(members) do
        if model.entry(member,force_index) then group.members[member]=include or nil end
    end end
    state.summary_epoch=state.summary_epoch+1
    return group
end

---@param force_index uint
---@param filter table?
---@return uint[]
function model.ids(force_index,filter)
    local state=model.state();local result={};if not state then return result end
    filter=filter or {};local group=filter.group and model.group(force_index,filter.group)
    if filter.group and not group then return result end
    for _,id in ipairs(lib.sorted_scalar_keys(state.entries)) do
        local entry=model.entry(id,force_index)
        local record=geology.state().installations[id]
        local working=false
        if entry then local caption;caption,working=model.status(entry) end
        if entry and (not group or group.members[id])
            and (not filter.surface or entry.entity.surface.index==filter.surface)
            and (not filter.role or entry.role==filter.role)
            and (not filter.field or record and record.field_id==filter.field)
            and (not filter.problem or not working) then
            result[#result+1]=id
        end
    end
    return result
end

---@param record WellInstallation?
---@param action string
---@param force_index uint
---@return string? reason
function model.eligibility(record,action,force_index)
    if not record or not lib.entity_check(record.entity) or record.entity.force.index~=force_index then return "native-only" end
    if record.circuit.input_enabled then return "circuit-owned" end
    if not config.routine_control[record.kind] then return "protective-equipment" end
    if action=="request" then return not config.producers[record.kind] and "not-producer" or nil end
    if action=="stop" then return nil end
    if action~="start" then return "unsupported-command" end
    if record.request>1 then return "individual-recovery" end
    if not settings.global["ei-geothermal-enabled"].value then return "simulation-disabled" end
    local bore=geology.state().bores[record.bore_id]
    if record.cultivation_tripped or record.cultivation_bypass or record.override or bore and (bore.capped or bore.lost or bore.damaged or bore.bypass) then return "individual-recovery" end
    local encased=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[record.id]
    if encased and lib.entity_check(encased.cocoon) then return "encased" end
    local field=geology.state().fields[record.field_id]
    if record.condition<=config.condition_trip or field and field.stress>=config.stress_trip then return "individual-recovery" end
    if config.rigs[record.entity.name] and bore then
        local boundary=geology.boundary(bore,record.entity.force)
        if bore.depth>=bore.target or bore.depth+100>boundary then return "individual-recovery" end
    end
end

---@param record WellInstallation
---@param action string
---@param value number?
---@return string result
function model.command(record,action,value)
    if action=="stop" then
        local bore=geology.state().bores[record.bore_id]
        local changed=record.enabled or record.override or bore and bore.bypass
        record.enabled=false;record.override=false;if bore then bore.bypass=false end
        return changed and "applied" or "already-satisfied"
    elseif action=="start" then
        if record.enabled then return "already-satisfied" end
        record.enabled=true;record.commissioned=0;return "applied"
    elseif action=="request" then
        value=lib.clamp(value or 0,0,1);value=math.min(record.permitted,value)
        if record.request==value then return "already-satisfied" end
        record.request=value;return "applied"
    end
    return "unsupported-command"
end

---@param player LuaPlayer
---@param ids uint[]
---@param action string
---@param value number?
---@param tick MapTick
---@return GeothermalBatch?
function model.submit(player,ids,action,value,tick)
    if action~="start" and action~="stop" and action~="request" then return end
    local state=model.state();if not state then return end
    state.next_id=state.next_id+1
    local batch={id=state.next_id,force_index=player.force.index,player_index=player.index,action=action,
        value=lib.clamp(value or 0,0,1),total=0,completed=0,applied=0,results={},tick=tick}
    state.batches[batch.id]=batch
    local unique={};for _,id in ipairs(ids) do unique[id]=true end
    for _,id in ipairs(lib.sorted_scalar_keys(unique)) do
        local entry=model.entry(id,player.force.index)
        if entry then
            local channel=action=="request" and "extraction" or "running"
            model.touch(id,channel);batch.total=batch.total+1
            scheduler.queue_push(state.queue,{kind="command",batch=batch.id,id=id,channel=channel,revision=entry.revisions[channel]})
        end
    end
    -- Retain the ten most recent completed receipts per force; in-flight work is
    -- never discarded. No inventories or resource ledgers enter these records.
    if batch.total==0 then retain_receipt(batch) end
    return batch
end

---@param player_index uint
function model.release_summary(player_index)
    local state=model.state();if not state or not state.viewer_summary then return end
    local key=state.viewer_summary[player_index];state.viewer_summary[player_index]=nil
    if state.viewer_selection then state.viewer_selection[player_index]=nil end
    local summary=key and state.summaries[key]
    if summary then
        summary.watchers[player_index]=nil
        if not next(summary.watchers) then state.summaries[key]=nil end
    end
end

---@param force_index uint
---@param key string
---@param ids uint[]
---@param tick MapTick
---@param player_index uint
---@return table?
function model.summary(force_index,key,ids,tick,player_index)
    local state=model.state();if not state then return end
    -- A roster is immutable for its open view. Build its exact identity only on
    -- admission; different snapshots of the same filter must not share samples.
    state.viewer_selection=state.viewer_selection or {}
    local selection=state.viewer_selection[player_index]
    if not selection or selection.ids~=ids or selection.force_index~=force_index or selection.filter~=key then
        selection={ids=ids,force_index=force_index,filter=key,key=force_index..":"..key..":"..table.concat(ids,",")}
    end
    key=selection.key
    state.viewer_summary=state.viewer_summary or {}
    if state.viewer_summary[player_index]~=key then model.release_summary(player_index);state.viewer_summary[player_index]=key end
    state.viewer_selection[player_index]=selection
    local old=state.summaries[key]
    local watchers=old and old.watchers or {};watchers[player_index]=true
    if old and old.epoch==state.summary_epoch and (old.pending or tick-old.tick<60) then return old.value end
    local result={count=0,operating=0,problems=0,output=0,electric=0,sustainable=0,reserve=0,capacity=0,
        stress=0,condition=100,instrumented=0,fields={},tick=tick}
    state.next_id=state.next_id+1
    local job={kind="summary",key=key,force_index=force_index,ids=ids,cursor=1,result=result,epoch=state.summary_epoch,token=state.next_id}
    state.summaries[key]={pending=true,tick=tick,value=old and old.value,epoch=state.summary_epoch,token=job.token,watchers=watchers}
    scheduler.queue_push(state.queue,job)
    return old and old.value
end

---@param task table
---@param tick MapTick
local function summarize(task,tick)
    local state=model.state();local id=task.ids[task.cursor];local result=task.result
    local current=state.summaries[task.key]
    if task.epoch~=state.summary_epoch or not current or current.token~=task.token then return end
    if id then
        local entry=model.entry(id,task.force_index)
        if entry then
            local record=geology.state().installations[id]
            result.count=result.count+1
            local _,operating=model.status(entry)
            result.operating=result.operating+(operating and 1 or 0);result.problems=result.problems+(operating and 0 or 1)
            if record then
                result.instrumented=result.instrumented+1
                result.output=result.output+(record.output or 0);result.condition=math.min(result.condition,record.condition)
                local field=geology.state().fields[record.field_id]
                local known=geology.state().surveys[task.force_index]
                if field and known and known.fields[field.id] and known.fields[field.id].confirmed and not result.fields[field.id] then
                    result.fields[field.id]=true;result.sustainable=result.sustainable+field.sustainable
                    result.reserve=result.reserve+field.reserve;result.capacity=result.capacity+field.reserve_capacity
                    result.stress=math.max(result.stress,field.stress)
                end
            elseif entry.entity.type=="generator" then
                result.electric=result.electric+entry.entity.energy_generated_last_tick*60
            end
        end
        task.cursor=task.cursor+1
    end
    if task.cursor>#task.ids then
        state.summaries[task.key]={tick=tick,pending=false,value=result,epoch=task.epoch,token=task.token,watchers=current.watchers}
    else scheduler.queue_push(state.queue,task) end
end

---@param tick MapTick
function model.tick(tick)
    local state=model.state();if not state then return end
    for _=1,32 do
        local task=scheduler.queue_pop(state.queue);if not task then break end
        if task.kind=="command" then
            local batch=state.batches[task.batch];local entry=model.entry(task.id,batch.force_index)
            local player=game.get_player(batch.player_index);local result
            if not player or player.force.index~=batch.force_index or not entry then result="invalid-target"
            elseif entry.revisions[task.channel]~=task.revision then result="superseded"
            else
                local record=geology.state().installations[task.id]
                result=model.eligibility(record,batch.action,batch.force_index) or model.command(record,batch.action,batch.value)
            end
            batch.completed=batch.completed+1;batch.applied=batch.applied+(result=="applied" and 1 or 0)
            batch.results[result]=(batch.results[result] or 0)+1
            if batch.completed==batch.total then retain_receipt(batch) end
        elseif task.kind=="discover" then
            local surface=game.surfaces[task.surface]
            if surface then
                local entities=surface.find_entities_filtered{name=config.public_entities}
                scheduler.queue_push(state.queue,{kind="adopt",entities=entities,cursor=1})
            end
            break -- at most one one-time native surface discovery call in a tick
        elseif task.kind=="adopt" then
            local entity=task.entities[task.cursor];if entity then model.register(entity);task.cursor=task.cursor+1 end
            if task.cursor<=#task.entities then scheduler.queue_push(state.queue,task) end
        elseif task.kind=="summary" then summarize(task,tick) end
    end
end

---@param source uint
---@param destination uint
function model.merge_forces(source,destination)
    local state=model.state();if not state then return end
    for _,group in pairs(state.groups) do if group.force_index==source then group.force_index=destination end end
    for _,entry in pairs(state.entries) do if entry.force_index==source then entry.force_index=destination;model.touch(entry.id) end end
    state.summary_epoch=state.summary_epoch+1;state.summaries={}
end

---@param surface_index uint
function model.remove_surface(surface_index)
    local state=model.state();if not state then return end
    for id,entry in pairs(state.entries) do if entry.surface_index==surface_index then model.remove(id) end end
    state.summary_epoch=state.summary_epoch+1;state.summaries={}
end

return model
