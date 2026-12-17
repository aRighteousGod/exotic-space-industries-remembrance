--==============================================================================
-- ESIR FILE MAP
-- owns: applied geothermal coefficients and completed accounting intervals
-- loaded_by: geothermal geology, incidents, wells and presentation
-- cadence: bounded reservoir admission; no global reconciliation scan
-- forwarded_events: current, initialize, ensure, layer_power, recalculate, adopt, service_price, settle
-- storage_roots: storage.ei.geothermal.fields
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: module-owned lazy balance migration
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- blueprint-ref: .codex/esir/blueprints/geothermal.md#operational-settings
local config=require("lib/geothermal-config")
local lib=require("lib/lib")
local model={}

---@class GeothermalBalancePolicy
---@field yield number
---@field reserve number
---@field stress number
---@field maintenance number

---@return GeothermalBalancePolicy
function model.current()
    return {yield=settings.global["ei-geothermal-yield-multiplier"].value,
        reserve=settings.global["ei-geothermal-reserve-multiplier"].value,
        stress=settings.global["ei-geothermal-stress-multiplier"].value,
        maintenance=settings.global["ei-geothermal-maintenance-multiplier"].value}
end

---@param root table
function model.initialize(root)
    if root.balance_version then return end
    -- Previous builds used fixed yield/capacity/stress and a live maintenance
    -- setting. Capture that setting once for lazy migration of earned service.
    root.balance_version=1
    root.legacy_maintenance=settings.global["ei-geothermal-maintenance-multiplier"].value
end

---@param field GeothermalField
---@return GeothermalBalancePolicy
function model.ensure(field)
    if not field.balance then
        local root=storage.ei.geothermal;model.initialize(root)
        field.balance={yield=1,reserve=1,stress=1,maintenance=root.legacy_maintenance}
    end
    return field.balance
end

---@param field GeothermalField
---@param layer integer
---@return number
function model.layer_power(field,layer)
    -- Presentation may call this without taking ownership of an elapsed field
    -- interval. Legacy fields retain their applied 1x rating until admission.
    return field.layers[layer].power*(field.balance and field.balance.yield or 1)
end

---@param field GeothermalField
function model.recalculate(field)
    local policy=model.ensure(field)
    field.sustainable=model.layer_power(field,field.accessible)*(1-math.min(0.5,field.damage*0.1))
    field.reserve_capacity=field.sustainable*config.reserve_seconds*policy.reserve
    field.reserve=math.min(field.reserve,field.reserve_capacity)
end

---@param field GeothermalField
function model.adopt(field)
    local old=model.ensure(field)
    if old.yield==settings.global["ei-geothermal-yield-multiplier"].value
        and old.reserve==settings.global["ei-geothermal-reserve-multiplier"].value
        and old.stress==settings.global["ei-geothermal-stress-multiplier"].value
        and old.maintenance==settings.global["ei-geothermal-maintenance-multiplier"].value then return end
    -- Caller has settled elapsed recovery and closed any previous extraction
    -- interval. Applying a new policy never creates joules or reprices that work.
    field.balance=model.current();model.recalculate(field)
end

---@param pending table
---@return number
function model.service_price(pending)
    if pending.maintenance~=nil then return pending.maintenance end
    local root=storage.ei.geothermal;model.initialize(root)
    return root.legacy_maintenance
end
---@param field GeothermalField
---@param tick MapTick
---@return boolean settled
function model.settle(field,tick)
    local policy=model.ensure(field)
    field.stress_tick=field.stress_tick or tick
    field.accounting_window=field.accounting_window or {closed=false,ratio=1,policy=policy}
    local window=field.accounting_window
    local elapsed=math.max(0,tick-field.stress_tick)/60
    if elapsed<1 then return false end
    local seconds=math.min(2,elapsed)
    local admitted=field.window_energy or 0
    local sustainable=window.sustainable or field.sustainable
    local actual_ratio=admitted/(math.max(1,sustainable)*elapsed)
    field.last_extraction=admitted/elapsed
    window.ratio=admitted/(math.max(1,sustainable)*(window.seconds or 1))
    window.closed=true
    local causes=field.pending_causes or {}
    for cause,impulse in pairs(field.pending_impulses or {}) do causes[cause]=(causes[cause] or 0)+impulse/seconds end
    causes.overdrive=0.8*math.max(0,actual_ratio-1)^2
    local total=0
    local stress=(window.policy or policy).stress
    for cause,value in pairs(causes) do
        causes[cause]=value>0 and value*stress or value
        total=total+causes[cause]
    end
    local before=field.stress
    if total>0 then field.stress=math.min(150,field.stress+total*seconds)
    else
        -- A genuinely idle field recovers analytically. Active/unfinished
        -- operation retains the bounded interval rule; do not count it twice.
        local idle=not next(field.wells) and admitted==0
        field.stress=math.max(0,field.stress-config.stress_recovery*(idle and elapsed or seconds))
    end
    field.trend=(field.stress-before)/seconds;field.causes=causes;field.stress_tick=tick
    local owner=field.window_override_id and storage.ei.geothermal.installations[field.window_override_id]
    local bore=owner and storage.ei.geothermal.bores[owner.bore_id]
    if owner and (not owner.enabled or not owner.override or not lib.entity_check(owner.entity) or not bore or bore.lost
        or owner.field_id~=field.id or owner.bore_id~=field.window_override_bore) then owner=nil end
    if field.stress>=100 and owner then
        field.rupture_since=field.rupture_since or tick
        if tick-field.rupture_since>=config.rupture_delay then field.rupture_due={installation=owner.id,bore=owner.bore_id} end
    else field.rupture_since=nil end
    field.window_energy=0;field.window_override_id=nil;field.window_override_bore=nil;field.pending_causes={};field.pending_impulses={}
    field.accounting_window={closed=false,ratio=1}
    return true
end


return model


