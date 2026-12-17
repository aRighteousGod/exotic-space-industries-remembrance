--==============================================================================
-- ESIR FILE MAP
-- owns: named field stress, local ruptures and shared operational alerts
-- loaded_by: scripts/control/geothermal.lua
-- cadence: accounting visits and completed drilling operations
-- forwarded_events: configure, rupture, tick, extracted, update, penetrated, alerts
-- storage_roots: storage.ei.geothermal.fields
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: none
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Named deterministic stress sources. Ordinary safe operation has no catastrophe lottery.
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local lib=require("lib/lib")
local alerts=require("lib/alerts")
local scheduler=require("lib/runtime-scheduler")
local balance=require("scripts/control/geothermal-balance")
local model={}
local owners={}
---@param context table
function model.configure(context) owners=context end

---@param installation WellInstallation
---@param field GeothermalField
---@param tick MapTick
---@param reason string
function model.rupture(installation,field,tick,reason)
    local s=geology.state();local bore=s.bores[installation.bore_id]
    if not bore or bore.lost then return end
    geology.recover(field,tick)
    bore.lost=true;bore.damaged=true;bore.bypass=false;installation.enabled=false;installation.override=false
    installation.state=reason;field.damage=math.min(5,field.damage+1)
    balance.recalculate(field)
    field.rupture_since=nil;field.stress=60
    s.vents=s.vents or {};s.vent_queue=scheduler.ensure_deadline_queue(s.vent_queue)
    local vent={id=bore.id,field_id=field.id,bore_id=bore.id,position={x=bore.position.x,y=bore.position.y},
        expires=tick+36000,last_tick=tick,dissipated=0,captured=0}
    s.vents[vent.id]=vent;scheduler.deadline_put(s.vent_queue,vent.id,tick+60)
    alerts.record_incident("operational","geothermal-breach",{entity=installation.entity,message={"ei-geothermal.rupture",reason}},tick)
    if not settings.global["ei-geothermal-geological-damage"].value then return end
    local surface=game.surfaces[field.surface_index];if not surface then return end
    local radius=math.min(field.radius,config.incident_radius)
    -- A rupture is a local combat event; scars are independently offered to ecology's protection owner.
    local targets=surface.find_entities_filtered{position=field.position,radius=radius,limit=128}
    table.sort(targets,function(a,b) return (a.unit_number or 0)<(b.unit_number or 0) end)
    for _,entity in ipairs(targets) do
        if lib.entity_check(entity) and entity.destructible and entity.health and entity.type~="character" then
            local dx,dy=entity.position.x-field.position.x,entity.position.y-field.position.y
            local corridor=false
            for _,fault in ipairs(field.faults) do if math.abs(dx*fault.y-dy*fault.x)<5 then corridor=true end end
            local protected=owners.protected_site and owners.protected_site(surface,entity.position)
            if corridor and not protected then entity.damage(150,game.forces.neutral,"explosion") end
        end
    end
    if owners.scar then owners.scar(surface,bore.position,"thermal",tick) end
end

---@param tick MapTick
function model.tick(tick)
    local s=storage.ei and storage.ei.geothermal
    if not s or not s.vent_queue then return end
    for _=1,config.growth_budget do
        local id=scheduler.deadline_pop_due(s.vent_queue,tick);if not id then break end
        local vent=s.vents[id]
        local field=vent and s.fields[vent.field_id];local bore=vent and s.bores[vent.bore_id]
        local surface=field and game.surfaces[field.surface_index]
        if not vent or not field or not surface or not bore or bore.capped or tick>=vent.expires then s.vents[id]=nil
        else
            local dt=math.min(2,math.max(0,tick-vent.last_tick)/60);vent.last_tick=tick
            if settings.global["ei-geothermal-enabled"].value then
                geology.recover(field,tick)
                local temperature=field.layers[field.accessible].temperature>=330 and 300 or 150
                local cp=prototypes.fluid["ei-geothermal-hot-brine"].heat_capacity
                local per_unit=cp*(temperature-25)
                local energy=math.min(field.reserve,2e6*dt,field.fluid*per_unit)
                local amount=energy/per_unit
                -- This vent owns the whole release. Any uncaptured fraction is
                -- accounted atmospheric loss, never a second reservoir source.
                field.reserve=field.reserve-energy;field.fluid=field.fluid-amount
                local captured=0
                local collectors=surface.find_entities_filtered{name="ei-geothermal-vent-collector",position=vent.position,radius=8,limit=8}
                table.sort(collectors,function(a,b) return a.unit_number<b.unit_number end)
                for _,entity in ipairs(collectors) do
                    local record=s.installations[entity.unit_number]
                    if record and record.enabled and record.state~="encased" and lib.entity_check(record.pump) and record.pump.energy>0
                        and owners.prepare_fluid_ports(record) then
                        local available=math.min(amount-captured,record.pump.energy/(per_unit*0.02))
                        local accepted=owners.port_write(owners.fluid_port(entity,record.output_index,true),"ei-geothermal-hot-brine",available,temperature)
                        record.pump.energy=math.max(0,record.pump.energy-accepted*per_unit*0.02)
                        record.output=accepted*per_unit/math.max(dt,1/60);record.state=accepted>0 and "capturing-vent" or "output-blocked"
                        captured=captured+accepted
                        if captured>=amount then break end
                    end
                end
                vent.captured=vent.captured+captured*per_unit;vent.dissipated=vent.dissipated+(amount-captured)*per_unit
                if settings.global["ei-geothermal-effects"].value~="off" then surface.create_trivial_smoke{name="smoke-fast",position=vent.position} end
            end
            scheduler.deadline_put(s.vent_queue,id,tick+60)
        end
    end
end

---@param installation WellInstallation
---@param field GeothermalField
---@param energy number
---@param ratio number
---@param tick MapTick
---@param dt number
function model.extracted(installation,field,energy,ratio,tick,dt)
    field.window_energy=(field.window_energy or 0)+energy
    if energy>0 then
        local window=field.accounting_window
        window.sustainable=window.sustainable or field.sustainable
        window.seconds=1
        local pending=installation.pending_service
        if not pending then
            pending={window=window,energy=0,seconds=0,multiplier=field.layers[installation.layer or 1].service,
                maintenance=(window.policy or balance.ensure(field)).maintenance}
            installation.pending_service=pending
        end
        pending.energy=pending.energy+energy;pending.seconds=pending.seconds+dt
    end
    -- The field owns stress, but a destructive override belongs to a real,
    -- producing installation. Queue order must never select an innocent bore.
    if energy>0 and installation.override and (not field.window_override_id or installation.id<field.window_override_id) then
        field.window_override_id=installation.id
        field.window_override_bore=installation.bore_id
    end
    field.pending_causes=field.pending_causes or {}
    if installation.condition<20 and installation.override then field.pending_causes.casing=math.max(field.pending_causes.casing or 0,(20-installation.condition)*0.05) end
    if field.fluid<field.fluid_capacity*0.2 then field.pending_causes.circulation=math.max(field.pending_causes.circulation or 0,(0.2-field.fluid/field.fluid_capacity)*2) end
end

---@param installation WellInstallation
---@param tick MapTick
function model.update(installation,tick)
    local field=geology.state().fields[installation.field_id];if not field then return end
    geology.recover(field,tick)
    -- Settlement is field-only, including dormant visits. A destructive decision
    -- still belongs to its original producing bore, never the next queue visitor.
    local due=field.rupture_due;field.rupture_due=nil
    local owner=due and geology.state().installations[due.installation]
    local bore=owner and geology.state().bores[owner.bore_id]
    if owner and bore and not bore.lost and owner.bore_id==due.bore and owner.field_id==field.id
        and bore.field_id==field.id and owner.enabled and owner.override and lib.entity_check(owner.entity) then
        model.rupture(owner,field,tick,"sustained-overpressure")
    end
    if field.stress>=60 and settings.global["ei-geothermal-effects"].value~="off" and tick>=(field.next_effect or 0) then
        field.next_effect=tick+300
        if lib.entity_check(installation.entity) then
            local entity=installation.entity
            entity.surface.create_trivial_smoke{name="smoke-fast",position=entity.position}
            entity.surface.play_sound{path="ei-geothermal-geological-rumble",position=entity.position,
                volume_modifier=settings.global["ei-geothermal-effects"].value=="reduced" and 0.5 or 1}
        end
    end
end

---@param installation WellInstallation
---@param bore BoreSite
---@param field GeothermalField?
---@param tick MapTick
function model.penetrated(installation,bore,field,tick)
    if not field then return end
    if bore.depth>field.absolute_limit or (bore.depth>field.geological_limit and (bore.casing<3 or not bore.deep_completion or not owners.quenched(installation,tick))) then
        model.rupture(installation,field,tick,"physical-seal-rupture");return
    end
    if field.biological_seal and bore.depth>field.biological_seal and not bore.biological_opened then
        if owners.contained(installation,tick) or not settings.global["ei-geothermal-mantle-bloom"].value then
            bore.biological_opened=true
        else
            geology.recover(field,tick)
            local seed_heat=math.min(field.reserve,24e6);field.reserve=field.reserve-seed_heat
            local colony=owners.release(installation.entity.surface,bore.position,installation.entity.force,tick,seed_heat)
            if colony then bore.biological_opened=true
            else field.reserve=field.reserve+seed_heat end
            bore.damaged=true;installation.enabled=false;installation.state="living-breach"
        end
    end
end

---@param installation WellInstallation
---@param tick MapTick
function model.alerts(installation,tick)
    local field=geology.state().fields[installation.field_id]
    local conditions={
        ["geothermal-service"]=installation.starved==true,
        ["geothermal-circulation"]=installation.state=="missing-return-capacity" or (installation.spacing and installation.spacing<24) or false,
        ["geothermal-stress"]=field and field.stress>=40 or false,
        ["geothermal-breach"]=field and field.rupture_since~=nil or false,
    }
    for id,active in pairs(conditions) do
        alerts.set_condition("operational",installation.id,id,active,{entity=installation.entity,source_id="geothermal:"..installation.id,
            message={"ei-alerts.name-"..id}},tick)
    end
end
return model
