--==============================================================================
-- ESIR FILE MAP
-- owns: native drilling operations, well pairs, reservoir custody and service
-- loaded_by: scripts/control/geothermal.lua, geothermal-gui.lua
-- cadence: bounded deadlines; active pairs target 60 ticks
-- forwarded_events: configure, write_fluid, take_fluid, fluid_port, port_write, port_take, output_index, prepare_fluid_ports, prepare_power_helper, set_rating, context, from_entity, circuit_endpoint, register, remove, start_survey, find_pair, service, update_orientation, step, tick
-- storage_roots: storage.ei.geothermal.installations, storage.ei.geothermal.queue
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: exact entity lifecycle and module schema changes
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Native buffers are physical custody; underground ledgers are owned only by geology.
local config=require("lib/geothermal-config")
local geology=require("scripts/control/geothermal-geology")
local lib=require("lib/lib")
local scheduler=require("lib/runtime-scheduler")
local model={}
local balance=require("scripts/control/geothermal-balance")
local prefix="ei-geothermal-"
local hooks={}
---@class WellInstallation
---@field id uint
---@field entity LuaEntity
---@field bore_id string?
---@field kind string
---@field worker LuaEntity?
---@field pump LuaEntity?
---@field pair uint?
---@field request number
---@field permitted number
---@field enabled boolean
---@field cultivation_tripped boolean? A breached vessel requires explicit operator restart; circuits cannot clear it.
---@field override boolean
---@field state string
---@field commissioned number
---@field last_tick MapTick
---@field output number Last actual thermal watts.
---@field condition number
---@field treatment_debt number
---@field service_debt number
---@field circuit table
---@field field_id string?
---@field rated number
---@field operation table?
---@field pending_service GeothermalServiceCharge? Accepted heat awaiting its shared field interval's actual extraction ratio.
---@field output_index integer? Live storage owning prototype outlet 2; recipes may compact/reorder boxes.
---@field fluid_port_version integer? Version 1 has drained the former closed output storage.

---@class GeothermalServiceCharge
---@field window GeothermalAccountingWindow
---@field energy number
---@field seconds number
---@field multiplier number
---@field maintenance number? Captured price; absent only on legacy pending work.

---@param callbacks table
function model.configure(callbacks) hooks=callbacks end

---@param entity LuaEntity
---@param index integer
---@param name string
---@param amount number
---@param temperature number
---@return number
function model.write_fluid(entity,index,name,amount,temperature)
    if amount<config.fluid_quantum or not lib.entity_check(entity) then return 0 end
    local previous=entity.get_fluid(index)
    if previous and previous.name~=name then return 0 end
    local old=previous and previous.amount or 0
    amount=math.max(0,math.min(amount,entity.get_fluid_capacity(index)-old))
    if amount<config.fluid_quantum then return 0 end
    local mixed=((previous and previous.temperature or temperature)*old+temperature*amount)/(old+amount)
    local actual=entity.set_fluid(index,{name=name,amount=old+amount,temperature=mixed})
    return math.max(0,actual-old)
end

---@param entity LuaEntity
---@param index integer
---@param amount number
---@return number
function model.take_fluid(entity,index,amount)
    if amount<config.fluid_quantum then return 0 end
    local removed=entity.remove_fluid(index,math.max(0,amount))
    return removed and removed.amount or 0
end

---@class GeothermalFluidPort
---@field entity LuaEntity
---@field index integer
---@field segment boolean
---@field fluid Fluid?
---@field capacity number
---@field filter string?

-- A script-owned, unreciped assembler does not pull into its local inputs.
-- Resolve the *connected* native endpoint, never a pipe found by proximity.
-- Local input stock takes precedence; output stock is flushed separately.
---@param entity LuaEntity
---@param index integer
---@param output boolean?
---@return GeothermalFluidPort
function model.fluid_port(entity,index,output)
    local owner,slot=entity,index
    local filter=entity.get_fluid_filter(index)
    local direction=output and "output" or "input"
    local peer_direction=output and "input" or "output"
    if output or not entity.get_fluid(index) then
        for _,connection in ipairs(entity.get_fluid_box_pipe_connections(index) or {}) do
            local target=connection.target;local target_index=connection.target_fluidbox_index
            if connection.connection_type=="normal" and (connection.flow_direction==direction or connection.flow_direction=="input-output")
                and lib.entity_check(target) and target_index then
                -- Recipe compaction can reorder storage. Verify the reciprocal
                -- connection instead of interpreting a prototype index as stock.
                local function reciprocal(candidate)
                    if candidate<1 or candidate>target.fluids_count then return false end
                    for _,peer in ipairs(target.get_fluid_box_pipe_connections(candidate) or {}) do
                        if peer.target==entity and peer.position.x==connection.target_position.x and peer.position.y==connection.target_position.y
                            and (peer.flow_direction==peer_direction or peer.flow_direction=="input-output") then return true end
                    end
                    return false
                end
                if reciprocal(target_index) then owner,slot=target,target_index
                else
                    for candidate=1,math.min(32,target.fluids_count) do
                        if reciprocal(candidate) then owner,slot=target,candidate;break end
                    end
                end
                if owner~=entity then break end
            end
        end
    end
    local segment=owner.has_fluid_segment(slot)
    local fluid,capacity
    if segment then fluid=owner.get_fluid_segment_fluid(slot);capacity=owner.get_fluid_segment_capacity(slot)
    else fluid=owner.get_fluid(slot);capacity=owner.get_fluid_capacity(slot) end
    if filter and fluid and fluid.name~=filter.name then fluid=nil end
    return {entity=owner,index=slot,segment=segment,fluid=fluid,capacity=capacity,filter=filter and filter.name}
end

---@param port GeothermalFluidPort
---@param name string
---@param amount number
---@param temperature number
---@return number
function model.port_write(port,name,amount,temperature)
    if amount<config.fluid_quantum or not lib.entity_check(port.entity) then return 0 end
    if port.filter and port.filter~=name then return 0 end
    if port.segment then
        return port.entity.add_fluid_segment_fluid(port.index,{name=name,amount=amount,temperature=temperature})
    end
    return model.write_fluid(port.entity,port.index,name,amount,temperature)
end

---@param port GeothermalFluidPort
---@param amount number
---@return number
function model.port_take(port,amount)
    if amount<config.fluid_quantum or not lib.entity_check(port.entity) then return 0 end
    if not port.fluid then return 0 end
    amount=math.min(amount,port.fluid.amount)
    if port.segment then
        local removed=port.entity.remove_fluid_segment_fluid(port.index,amount)
        return removed and removed.amount or 0
    end
    return model.take_fluid(port.entity,port.index,amount)
end

-- blueprint-ref: .codex/esir/blueprints/geothermal.md#native-fluid-ports
---@param entity LuaEntity
---@return integer?
function model.output_index(entity)
    if not lib.entity_check(entity) then return end
    for index=1,entity.fluids_count do
        local resolved=entity.get_fluid_box_prototype(index)
        for _,prototype in ipairs(resolved and (resolved.production_type and {resolved} or resolved) or {}) do
            if prototype.index==2 and prototype.production_type=="output" then return index end
        end
    end
end

---@param installation WellInstallation
---@return boolean ready
function model.prepare_fluid_ports(installation)
    if not lib.entity_check(installation.entity) then return false end
    local encasements=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements
    local encased=encasements and encasements[installation.id]
    if encased and lib.entity_check(encased.cocoon) then installation.state="encased";return false end
    local kind=installation.kind
    local legacy=kind=="production-wellhead" or kind=="sealed-loop-head" or kind=="vent-collector"
    if not legacy and kind~="quench-assembly" then return true end
    local entity=installation.entity
    -- Native recipe changes can compact storage; the originating port must be
    -- resolved again just like its connected peer before any local access.
    installation.output_index=model.output_index(entity)
    local output=installation.output_index
    if not output then installation.state="invalid-fluid-layout";return false end
    local destination=model.fluid_port(entity,output,true)
    if destination.entity~=entity then
        local local_stock=entity.get_fluid(output)
        if local_stock and local_stock.amount>=config.fluid_quantum then
            local removed=model.take_fluid(entity,output,local_stock.amount)
            local accepted=model.port_write(destination,local_stock.name,removed,local_stock.temperature)
            if removed>accepted then model.write_fluid(entity,output,local_stock.name,removed-accepted,local_stock.temperature) end
            local remaining=entity.get_fluid(output)
            if remaining and remaining.amount>=config.fluid_quantum then installation.state="legacy-output-blocked";return false end
        end
    end
    if installation.fluid_port_version then return true end
    if legacy and output~=2 then
        -- Old builds wrote accounted hot fluid into closed runtime storage 2.
        -- Only that local stock moves; connected segment totals never enter here.
        local prototype=entity.get_fluid_box_prototype(2)
        local connections=entity.get_fluid_box_pipe_connections(2)
        if not prototype or prototype.index~=3 or (connections and #connections>0) then
            installation.state="invalid-fluid-layout";return false
        end
        local old=entity.get_fluid(2)
        if old and old.amount>=config.fluid_quantum then
            local removed=model.take_fluid(entity,2,old.amount)
            local accepted=model.port_write(destination,old.name,removed,old.temperature)
            if removed>accepted then model.write_fluid(entity,2,old.name,removed-accepted,old.temperature) end
            local remaining=entity.get_fluid(2)
            if remaining and remaining.amount>=config.fluid_quantum then
                installation.state="legacy-output-blocked";return false
            end
        end
    end
    installation.fluid_port_version=1
    return true
end

---@param entity LuaEntity
---@param index integer
---@param name string
---@return number
local function available(entity,index,name)
    local fluid=model.fluid_port(entity,index).fluid
    return fluid and fluid.name==name and fluid.amount or 0
end

---@param installation WellInstallation
---@param enabled boolean
function model.set_rating(installation,enabled)
    local field=geology.state().fields[installation.field_id]
    if not field then return end
    local rated=enabled and (installation.kind=="sealed-loop-head" and 0.65 or 1) or 0
    field.rated_sum=math.max(0,field.rated_sum-(installation.rated or 0)+rated)
    field.requested_sum=math.max(0,field.requested_sum-(installation.weighted_request or 0)+rated*installation.request)
    installation.rated=rated;installation.weighted_request=rated*installation.request
end

---@param installation WellInstallation
---@return BoreSite?, GeothermalField?
function model.context(installation)
    local s=geology.state();return s.bores[installation.bore_id],s.fields[installation.field_id]
end

---@param installation WellInstallation
---@param name string
---@param snap_to_grid boolean?
---@return LuaEntity?
local function helper(installation,name,snap_to_grid)
    local entity=installation.entity
    local result=entity.surface.create_entity{name=name,position=entity.position,direction=entity.direction,force=entity.force,
        quality=entity.quality,raise_built=false,snap_to_grid=snap_to_grid}
    if result then result.destructible=false;result.minable_flag=false end
    return result
end

-- blueprint-ref: .codex/esir/blueprints/geothermal.md#power-helper-identity
---@param installation WellInstallation
---@return boolean Reconciliation succeeded; a failed replacement retains the old buffer.
function model.prepare_power_helper(installation)
    local name=config.pump_helpers[installation.kind]
    if not name then return true end
    if not lib.entity_check(installation.entity) then return false end
    local old=lib.get_valid_entity(installation.pump)
    if old and old.name==name then return true end
    local replacement=helper(installation,name,false)
    if not replacement then return false end
    local energy=old and old.energy or 0
    replacement.energy=energy
    -- No tick can run between creation and retirement. Do not commit a clipped
    -- transfer or discard the original if native destruction fails.
    if replacement.energy~=energy or (old and not old.destroy{raise_destroy=false}) then
        replacement.destroy{raise_destroy=false}
        return false
    end
    installation.pump=replacement
    return true
end

---@param entity LuaEntity?
---@return WellInstallation?
function model.from_entity(entity)
    if not lib.entity_check(entity) then return end
    local s=storage.ei and storage.ei.geothermal
    return s and (s.installations[entity.unit_number] or s.terminals and s.installations[s.terminals[entity.unit_number]])
end

---@param installation WellInstallation
---@return LuaEntity
function model.circuit_endpoint(installation)
    if installation.kind~="heat-export-head" then return installation.entity end
    -- Native heat pipes have no circuit connectors. Their small, selectable
    -- terminal is owned by the head and excluded from construction blueprints.
    if not lib.entity_check(installation.proxy) then
        local entity=installation.entity;local s=geology.state();s.terminals=s.terminals or {}
        installation.proxy=entity.surface.create_entity{name=prefix.."circuit-terminal",
            position={x=entity.position.x+1,y=entity.position.y+1},force=entity.force,raise_built=false}
        local terminal=installation.proxy
        if terminal then
            terminal.destructible=false;terminal.minable_flag=false
            terminal.get_or_create_control_behavior().enabled=false
            s.terminals[terminal.unit_number]=installation.id
        end
    end
    return installation.proxy or installation.entity
end

---@param entity LuaEntity
---@param tick MapTick
---@return WellInstallation?
function model.register(entity,tick)
    if not lib.entity_check(entity) or not entity.unit_number or entity.name:sub(1,#prefix)~=prefix then return end
    local kind=entity.name:sub(#prefix+1)
    local supported=config.rigs[entity.name] or ({["survey-station"]=true,["production-wellhead"]=true,["reinjection-wellhead"]=true,
        ["sealed-loop-head"]=true,["heat-export-head"]=true,["service-skid"]=true,["relief-stack"]=true,["vent-collector"]=true,
        ["containment-pylon"]=true,["sterile-barrier"]=true,["quench-assembly"]=true,["cultivation-vessel"]=true})[kind]
    if not supported then return end
    local s=geology.state();if s.installations[entity.unit_number] then return s.installations[entity.unit_number] end
    if not geology.planet(entity.surface) then entity.disabled_by_script=true;return end
    local installation={id=entity.unit_number,entity=entity,kind=kind,request=1,permitted=1,enabled=true,override=false,
        state="uncommissioned",commissioned=0,last_tick=tick,output=0,condition=100,treatment_debt=0,service_debt=0,
        circuit={enabled=false,input_enabled=false,signals=table.deepcopy(config.signals)},rated=0,force_index=entity.force.index}
    s.installations[installation.id]=installation
    s.destruction=s.destruction or {};installation.registration=script.register_on_object_destroyed(entity)
    s.destruction[installation.registration]=installation.id
    local is_bore=config.rigs[entity.name] or kind=="production-wellhead" or kind=="reinjection-wellhead" or kind=="sealed-loop-head" or kind=="heat-export-head"
    if is_bore then
        local bore=geology.bore(entity.surface,entity.position,entity.force,tick)
        if bore.installation and s.installations[bore.installation] then
            installation.state="occupied-bore";installation.enabled=false
        else bore.installation=installation.id;bore.bypass=false;bore.force_index=entity.force.index end
        installation.bore_id=bore.id;installation.field_id=bore.field_id;installation.condition=bore.condition
        installation.treatment_debt=bore.treatment_debt or 0;installation.service_debt=bore.service_debt or 0
        installation.pending_service=bore.pending_service;bore.pending_service=nil
        local field=s.fields[bore.field_id];if field then field.wells[installation.id]=true end
    end
    if config.rigs[entity.name] then
        entity.disabled_by_script=true
        installation.worker=helper(installation,entity.name.."-worker")
        if installation.worker then entity.add_fluid_box_linked_connection(1,installation.worker,1) end
    elseif kind=="survey-station" then
        entity.disabled_by_script=true;installation.state="ready-to-survey"
    elseif kind=="service-skid" then
        entity.disabled_by_script=true;installation.state="servicing"
    elseif kind=="cultivation-vessel" then
        installation.state="contained"
    else
        if entity.type=="assembling-machine" then entity.disabled_by_script=true end
        model.prepare_power_helper(installation)
    end
    if kind=="heat-export-head" then model.circuit_endpoint(installation) end
    if kind=="production-wellhead" or kind=="sealed-loop-head" or kind=="vent-collector" or kind=="quench-assembly" then
        installation.output_index=model.output_index(entity)
    end
    s.queue=scheduler.ensure_deadline_queue(s.queue);scheduler.deadline_put(s.queue,installation.id,tick+1)
    return installation
end

---@param id uint
---@param tick MapTick
function model.remove(id,tick)
    local s=geology.state();local installation=s.installations[id];if not installation then return end
    model.set_rating(installation,false)
    local bore,field=model.context(installation)
    if bore and bore.installation==id then
        bore.installation=nil;bore.bypass=false;bore.condition=installation.condition
        bore.treatment_debt=installation.treatment_debt;bore.service_debt=installation.service_debt;bore.pending_service=installation.pending_service
    end
    if field then field.wells[id]=nil end
    for _,key in ipairs{"worker","pump","proxy"} do
        local entity=installation[key]
        if lib.entity_check(entity) then
            if s.terminals then s.terminals[entity.unit_number]=nil end
            entity.destroy{raise_destroy=false}
        end
    end
    if installation.pair and s.installations[installation.pair] then
        s.installations[installation.pair].pair=nil
        scheduler.deadline_put(s.queue,installation.pair,tick+1)
    end
    if s.queue then scheduler.deadline_remove(s.queue,id) end
    if hooks.clear_alerts then hooks.clear_alerts(installation,tick) end
    if installation.registration then s.destruction[installation.registration]=nil end
    s.installations[id]=nil
end

---@param installation WellInstallation
---@param tick MapTick
---@return boolean, string?
function model.start_survey(installation,tick)
    local entity=installation.entity;if installation.kind~="survey-station" then return false,"not-surveyor" end
    local known=geology.knowledge(entity.force.index)
    local key=entity.surface.index..":"..math.floor(entity.position.x)..":"..math.floor(entity.position.y)
    if known.stations[key] then installation.report=known.stations[key];installation.state="survey-complete";return true end
    if installation.operation then return false,"survey-running" end
    local inventory=entity.get_inventory(defines.inventory.crafter_input)
    if not inventory or inventory.insert{name=prefix.."survey-token",count=1}~=1 then return false,"blocked-input" end
    installation.operation={finished=entity.products_finished,key=key,start=tick}
    entity.disabled_by_script=false;installation.state="surveying";return true
end

---@param installation WellInstallation
---@param tick MapTick
local function drill(installation,tick)
    local bore,field=model.context(installation);local entity=installation.entity;local rig=config.rigs[entity.name]
    local worker=installation.worker
    if not bore or not lib.entity_check(worker) then installation.state="missing-worker";return end
    if installation.operation then
        if worker.products_finished>installation.operation.finished then
            local output=worker.get_inventory(defines.inventory.crafter_output)
            if output then output.remove{name=prefix.."drill-receipt",count=1} end
            bore.depth=installation.operation.depth;bore.casing=math.max(bore.casing,rig.tier)
            bore.casing_sections=bore.casing_sections or {};bore.casing_sections[bore.depth/100]=rig.tier
            installation.operation=nil;geology.confirm(bore,tick)
            if bore.depth==100 then
                local samples=entity.get_inventory(defines.inventory.crafter_output)
                if samples then samples.insert{name=prefix.."core-sample",count=1} end
                if field and field.biological_seal and not field.sample_taken and entity.force.technologies[prefix.."subcrustal-thermobiology"].researched then
                    if samples and samples.insert{name=prefix.."dormant-sample",count=1}==1 then field.sample_taken=true end
                end
            end
            if hooks.penetrated then hooks.penetrated(installation,bore,field,tick) end
        else
            local boundary,reason=geology.boundary(bore,entity.force)
            if installation.operation.depth>boundary and (not bore.bypass or reason=="unresolved-boundary" or reason=="test-bore") then
                -- Native partial progress stays in its worker, but ownership or
                -- target changes cannot carry an old operator's authorization.
                worker.disabled_by_script=true;installation.state=reason;return
            end
            if not installation.enabled then installation.state="closed"
            elseif available(entity,1,"ei-drill-fluid")+available(worker,1,"ei-drill-fluid")<=0 and worker.energy<=0 then installation.state="missing-drill-fluid"
            else installation.state="drilling" end
            if field and installation.state=="drilling" and installation.operation.depth>field.geological_limit
                and (bore.casing<3 or not bore.deep_completion or not hooks.quenched(installation,tick)) then
                field.pending_causes=field.pending_causes or {};field.pending_causes["unsupported-drilling"]=0.5
            end
            return
        end
    end
    if bore.depth>=bore.target then bore.bypass=false;installation.state="target-reached";return end
    if not installation.enabled or bore.lost or bore.capped or bore.damaged then installation.state="closed";return end
    if bore.depth+100>rig.reach then installation.state="mechanical-limit";return end
    local boundary,reason=geology.boundary(bore,entity.force)
    if bore.depth+100>boundary and (not bore.bypass or reason=="unresolved-boundary" or reason=="test-bore") then installation.state=reason;return end
    local inventory=entity.get_inventory(defines.inventory.crafter_input)
    local casing=prefix..rig.casing.."-casing"
    if inventory.get_item_count(casing)<1 or inventory.get_item_count(prefix.."cutting-head")<1 then installation.state="missing-drill-materials";return end
    if available(entity,1,"ei-drill-fluid")+available(worker,1,"ei-drill-fluid")<=0 and worker.energy<=0 then installation.state="missing-drill-fluid";return end
    local resistance=1
    if field then for index,row in ipairs(field.layers) do if bore.depth+100>=row.depth then resistance=math.min(4,index) end end end
    worker.set_recipe(prefix.."drill-"..rig.tier.."-"..resistance)
    local input=worker.get_inventory(defines.inventory.crafter_input)
    -- One native operation at a time. No productivity/speed/beacon bonus can mint depth.
    local removed_casing=inventory.remove{name=casing,count=1};local removed_head=inventory.remove{name=prefix.."cutting-head",count=1}
    if removed_casing~=1 or removed_head~=1 then
        inventory.insert{name=casing,count=removed_casing};inventory.insert{name=prefix.."cutting-head",count=removed_head};return
    end
    input.insert{name=casing,count=1};input.insert{name=prefix.."cutting-head",count=1}
    installation.operation={depth=bore.depth+100,finished=worker.products_finished,start=tick}
    worker.disabled_by_script=false;installation.state="drilling"
end

---@param installation WellInstallation
---@return WellInstallation?
function model.find_pair(installation)
    local s=geology.state();local _,field=model.context(installation);if not field then return end
    local best,best_distance
    for _,id in ipairs(lib.sorted_scalar_keys(field.wells)) do
        local other=s.installations[id]
        if other and other.kind=="reinjection-wellhead" and lib.entity_check(other.entity) and other.entity.force==installation.entity.force then
            local x=other.entity.position.x-installation.entity.position.x;local y=other.entity.position.y-installation.entity.position.y
            local distance=math.sqrt(x*x+y*y)
            if distance<=128 and (not other.pair or other.pair==installation.id) and (not best_distance or distance<best_distance) then best,best_distance=other,distance end
        end
    end
    if best then
        installation.pair=best.id;best.pair=installation.id;installation.spacing=best_distance
        -- A paired production record owns both accounting visits. The reinjection
        -- head resumes its own deadline only if the pair is removed or invalidated.
        scheduler.deadline_remove(s.queue,best.id)
    end
    return best
end

---@param installation WellInstallation
---@return WellInstallation?
function model.service(installation)
    local entity=installation.entity
    local found=entity.surface.find_entities_filtered{name=prefix.."service-skid",position=entity.position,radius=16,force=entity.force,limit=8}
    table.sort(found,function(a,b) return a.unit_number<b.unit_number end)
    for _,skid in ipairs(found) do
        local record=geology.state().installations[skid.unit_number]
        local encased=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[skid.unit_number]
        if record and not (encased and lib.entity_check(encased.cocoon)) then return record end
    end
end

---@param installation WellInstallation
---@param energy number
---@param ratio number
---@param dt number
local function service_extraction(installation,energy,ratio,dt,service_multiplier,maintenance)
    local bore,field=model.context(installation);if not field then return end
    local layer=field.layers[installation.layer or 1]
    local intensity=config.upkeep(ratio)*(service_multiplier or layer.service)*config.planets[field.planet].treatment
        *(maintenance~=nil and maintenance or balance.ensure(field).maintenance)
    installation.treatment_debt=installation.treatment_debt+energy/60e6*intensity
    installation.service_debt=installation.service_debt+energy/360e9*intensity
    local service=model.service(installation);local missed=false
    if service and lib.entity_check(service.entity) then
        local skid=service.entity
        for i=1,skid.fluids_count do
            local port=model.fluid_port(skid,i);local fluid=port.fluid
            if fluid and fluid.name==prefix.."treatment-compound" then
                installation.treatment_debt=math.max(0,installation.treatment_debt-model.port_take(port,installation.treatment_debt))
            end
        end
        local inventory=skid.get_inventory(defines.inventory.crafter_input)
        if inventory and installation.service_debt>=1 then installation.service_debt=installation.service_debt-inventory.remove{name=prefix.."service-pack",count=math.floor(installation.service_debt)} end
    end
    missed=installation.treatment_debt>1 or installation.service_debt>=1
    local durability=1+0.4*lib.get_normalized_quality_factor(installation.entity)
    if missed then
        if energy>0 then installation.condition=math.max(0,installation.condition-0.03*dt*intensity/durability) end
    else installation.condition=math.min(100,installation.condition+0.02*dt) end
    if bore then bore.condition=installation.condition end
    installation.starved=missed
end

---@param installation WellInstallation
---@param dt number
local function inject(installation,dt)
    installation.return_rate=0
    local bore,field=model.context(installation);if not field or not bore or bore.depth<field.layers[1].depth or not installation.enabled then return end
    if not lib.entity_check(installation.pump) or installation.pump.energy<1000 then installation.state="no-pumping-power";return end
    local entity=installation.entity
    if entity.frozen then installation.state="frozen";return end
    local port=model.fluid_port(entity,1);local fluid=port.fluid
    if not fluid then installation.state="no-return-fluid";return end
    local name=fluid.name
    local conventional=name==prefix.."brine" or name=="water"
    local carrier=name==prefix.."thermal-carrier" or name==prefix.."anomalous-carrier"
    if not conventional and not carrier then installation.state="invalid-return-fluid";return end
    field.carriers=field.carriers or {}
    local current=conventional and field.fluid or (field.carriers[name] or 0)
    local amount=math.min(fluid.amount,field.fluid_capacity-current,1000*dt,installation.pump.energy/2000)
    local removed=model.port_take(port,amount)
    local bleed=0
    local producer=installation.pair and geology.state().installations[installation.pair]
    if conventional and name==prefix.."brine" and producer and producer.mineral_recovery and entity.force.technologies[prefix.."hydrothermal-mineral-recovery"].researched then
        -- A dry concentrate represents a treated bleed. Its finite ledger is debited
        -- before native insertion, independently of how often the carrier circulates.
        installation.bleed_credit=math.min(1,(installation.bleed_credit or 0)+removed/1000)
        local service=model.service(producer)
        local inventory=service and service.entity.get_inventory(defines.inventory.crafter_output)
        if inventory and installation.bleed_credit>=1 and removed>=10 then
            local selected
            for _,metal in ipairs{"iron","copper","sulfur","gold"} do
                if field.minerals[metal]>=1 and (not selected or field.minerals[metal]>field.minerals[selected]) then selected=metal end
            end
            if selected then
                field.minerals[selected]=field.minerals[selected]-1
                local accepted=inventory.insert{name=prefix..selected.."-concentrate",count=1}
                field.minerals[selected]=field.minerals[selected]+1-accepted
                bleed=accepted*10;installation.bleed_credit=installation.bleed_credit-accepted
            end
        end
    end
    if conventional then field.fluid=field.fluid+removed-bleed else field.carriers[name]=current+removed end
    installation.pump.energy=installation.pump.energy-removed*2000
    local cp=prototypes.fluid[name].heat_capacity
    geology.recover(field,installation.last_tick)
    field.reserve=math.min(field.reserve_capacity,field.reserve+(removed-bleed)*cp*math.max(0,fluid.temperature-25))
    installation.return_rate=removed/math.max(dt,1/60)
    installation.return_total=(installation.return_total or 0)+removed
    if removed>0 then installation.last_return_tick=installation.last_tick end
    if removed>0 then
        local shock=math.max(0,(installation.last_return_temperature or fluid.temperature)-fluid.temperature-30)*removed/1000
        field.pending_impulses=field.pending_impulses or {}
        field.pending_impulses["cold-injection"]=(field.pending_impulses["cold-injection"] or 0)+shock
        installation.last_return_temperature=fluid.temperature
    end
    installation.state=removed>0 and "reinjection" or "return-blocked"
end

---@param installation WellInstallation
---@param tick MapTick
---@param dt number
local function produce(installation,tick,dt)
    local bore,field=model.context(installation);installation.output=0
    if not bore or not field or bore.lost or bore.damaged or bore.capped or not installation.enabled then
        model.set_rating(installation,false);installation.state="closed";return
    end
    if bore.depth<field.layers[1].depth then model.set_rating(installation,false);installation.state="incomplete-bore";return end
    if installation.condition<=config.condition_trip and not installation.override then installation.state="service-trip";model.set_rating(installation,false);return end
    if field.stress>=config.stress_trip and not installation.override then installation.state="governor-trip";model.set_rating(installation,false);return end
    if not lib.entity_check(installation.pump) or installation.pump.energy<1000 then installation.state="no-pumping-power";model.set_rating(installation,false);return end
    local entity=installation.entity
    if entity.frozen then installation.state="frozen";model.set_rating(installation,false);return end
    local layer=geology.unlock_layer(field,bore.depth,tick);installation.layer=layer
    local kind=installation.kind;local route=installation.route or (kind=="heat-export-head" and "heat" or kind=="sealed-loop-head" and "sealed" or "steam")
    local pair=installation.pair and geology.state().installations[installation.pair]
    if route=="brine" or route=="intrusion" or route=="anomalous" then
        pair=pair or model.find_pair(installation)
        if pair and pair.last_tick<tick then model.step(pair,tick) end
        if not pair or not lib.entity_check(pair.entity) or pair.entity.force~=entity.force or not pair.enabled
            or pair.state=="encased" or pair.state=="invalid-return-fluid" or pair.entity.frozen or not lib.entity_check(pair.pump) or pair.pump.energy<1000 then
            installation.state="missing-return-capacity";model.set_rating(installation,false);return
        end
        if installation.commissioned>=config.commissioning_ticks-60 and (pair.return_total or 0)<=0 then
            installation.state="missing-return-capacity";model.set_rating(installation,false);return
        end
        if installation.commissioned>=config.commissioning_ticks and tick-(pair.last_return_tick or 0)>1800 then
            installation.state="missing-return-capacity";model.set_rating(installation,false);return
        end
    end
    if route=="steam" and layer>2 then installation.state="unsuitable-direct-steam";model.set_rating(installation,false);return end
    if route=="sealed" and layer<3 then installation.state="requires-hot-rock";model.set_rating(installation,false);return end
    if layer==3 and route~="sealed" and not field.stimulated then installation.state="requires-stimulation";model.set_rating(installation,false);return end
    if route=="heat" and layer<4 then installation.state="requires-intrusion";model.set_rating(installation,false);return end
    if route=="anomalous" and layer<5 then installation.state="requires-anomalous-seam";model.set_rating(installation,false);return end
    if route=="intrusion" and layer<4 then installation.state="requires-intrusion";model.set_rating(installation,false);return end
    if route=="anomalous" and hooks.contained and not hooks.contained(installation,tick) then installation.state="containment-offline";model.set_rating(installation,false);return end
    if layer>=5 and (not bore.deep_completion or not hooks.quenched(installation,tick)) then
        installation.state="requires-deep-completion";model.set_rating(installation,false);return
    end
    model.set_rating(installation,true)
    local ratio=field.rated_sum>0 and field.requested_sum/field.rated_sum or 0
    local power=field.sustainable*installation.weighted_request/math.max(installation.rated,field.rated_sum)
    power=math.min(power,balance.layer_power(field,layer)*installation.request*(kind=="sealed-loop-head" and 0.65 or 1))
    if pair then power=power*config.spacing(installation.spacing or 48) end
    if installation.condition<40 then power=power*math.max(0.25,installation.condition/40) end
    local ramp=math.min(1,(installation.commissioned+60)/config.commissioning_ticks)
    power=power*ramp
    local energy=math.min(power*dt,field.reserve,installation.pump.energy/0.02)
    -- Newly admitted wells can temporarily see an incomplete rating sum. The
    -- field's single one-second production window still bounds their combined
    -- debit; late records cannot bank catch-up production or invent overdrive.
    local limit=field.sustainable*math.max(1,math.min(1.5,ratio))
    energy=math.min(energy,math.max(0,limit-(field.window_energy or 0)))
    local accepted_energy=0
    if route=="heat" then
        local specific=entity.prototype.heat_buffer_prototype.specific_heat
        local room=math.max(0,(entity.prototype.heat_buffer_prototype.max_temperature-entity.temperature)*specific)
        local transferred=math.min(energy*config.heat_efficiency,room)
        field.reserve=field.reserve-transferred/config.heat_efficiency
        entity.temperature=entity.temperature+transferred/specific;accepted_energy=transferred/config.heat_efficiency
    else
        local output,temperature,source,input
        if route=="steam" then output,temperature,input="steam",165,"water"
        elseif route=="sealed" then output,temperature,input=prefix.."hot-sealed-fluid",400,prefix.."sealed-working-fluid"
        elseif route=="intrusion" then output,temperature,source=prefix.."hot-thermal-carrier",1000,prefix.."thermal-carrier"
        elseif route=="anomalous" then output,temperature,source=prefix.."anomalous-fluid",2000,prefix.."anomalous-carrier"
        else output,temperature,source=prefix.."hot-brine",field.layers[layer].temperature>=330 and 300 or 150,"reservoir" end
        local prototype=prototypes.fluid[output]
        local per_unit=prototype.heat_capacity*(temperature-prototype.default_temperature)
        local input_port=input and model.fluid_port(entity,1)
        local input_fluid=input_port and input_port.fluid
        if input_fluid and input_fluid.name==input then
            local incoming=prototypes.fluid[input]
            per_unit=per_unit-incoming.heat_capacity*math.max(0,input_fluid.temperature-incoming.default_temperature)
            -- A production head adds heat; it is not an unmetered cooler for a
            -- hotter incoming stream. Preserve that stream unchanged on stop.
            if per_unit<=0 then installation.state="input-too-hot";model.set_rating(installation,false);return end
        end
        local amount=energy/per_unit
        if input then amount=math.min(amount,available(entity,1,input)) end
        if source=="reservoir" then amount=math.min(amount,field.fluid)
        elseif source then
            -- A first-use carrier ledger is empty until actual reinjection. Its
            -- zero debit must be valid even when production is admitted first.
            field.carriers=field.carriers or {}
            field.carriers[source]=field.carriers[source] or 0
            amount=math.min(amount,field.carriers[source])
        end
        local output_index=installation.output_index
        local output_port=model.fluid_port(entity,output_index,true)
        local old=output_port.fluid
        if old and old.name~=output then amount=0 end
        amount=math.max(0,math.min(amount,output_port.capacity-(old and old.amount or 0)))
        -- Debit source custody before output; rejected writes return only the rejected debit.
        if input then amount=model.port_take(input_port,amount) end
        if source=="reservoir" then field.fluid=field.fluid-amount elseif source then field.carriers[source]=field.carriers[source]-amount end
        field.reserve=field.reserve-amount*per_unit
        local accepted=model.port_write(output_port,output,amount,temperature)
        local rejected=amount-accepted;field.reserve=field.reserve+rejected*per_unit
        if source=="reservoir" then field.fluid=field.fluid+rejected elseif source then field.carriers[source]=field.carriers[source]+rejected end
        if input and rejected>0 then model.port_write(input_port,input,rejected,input_fluid.temperature) end
        accepted_energy=accepted*per_unit
    end
    installation.pump.energy=math.max(0,installation.pump.energy-accepted_energy*0.02)
    installation.output=accepted_energy/math.max(dt,1/60)
    if accepted_energy>0 then installation.commissioned=math.min(config.commissioning_ticks,installation.commissioned+dt*60) end
    installation.state=accepted_energy<=0 and "output-blocked"
        or (installation.commissioned<config.commissioning_ticks and "commissioning" or "operating")
    installation.service_ratio=ratio
    if hooks.extracted then hooks.extracted(installation,field,accepted_energy,ratio,tick,dt) end
end

---@param installation WellInstallation
function model.update_orientation(installation)
    local worker=lib.get_valid_entity(installation.worker)
    if worker and lib.entity_check(installation.entity) and worker.direction~=installation.entity.direction then
        worker.direction=installation.entity.direction
    end
end

---@param installation WellInstallation
---@param tick MapTick
function model.step(installation,tick)
    if not lib.entity_check(installation.entity) then model.remove(installation.id,tick);return end
    model.prepare_power_helper(installation)
    -- A paired return well leaves the independent queue. Reconcile both ends
    -- before disabled/encased/global-pause exits, without advancing its work.
    local partner=installation.pair and geology.state().installations[installation.pair]
    if partner and partner.pair==installation.id then model.prepare_power_helper(partner) end
    model.update_orientation(installation)
    local dt=math.min(2,math.max(0,tick-installation.last_tick)/60);installation.last_tick=tick
    if installation.entity.force.index~=installation.force_index then
        local old=installation.pair and geology.state().installations[installation.pair]
        if old then old.pair=nil;scheduler.deadline_put(geology.state().queue,old.id,tick+1) end
        installation.force_index=installation.entity.force.index;installation.pair=nil;installation.override=false;installation.permitted=1
        installation.request=math.min(1,installation.request)
        local bore=geology.state().bores[installation.bore_id]
        if bore then bore.force_index=installation.force_index;bore.bypass=false end
        for _,key in ipairs{"worker","pump","proxy"} do if lib.entity_check(installation[key]) then installation[key].force=installation.entity.force end end
    end
    hooks.before_step(installation,tick)
    if installation.circuit.input_enabled and installation.entity.force.technologies[prefix.."well-servicing"].researched then
        local entity=model.circuit_endpoint(installation)
        local red,green=defines.wire_connector_id.circuit_red,defines.wire_connector_id.circuit_green
        local stop=entity.get_signal({type="virtual",name="signal-Z"},red,green)
        local enabled=entity.get_signal({type="virtual",name="signal-E"},red,green)
        local request=entity.get_signal({type="virtual",name="signal-Q"},red,green)
        installation.enabled=enabled>0 and stop<=0
        installation.request=lib.clamp(request/100,0,installation.permitted)
    end
    if not settings.global["ei-geothermal-enabled"].value then
        model.set_rating(installation,false);installation.output=0;installation.state="simulation-disabled"
        if lib.entity_check(installation.worker) then installation.worker.disabled_by_script=true end
        if installation.kind=="survey-station" or installation.kind=="cultivation-vessel" then installation.entity.disabled_by_script=true end
        return
    end
    if installation.kind=="production-wellhead" and installation.pair then
        local pair=geology.state().installations[installation.pair]
        if pair and lib.entity_check(pair.entity) and pair.entity.force==installation.entity.force and pair.pair==installation.id then
            if pair.last_tick<tick then model.step(pair,tick) end
        else
            installation.pair=nil
            if pair then pair.pair=nil;scheduler.deadline_put(geology.state().queue,pair.id,tick+1) end
        end
    end
    local encased=storage.ei.mantle_bloom and storage.ei.mantle_bloom.encasements[installation.id]
    if encased and lib.entity_check(encased.cocoon) then
        model.set_rating(installation,false);installation.output=0;installation.state="encased"
        if lib.entity_check(installation.worker) then installation.worker.disabled_by_script=true end
        hooks.telemetry(installation,tick);return
    end
    local bore,field=model.context(installation)
    if installation.enabled and bore and field and not bore.lost and not bore.damaged and not bore.capped
        and field.biological_seal and bore.depth>field.biological_seal and not bore.biological_opened then
        -- Reopening a sealed or replaced head must resolve an earlier blocked breach.
        hooks.penetrated(installation,bore,field,tick)
        if bore.damaged or bore.lost or not installation.enabled then
            model.set_rating(installation,false);installation.output=0
            if lib.entity_check(installation.worker) then installation.worker.disabled_by_script=true end
            if hooks.telemetry then hooks.telemetry(installation,tick) end
            return
        end
    end
    if not model.prepare_fluid_ports(installation) then
        model.set_rating(installation,false);installation.output=0
        if hooks.telemetry then hooks.telemetry(installation,tick) end
        return
    end
    if config.rigs[installation.entity.name] then
        if lib.entity_check(installation.worker) then installation.worker.disabled_by_script=not installation.enabled end
        drill(installation,tick)
    elseif installation.kind=="survey-station" then
        local operation=installation.operation
        if operation and installation.entity.products_finished>operation.finished then
            installation.entity.disabled_by_script=true
            installation.report=geology.survey(installation.entity.surface,installation.entity.position,installation.entity.force,tick)
            geology.knowledge(installation.entity.force.index).stations[operation.key]=installation.report
            installation.operation=nil;installation.state="survey-complete"
        elseif operation then
            installation.entity.disabled_by_script=not installation.enabled
            installation.state=installation.enabled and "surveying" or "closed"
        end
    elseif installation.kind=="reinjection-wellhead" then inject(installation,dt)
    elseif installation.kind=="production-wellhead" or installation.kind=="sealed-loop-head" or installation.kind=="heat-export-head" then
        -- Settle only a completed shared-field interval. Blocked neighbours and
        -- pump limits therefore cannot charge requested-but-unproduced overdrive.
        local pending=installation.pending_service
        if pending and pending.window.closed then
            service_extraction(installation,pending.energy,pending.window.ratio,pending.seconds,pending.multiplier,balance.service_price(pending))
            installation.pending_service=nil
        else service_extraction(installation,0,1,dt) end
        produce(installation,tick,dt)
    elseif installation.kind=="cultivation-vessel" then
        -- Bloom owns the suspended flag while encased (the guard above returns).
        -- Native recipe work must obey shutdown, including circuit requests.
        local running=installation.enabled and not installation.cultivation_tripped
        installation.entity.disabled_by_script=not running
        installation.state=installation.cultivation_tripped and "living-breach" or (running and "operating" or "closed")
        if running then hooks.auxiliary(installation,tick,dt) end
    elseif installation.enabled then hooks.auxiliary(installation,tick,dt)
    else installation.state="closed" end
    if hooks.telemetry then hooks.telemetry(installation,tick) end
end

---@param tick MapTick
function model.tick(tick)
    local s=storage.ei and storage.ei.geothermal;if not s or not s.queue then return end
    local budget=config.work_budgets[settings.global["ei-geothermal-work-budget"].value].pairs
    for _=1,budget do
        local id=scheduler.deadline_pop_due(s.queue,tick);if not id then break end
        local installation=s.installations[id]
        if installation then
            model.step(installation,tick)
            if s.installations[id] and not (installation.kind=="reinjection-wellhead" and installation.pair) then scheduler.deadline_put(s.queue,id,tick+60) end
        end
    end
end
return model
