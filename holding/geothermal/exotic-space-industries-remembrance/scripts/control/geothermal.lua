--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal lifecycle composition, containment and telemetry
-- loaded_by: control.lua
-- cadence: event dispatch and bounded tick work
-- forwarded_events: configure, contained, quenched, initialize, tick, on_built, on_removed, on_object_destroyed, on_cloned, on_moved, on_rotated, on_forces_merged, on_surface_removed, on_settings_pasted, on_settings_changed
-- storage_roots: storage.ei.geothermal, storage.ei.mantle_bloom
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: module schema changes only
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Lifecycle/feature composition only. control.lua owns event registration and cadence.
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local wells=require("scripts/control/geothermal-wells")
local incidents=require("scripts/control/geothermal-incidents")
local bloom=require("scripts/control/mantle-bloom")
local operations=require("scripts/control/geothermal-operations")
local balance=require("scripts/control/geothermal-balance")
local lib=require("lib/lib")
local scheduler=require("lib/runtime-scheduler")
local alerts=require("lib/alerts")
local model={geology=geology,wells=wells,bloom=bloom,operations=operations}
local owners={}
local prefix="ei-geothermal-"

---@param installation WellInstallation
---@param tick MapTick
---@return boolean
function model.contained(installation,tick)
    local entity=installation.entity
    if not lib.entity_check(entity) then return false end
    local found=entity.surface.find_entities_filtered{name=prefix.."containment-pylon",position=entity.position,radius=16,force=entity.force,limit=8}
    local count=0
    for _,pylon in ipairs(found) do
        local record=geology.state().installations[pylon.unit_number]
        if record and record.enabled and record.state=="containment-active" and lib.entity_check(record.pump) and record.pump.energy>=10000 and (record.membrane_until or 0)>tick then count=count+1 end
    end
    return count>=2
end

---@param installation WellInstallation
---@param tick MapTick
---@return boolean
function model.quenched(installation,tick)
    local entity=installation.entity;if not lib.entity_check(entity) then return false end
    local found=entity.surface.find_entities_filtered{name=prefix.."quench-assembly",position=entity.position,radius=16,force=entity.force,limit=8}
    for _,quench in ipairs(found) do
        local record=geology.state().installations[quench.unit_number]
        if record and record.enabled and (record.quench_until or 0)>=tick
            and lib.entity_check(record.pump) and record.pump.energy>=10000 then return true end
    end
    return false
end

---@param surface LuaSurface
---@param position MapPosition
---@param tick MapTick
---@return boolean
local function sterile(surface,position,tick)
    local found=surface.find_entities_filtered{name=prefix.."sterile-barrier",position=position,radius=1,limit=4}
    for _,barrier in ipairs(found) do
        local pylons=surface.find_entities_filtered{name=prefix.."containment-pylon",position=barrier.position,radius=16,force=barrier.force,limit=4}
        for _,pylon in ipairs(pylons) do
            local record=geology.state().installations[pylon.unit_number]
            if record and record.enabled and record.state=="containment-active" and (record.membrane_until or 0)>tick
                and lib.entity_check(record.pump) and record.pump.energy>=10000 then return true end
        end
    end
    return false
end

---@param installation WellInstallation
---@param tick MapTick
---@param dt number
local function auxiliary(installation,tick,dt)
    if installation.kind=="sterile-barrier" then
        installation.state=sterile(installation.entity.surface,installation.entity.position,tick) and "barrier-active" or "barrier-offline"
    elseif installation.kind=="containment-pylon" then
        if not lib.entity_check(installation.pump) or installation.pump.energy<10000 then installation.state="containment-offline";return end
        if (installation.membrane_until or 0)<=tick then
            local service=wells.service(installation);local inventory=service and service.entity.get_inventory(defines.inventory.crafter_input)
            if inventory and inventory.remove{name=prefix.."containment-membrane",count=1}==1 then installation.membrane_until=tick+3600 end
        end
        installation.state=(installation.membrane_until or 0)>tick and "containment-active" or "missing-membrane"
        if installation.state=="containment-active" then installation.pump.energy=math.max(0,installation.pump.energy-10000*dt) end
    elseif installation.kind=="vent-collector" then
        installation.output=0;installation.state="awaiting-vent"
    elseif installation.kind=="relief-stack" or installation.kind=="quench-assembly" then
        local entity=installation.entity;local field=geology.at(entity.surface,entity.position,tick)
        if not field or not lib.entity_check(installation.pump) or installation.pump.energy<10000 then return end
        if installation.kind=="quench-assembly" then
            local input_port=wells.fluid_port(entity,1);local water=input_port.fluid;installation.state="quench-starved"
            if water and water.name=="water" then
                geology.recover(field,tick)
                local steam=prototypes.fluid.steam
                local per_unit=math.max(1,steam.heat_capacity*(165-steam.default_temperature)-prototypes.fluid.water.heat_capacity*math.max(0,water.temperature-prototypes.fluid.water.default_temperature))
                local output_index=installation.output_index
                local output_port=wells.fluid_port(entity,output_index,true);local output=output_port.fluid
                local room=(not output or output.name=="steam") and output_port.capacity-(output and output.amount or 0) or 0
                local amount=math.min(10*dt,water.amount,room,installation.pump.energy/1000,field.reserve/per_unit)
                local removed=wells.port_take(input_port,amount);field.reserve=field.reserve-removed*per_unit
                local accepted=wells.port_write(output_port,"steam",removed,165)
                local rejected=removed-accepted;field.reserve=field.reserve+rejected*per_unit
                if rejected>0 then wells.port_write(input_port,"water",rejected,water.temperature) end
                field.stress=math.max(0,field.stress-accepted*0.05);installation.pump.energy=math.max(0,installation.pump.energy-accepted*1000)
                if accepted>=dt then installation.quench_until=tick+120;installation.state="quench-ready" end
            end
        elseif field.stress>40 then
            geology.recover(field,tick)
            local energy=math.min(field.reserve,2e6*dt,installation.pump.energy/0.02)
            local per_unit=prototypes.fluid[prefix.."hot-brine"].heat_capacity*275
            local amount=math.min(field.fluid,energy/per_unit)
            field.reserve=field.reserve-amount*per_unit;field.fluid=field.fluid-amount
            installation.pump.energy=math.max(0,installation.pump.energy-amount*per_unit*0.02)
            field.stress=math.max(0,field.stress-amount*0.05)
        end
    elseif installation.kind=="cultivation-vessel" then
        -- A sealed cultivation machine consumes native recipe feedstock and cannot seed a world colony.
        if installation.cultivation_bypass and installation.entity.is_crafting() and not model.contained(installation,tick) then
            local entity=installation.entity;local seed_heat=math.min(entity.energy,24e6);entity.energy=entity.energy-seed_heat
            local colony=bloom.release(entity.surface,entity.position,entity.force,tick,seed_heat)
            if not colony then entity.energy=entity.energy+seed_heat end
            installation.cultivation_bypass=false;installation.cultivation_tripped=true;installation.enabled=false
            installation.entity.disabled_by_script=true;installation.state="living-breach"
        end
    end
end

---@param installation WellInstallation
---@param tick MapTick
local function telemetry(installation,tick)
    incidents.alerts(installation,tick)
    local entity=installation.entity
    if installation.displayed_state~=installation.state then
        entity.custom_status={diode=installation.state=="operating" and defines.entity_status_diode.green or defines.entity_status_diode.yellow,
            label={"ei-geothermal.state-"..installation.state}}
        installation.displayed_state=installation.state
    end
    if not installation.circuit.enabled or not entity.force.technologies[prefix.."well-servicing"].researched then
        if lib.entity_check(installation.proxy) then
            local control=installation.proxy.get_or_create_control_behavior();control.enabled=false
            local section=control.get_section(1)
            if section and not installation.circuit.cleared then for index=1,section.filters_count do section.clear_slot(index) end end
        end
        installation.circuit.cleared=true
        return
    end
    if installation.kind=="heat-export-head" then wells.circuit_endpoint(installation) end
    if not lib.entity_check(installation.proxy) then
        installation.proxy=entity.surface.create_entity{name=prefix.."circuit-interface",position=entity.position,force=entity.force,raise_built=false}
        if not installation.proxy then return end
        installation.proxy.destructible=false;installation.proxy.minable_flag=false
        for _,id in ipairs{defines.wire_connector_id.circuit_red,defines.wire_connector_id.circuit_green} do
            local body=entity.get_wire_connector(id,true);local proxy=installation.proxy.get_wire_connector(id,true)
            if body and proxy then proxy.connect_to(body,false,defines.wire_origin.script) end
        end
    end
    local _,field=wells.context(installation)
    local values={field and field.layers[installation.layer or 1].temperature or 0,
        field and field.reserve/math.max(1,field.reserve_capacity)*100 or 0,
        field and (field.fluid/field.fluid_capacity-1)*100 or 0,field and field.stress or 0,
        installation.condition,installation.output/1000,field and field.sustainable/1000 or 0,
        installation.state=="operating" and 2 or installation.state=="commissioning" and 1 or 0,
        installation.starved and 1 or field and field.stress>=40 and 2 or 0,bloom.local_stage(entity.surface,entity.position)}
    local control=installation.proxy.get_or_create_control_behavior();control.enabled=true
    local section=control.get_section(1) or control.add_section()
    local filters={}
    for index,name in ipairs(installation.circuit.signals) do
        filters[#filters+1]={index=index,value={type="virtual",name=name,quality="normal"},min=math.floor(values[index] or 0)}
    end
    section.group="";section.active=true;section.multiplier=1
    for index=1,section.filters_count do section.clear_slot(index) end
    for index,filter in ipairs(filters) do filter.index=nil;filter.value.comparator="=";section.set_slot(index,filter) end
    installation.circuit.cleared=false
end

---@param context table
function model.configure(context)
    owners=context
    bloom.configure{protected_site=context.protected_site,protected_site_status=context.protected_site_status,sterile=sterile,threat_changed=function(entity,tick)
        if owners.gui then owners.gui.on_threat_changed(entity,tick) end
    end,keep_suspended=function(entity)
        local installation=wells.from_entity(entity)
        if not installation then return false end
        if installation.kind=="survey-station" or installation.kind=="cultivation-vessel" then
            return not installation.enabled or installation.cultivation_tripped
                or not settings.global["ei-geothermal-enabled"].value
                or installation.kind=="survey-station" and not installation.operation
        end
        return false
    end}
    incidents.configure{protected_site=context.protected_site,scar=context.scar,contained=model.contained,quenched=model.quenched,
        release=bloom.release,fluid_port=wells.fluid_port,port_write=wells.port_write,prepare_fluid_ports=wells.prepare_fluid_ports}
    wells.configure{contained=model.contained,quenched=model.quenched,penetrated=incidents.penetrated,extracted=incidents.extracted,
        before_step=incidents.update,auxiliary=auxiliary,telemetry=telemetry,clear_alerts=function(record,tick) alerts.clear_source("operational","geothermal:"..record.id,tick) end}
end

---@param tick MapTick
---@param fresh boolean
function model.initialize(tick,fresh)
    local s=geology.state();s.queue=scheduler.ensure_deadline_queue(s.queue);s.viewers=s.viewers or {}
    s.fluid_port_version=1 -- Existing installations reconcile only on their bounded visit.
    balance.initialize(s)
    bloom.state();bloom.force()
    operations.initialize(tick)
    if owners.gui then owners.gui.initialize(tick) end
    -- blueprint-ref: .codex/esir/blueprints/geothermal.md#native-preview
    -- A native preview has a bounded authored map, not new-world discovery.
    if fresh and not game.simulation and not s.intro_started then s.intro_started=true;s.intro={index=1} end
end

---@param tick MapTick
local function introductory_field(tick)
    local s=geology.state();if not s.intro then return end
    local surface=game.planets.nauvis and game.planets.nauvis.surface
    if not surface then s.intro=nil;return end
    local start=game.forces.player.get_spawn_position(surface)
    local i=s.intro.index;s.intro.index=i+1
    if i>256 then s.intro=nil;s.intro_result="no-valid-land";return end
    local angle=geology.hash(surface.map_gen_settings.seed,0,0,100)*math.pi*2+(i%16)*math.pi/8
    local radius=320+(math.floor((i-1)/16)%4)*192
    angle=angle+math.floor((i-1)/64)*math.pi/32
    local position={x=start.x+math.cos(angle)*radius,y=start.y+math.sin(angle)*radius}
    local map=surface.map_gen_settings
    if (map.width>0 and math.abs(position.x)>=map.width/2) or (map.height>0 and math.abs(position.y)>=map.height/2) then return end
    surface.request_to_generate_chunks(position,0);surface.force_generate_chunk_requests()
    if surface.get_tile(position).collides_with("water_tile") or owners.protected_site(surface,position) then return end
    if surface.count_entities_filtered{position=position,radius=8,type={"resource","assembling-machine","mining-drill","container","pipe","electric-pole","heat-pipe","transport-belt"},limit=1}>0 then return end
    local cx,cy=math.floor(position.x/512),math.floor(position.y/512)
    local key=surface.index..":"..cx..":"..cy;local already_admitted=s.cells[key]~=nil
    local field=geology.at(surface,position,tick)
    if not field then
        -- Never move a field another exploration path has already admitted.
        if already_admitted or s.fields[key] then return end
        field=geology.candidate(surface,cx,cy,true)
        if not field then return end
        field.position=position;field.radius=96;field.last_tick=tick
        s.fields[field.id]=field;s.cells[field.id]=field.id
    else
        local dx,dy=field.position.x-start.x,field.position.y-start.y
        local distance_squared=dx*dx+dy*dy
        if distance_squared>1024^2 or distance_squared<256^2 then return end
        surface.request_to_generate_chunks(field.position,0);surface.force_generate_chunk_requests()
        if surface.get_tile(field.position).collides_with("water_tile") or owners.protected_site(surface,field.position) then return end
        if surface.count_entities_filtered{position=field.position,radius=8,type={"resource","assembling-machine","mining-drill","container","pipe","electric-pole","heat-pipe","transport-belt"},limit=1}>0 then return end
    end
    field.introductory=true;s.intro_field=field.id;s.intro=nil;s.intro_result="ready"
end

---@param event EventData.on_tick
function model.tick(event)
    local s=storage.ei and storage.ei.geothermal;if not s then return end
    if s.intro then introductory_field(event.tick) end
    local budget=config.work_budgets[settings.global["ei-geothermal-work-budget"].value].growth
    local living=storage.ei.mantle_bloom and next(storage.ei.mantle_bloom.colonies)~=nil
    -- Reserve half for living colonies when environmental discovery is busy;
    -- unused discovery slots return to growth. Combined admission never exceeds 16.
    local admitted=geology.environment_tick(event.tick,owners.protected_site,living and math.floor(budget/2) or budget)
    wells.tick(event.tick);incidents.tick(event.tick);bloom.tick(event.tick,budget-admitted)
    operations.tick(event.tick)
    if owners.gui then owners.gui.tick(event.tick) end
end

---@param event ESIRBuildEvent
function model.on_built(event)
    if lib.entity_check(event.entity) and event.entity.type~="entity-ghost" then wells.register(event.entity,event.tick);operations.register(event.entity) end
end
---@param event ESIRCommittedEntityRemovalEvent
function model.on_removed(event)
    bloom.on_removed(event)
    if lib.entity_check(event.entity) then wells.remove(event.entity.unit_number,event.tick);operations.remove(event.entity.unit_number) end
end
---@param event EventData.on_object_destroyed
function model.on_object_destroyed(event)
    bloom.on_object_destroyed(event)
    local monitoring=operations.state()
    local monitored=monitoring and monitoring.destruction[event.registration_number]
    if monitored then operations.remove(monitored) end
    local s=storage.ei and storage.ei.geothermal
    local id=s and s.destruction and s.destruction[event.registration_number]
    if id then wells.remove(id,event.tick);operations.remove(id);s.destruction[event.registration_number]=nil end
end
---@param event EventData.on_entity_cloned
---@return boolean consumed
function model.on_cloned(event)
    local destination=event.destination;if not lib.entity_check(destination) then return false end
    if destination.name:sub(1,16)=="ei-mantle-bloom-" then destination.destroy{raise_destroy=false};return true end
    local source=lib.get_valid_entity(event.source)
    local encasements=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements
    local encased=source and encasements and encasements[source.unit_number]
    if encased and lib.entity_check(encased.cocoon) then
        -- Native cloning copies flags, but the new body has no cocoon owner.
        if encased.changed_minable then destination.minable_flag=encased.original_minable end
        if encased.changed_disabled then destination.disabled_by_script=encased.original_disabled end
    end
    if destination.name:sub(1,#prefix)~=prefix then return false end
    if destination.prototype.hidden then destination.destroy{raise_destroy=false};return true end
    -- blueprint-ref: .codex/esir/blueprints/geothermal.md#lifecycle
    -- A native craft holds its paid ingredients outside the local fluid buffers.
    -- Reset that copied batch before clearing its refunded fluids and stored energy.
    if destination.type=="assembling-machine" then
        local recipe,quality=destination.get_recipe()
        if recipe and not destination.prototype.fixed_recipe then
            destination.set_recipe(nil)
            destination.set_recipe(recipe,quality)
        end
        destination.crafting_progress=0
        destination.bonus_progress=0
        destination.products_finished=0
    end
    if destination.fluids_count>0 then destination.clear_fluids() end
    destination.energy=0
    if destination.name==prefix.."heat-export-head" then
        -- Native heat buffers clone independently of electrical energy. Only
        -- the new body loses copied heat; registration/load/move retain theirs.
        destination.temperature=destination.prototype.heat_buffer_prototype.default_temperature
    end
    wells.register(destination,event.tick)
    operations.register(destination)
    return false
end
---@param event EventData.script_raised_teleported
function model.on_moved(event)
    local entity=event.entity;if not lib.entity_check(entity) then return end
    operations.register(entity);operations.touch(entity.unit_number)
    local record=geology.state().installations[entity.unit_number];if not record then return end
    wells.remove(record.id,event.tick);wells.register(entity,event.tick)
    if record.kind=="cultivation-vessel" then
        -- Moving this native vessel is not an operator restart. A newly built
        -- replacement still receives the ordinary fresh installation state.
        local moved=geology.state().installations[entity.unit_number]
        if moved then moved.enabled=record.enabled;moved.cultivation_tripped=record.cultivation_tripped end
    end
end
---@param event EventData.on_player_rotated_entity
function model.on_rotated(event)
    local entity=lib.get_valid_entity(event.entity)
    if not entity then return end
    local state=storage.ei and storage.ei.geothermal
    local installation=state and state.installations[entity.unit_number]
    if installation then wells.update_orientation(installation) end
end

---@param event EventData.on_forces_merged
function model.on_forces_merged(event)
    geology.merge_forces(event.source_index,event.destination.index)
    operations.merge_forces(event.source_index,event.destination.index)
    local s=geology.state()
    for _,record in pairs(s.installations) do
        record.pair=nil;record.override=false
        scheduler.deadline_put(s.queue,record.id,event.tick+1)
    end
    bloom.force()
end
---@param event EventData.on_pre_surface_deleted|EventData.on_pre_surface_cleared
function model.on_surface_removed(event)
    operations.remove_surface(event.surface_index)
    local s=geology.state()
    for id,record in pairs(s.installations) do if not lib.entity_check(record.entity) or record.entity.surface.index==event.surface_index then wells.remove(id,event.tick) end end
    bloom.remove_surface(event.surface_index,event.tick);geology.remove_surface(event.surface_index)
end
---@param event EventData.on_entity_settings_pasted
function model.on_settings_pasted(event)
    local s=geology.state();local source=lib.get_valid_entity(event.source);local destination=lib.get_valid_entity(event.destination)
    local old=source and s.installations[source.unit_number];local new=destination and s.installations[destination.unit_number]
    if old and new and source.force==destination.force then
        operations.touch(new.id)
        new.circuit=table.deepcopy(old.circuit);new.enabled=old.enabled;new.request=math.min(1,old.request)
        new.permitted=1;new.override=false;local bore=s.bores[new.bore_id];if bore then bore.bypass=false end
    end
end
---@param event EventData.on_runtime_mod_setting_changed
function model.on_settings_changed(event)
    -- Native settings remain authoritative; queues and cleanup observe them at their next bounded visit.
end
return model
