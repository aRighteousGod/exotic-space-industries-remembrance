--==============================================================================
-- ESIR FILE MAP
-- owns: bounded visible-threat descriptions and rescue marker prioritization
-- loaded_by: scripts/control/geothermal-visualization.lua
-- cadence: active personal overlay admissions only; no simulation writes
-- forwarded_events: collect
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
-- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#threat-presentation
-- Read-only, bounded threat presentation; no geology admission or growth work.
local lib=require("lib/lib")
local config=require("lib/geothermal-config")
local bloom=require("scripts/control/mantle-bloom")
local model={}
local names={"ei-mantle-bloom-root","ei-mantle-bloom-node","ei-mantle-bloom-siphon","ei-mantle-bloom-brood-loom","ei-mantle-bloom-furnace"}

---@param player LuaPlayer
---@param entity LuaEntity?
---@return boolean
local function visible(player,entity)
    return lib.entity_check(entity) and entity.surface==player.surface
        and lib.is_within_range_squared(player.position,entity.position,128^2)
        and player.force.is_chunk_visible(entity.surface,{math.floor(entity.position.x/32),math.floor(entity.position.y/32)})
end

---@param player LuaPlayer
---@param selected LuaEntity?
---@param expanded boolean
---@param tick MapTick
---@return table[], boolean
function model.collect(player,selected,expanded,tick)
    local s=storage.ei and storage.ei.mantle_bloom
    if not s or not next(s.colonies) then return {},false end
    local rows,seen={},{}
    local omitted=false
    local function add(entity,priority)
        if not visible(player,entity) then return end
        local id=entity.unit_number;local member=s.members[id]
        local record=s.encasements[id] or member and member.encased and s.encasements[member.encased]
        local target=record and record.entity or entity
        if not visible(player,target) or seen[target.unit_number] then return end
        if record then
            local cocoon=lib.get_valid_entity(record.cocoon)
            if cocoon and not visible(player,cocoon) then return end
            local seconds=cocoon and math.max(0,math.ceil((record.deadline-tick)/60))
                or math.max(0,math.ceil((config.contact_ticks-(tick-record.started))/60))
            local stage=cocoon and bloom.rescue_stage(record,tick) or 0
            rows[#rows+1]={entity=target,id=target.unit_number,priority=priority or (cocoon and 1 or 2),deadline=record.deadline or math.huge,
                text={cocoon and "ei-geothermal-ui.hazard-rescue" or "ei-geothermal-ui.hazard-contact",target.localised_name,seconds,stage},
                seconds=seconds,stage=stage,kind=cocoon and "rescue" or "contact"}
        elseif member then
            rows[#rows+1]={entity=entity,id=id,priority=priority or 3,deadline=math.huge,
                text={"ei-geothermal-ui.hazard-organ",entity.localised_name,{"ei-geothermal-ui.hazard-"..member.kind}},kind=member.kind}
        else return end
        seen[target.unit_number]=true
    end
    add(selected,0)
    if expanded then
        local cocoons=player.surface.find_entities_filtered{position=player.position,radius=96,name="ei-mantle-bloom-cocoon",limit=65}
        for _,entity in ipairs(cocoons) do add(entity) end
        local contacts=player.surface.find_entities_filtered{position=player.position,radius=32,force=player.force,limit=65}
        -- Bounded samples are explicitly truncated; do not claim all deadlines
        -- were globally sorted in a crowded factory.
        for _,entity in ipairs(contacts) do if s.encasements[entity.unit_number] then add(entity) end end
        local organs=player.surface.find_entities_filtered{position=player.position,radius=96,name=names,limit=33}
        for _,entity in ipairs(organs) do add(entity) end
    end
    table.sort(rows,function(a,b)
        if a.priority~=b.priority then return a.priority<b.priority end
        if a.deadline~=b.deadline then return a.deadline<b.deadline end
        return a.id<b.id
    end)
    omitted=omitted or #rows>32
    while #rows>32 do rows[#rows]=nil end
    return rows,omitted
end
return model
