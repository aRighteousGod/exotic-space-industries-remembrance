--==============================================================================
-- ESIR FILE MAP
-- owns: read-only geothermal operator snapshots and readiness explanations
-- loaded_by: scripts/control/geothermal-gui.lua, scripts/control/geothermal-visualization.lua, scripts/control/geothermal-operations.lua
-- cadence: explicit UI reads; no simulation work or persistent state
-- forwarded_events: snapshot, status, field, review, allowed
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local lib=require("lib/lib")
local balance=require("scripts/control/geothermal-balance")
local bloom=require("scripts/control/mantle-bloom")
local model={}

---@class GeothermalView
---@field id uint
---@field status string
---@field advice LocalisedString
---@field bore BoreSite?
---@field field table?
---@field boundary integer?
---@field boundary_reason string?
---@field rescue integer?
---@field contact integer?
---@field rescue_stage integer?
---@field circuit boolean
---@field draft_target integer?
---@field entity LuaEntity

---@param force LuaForce
---@param field GeothermalField?
---@param tick MapTick
---@return table?
function model.field(force,field,tick)
    local root=storage.ei and storage.ei.geothermal
    local knowledge=root and root.surveys[force.index]
    local known=field and knowledge and knowledge.fields[field.id]
    if not known then return end
    local confidence=geology.confidence(force,field)
    local result={id=field.id,planet=field.planet,surface_index=field.surface_index,position=table.deepcopy(field.position),
        confirmed=known.confirmed==true,confidence=confidence,layers={},tick=field.last_tick,
        radius=confidence>=3 and field.radius or math.ceil(field.radius/32)*32,
        sustainable=known.confirmed and field.sustainable or math.floor(field.sustainable/1e6+0.5)*1e6}
    if known.confirmed then
        -- Analytical projection is a display estimate. Never call recover here:
        -- opening a window must not advance the authoritative heat/fluid ledger.
        result.reserve=math.min(field.reserve_capacity,field.reserve+field.sustainable*math.max(0,tick-field.last_tick)/60)
        result.projected=tick>field.last_tick;result.capacity=field.reserve_capacity
        result.output=field.last_extraction or 0;result.stress=field.stress;result.trend=field.trend or 0
        result.circulation=(field.fluid/field.fluid_capacity-1)*100;result.damage=field.damage*10
        result.causes=table.deepcopy(field.causes)
        result.accessible=field.accessible
    end
    for index,layer in ipairs(field.layers) do
        result.layers[index]={id=layer.id,depth=index<=confidence and layer.depth or nil,
            power=index<=confidence and balance.layer_power(field,index)*(1-field.damage*0.1) or nil,
            temperature=index<=confidence and layer.temperature or nil}
    end
    if confidence>=3 then result.faults=table.deepcopy(field.faults);result.limit=field.geological_limit end
    if confidence>=5 then result.absolute=field.absolute_limit;result.biological=field.biological_seal or false end
    return result
end

---@param record WellInstallation
---@return string, MapTick?
function model.status(record)
    local bore=geology.state().bores[record.bore_id]
    local status=record.state
    local encasement=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[record.id]
    local rescue=encasement and lib.entity_check(encasement.cocoon) and encasement.deadline
    if rescue then status="encased"
    elseif not settings.global["ei-geothermal-enabled"].value then status="simulation-disabled"
    elseif bore and bore.lost then status="lost-bore"
    elseif bore and bore.damaged then status="damaged-bore"
    elseif bore and bore.capped then status="capped-bore"
    elseif record.cultivation_tripped then status="living-breach"
    elseif not record.enabled and record.kind~="survey-station" then status="closed" end
    if status=="contained" or status=="surveying" or status=="drilling" or status=="operating" and record.kind=="cultivation-vessel" then
        local entity=lib.entity_check(record.worker) and record.worker or record.entity
        local native=entity.status;local statuses=defines.entity_status
        if native==statuses.frozen then status="frozen"
        elseif native==statuses.no_fuel or native==statuses.no_input_fluid then status=record.kind=="cultivation-vessel" and "native-input-shortage" or "missing-drill-fluid"
        elseif native==statuses.no_recipe then status="choose-recipe"
        elseif native==statuses.item_ingredient_shortage or native==statuses.fluid_ingredient_shortage or native==statuses.no_ingredients then status="native-input-shortage"
        elseif native==statuses.full_output or native==statuses.not_enough_space_in_output then status="native-output-full"
        elseif native==statuses.no_power or native==statuses.not_plugged_in_electric_network or native==statuses.low_power then
            status=record.kind=="cultivation-vessel" and "native-power-shortage" or "no-pumping-power"
        end
    end
    return status,rescue
end

---@param player LuaPlayer
---@param record WellInstallation
---@param tick MapTick
---@return GeothermalView?
function model.snapshot(player,record,tick)
    if not record or not lib.entity_check(record.entity) or record.entity.force~=player.force then return end
    local root=storage.ei and storage.ei.geothermal;if not root then return end
    local bore=root.bores[record.bore_id]
    local status,rescue=model.status(record)
    local view={id=record.id,entity=record.entity,status=status,bore=bore and table.deepcopy(bore),
        field=model.field(player.force,root.fields[record.field_id],tick),
        advice={"ei-geothermal-ui.help-"..status},circuit=record.circuit.input_enabled,
        rescue=rescue and math.max(0,math.ceil((rescue-tick)/60)) or nil}
    local encasement=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[record.id]
    if encasement then
        if rescue then view.rescue_stage=bloom.rescue_stage(encasement,tick)
        else view.contact=math.max(0,math.ceil((config.contact_ticks-(tick-encasement.started))/60)) end
    end
    if bore then view.boundary,view.boundary_reason=geology.boundary(bore,player.force) end
    return view
end

---@param player LuaPlayer
---@param record WellInstallation
---@param action string
---@return boolean, LocalisedString?
function model.allowed(player,record,action)
    local requirements={route_brine="reservoir-circulation",route_intrusion="thermal-intrusion-drilling",
        route_anomalous="anomalous-thermal-conversion",stimulate="enhanced-geothermal-systems",
        ["deep-completion"]="deep-thermal-confinement",["mineral-recovery"]="hydrothermal-mineral-recovery",
        automation="well-servicing"}
    local requirement=requirements[action]
    if requirement and not player.force.technologies["ei-geothermal-"..requirement].researched then
        return false,{"ei-geothermal-ui.requires-research",{"technology-name.ei-geothermal-"..requirement}}
    end
    return true
end

---@param player LuaPlayer
---@param record WellInstallation
---@param action string
---@param tick MapTick
---@param contained boolean
---@return table?
function model.review(player,record,action,tick,contained)
    local view=model.snapshot(player,record,tick);if not view then return end
    local bore=view.bore
    local field=storage.ei.geothermal.fields[record.field_id]
    -- Exact review identity excludes tick and changing cosmetic values. A new
    -- boundary, target, ownership, trip class or containment readiness reopens it.
    return {installation=record.id,force=player.force.index,action=action,target=bore and bore.target,
        boundary=view.boundary,reason=view.boundary_reason,contained=contained,
        state=view.status,condition_band=record.condition<=config.condition_trip and 2 or record.condition<config.condition_derate and 1 or 0,
        stress_band=field and math.floor(field.stress/config.stress_warning) or 0}
end

return model
