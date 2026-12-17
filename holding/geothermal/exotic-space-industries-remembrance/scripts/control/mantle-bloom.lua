--==============================================================================
-- ESIR FILE MAP
-- owns: bounded colonies, biomass custody, native combat and reversible encasement
-- loaded_by: scripts/control/geothermal.lua
-- cadence: bounded growth, colony and rescue deadlines
-- forwarded_events: configure, state, force, can_encase, material_value, local_stage, nearby_colony, release, release_equipment, rescue_stage, contact, sterilize, sterilize_area, on_ground_impact, on_script_trigger_effect, on_removed, on_object_destroyed, tick, remove_surface, on_selected
-- storage_roots: storage.ei.mantle_bloom
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: module schema changes and bounded disable cleanup
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
-- Colony resources, native combat membership and reversible encasement; no tile replacement.
local config=require("lib/geothermal-config")
local lib=require("lib/lib")
local scheduler=require("lib/runtime-scheduler")
local alerts=require("lib/alerts")
local model={sterilize_effect=config.sterilize_effect,ground_impact_effect=config.ground_impact_effect}
local owners={}
-- Derived last-footprint cache; discardable across load and never authoritative.
---@type {x: number, y: number, radius: number, offsets: TilePosition[]}|nil
local sterile_mask
local prefix="ei-mantle-bloom-"
local supported={ ["assembling-machine"]=true,furnace=true,["mining-drill"]=true,lab=true,generator=true,
    ["burner-generator"]=true,boiler=true,pump=true,["offshore-pump"]=true,beacon=true,inserter=true,
    ["electric-energy-interface"]=true,["agricultural-tower"]=true }
local excluded={character=true,car=true,locomotive=true,["cargo-wagon"]=true,["fluid-wagon"]=true,["artillery-wagon"]=true,
    ["spider-vehicle"]=true,["entity-ghost"]=true,["tile-ghost"]=true,resource=true,tree=true,fish=true,corpse=true,unit=true}
local material_value={ ["assembling-machine"]=32,furnace=24,["mining-drill"]=32,lab=24,generator=32,
    reactor=64,["storage-tank"]=16,container=8,["logistic-container"]=12,["transport-belt"]=2,
    ["underground-belt"]=4,splitter=8,pipe=2,["pipe-to-ground"]=4,["electric-pole"]=4,wall=4 }

---@class BloomColony
---@field id uint
---@field surface_index uint
---@field origin MapPosition
---@field biomass number Total living/occupied/mobile/stored mass, not only stock.
---@field stock number Unallocated biomass.
---@field heat number Joules available for activity.
---@field stage integer
---@field cells table<string, table>
---@field cell_order string[]
---@field connectivity_dirty boolean?
---@field occupied integer
---@field roots table<uint, boolean>
---@field organs table<uint, boolean>
---@field mobiles table<uint, boolean>
---@field organ_count integer
---@field mobile_count integer
---@field tokens number
---@field growth_multiplier number? Applied rate through last_tick; legacy colonies use 1.
---@field last_tick MapTick
---@field frontier table

---@class Encasement
---@field entity LuaEntity
---@field colony uint
---@field started MapTick
---@field last_contact MapTick
---@field cocoon LuaEntity?
---@field deadline MapTick?
---@field encased_at MapTick? Captured when the cocoon forms.
---@field rescue_duration integer? Captured duration in ticks; legacy cocoons retain 10800.
---@field contact_visual LuaEntity? Neutral, nonselectable derived ground art; no colony membership.
---@field presentation_band integer? Four-stage atlas offset, independent of rescue duration.
---@field changed_disabled boolean
---@field changed_minable boolean
---@field original_disabled boolean
---@field original_minable boolean

---@class PendingSterilization
---@field surface_index uint
---@field position TilePosition
---@field expiry MapTick Latest impact deadline, never extended by service latency.

---@param context table
function model.configure(context) owners=context end
---@return table
function model.state()
    storage.ei=storage.ei or {}
    storage.ei.mantle_bloom=storage.ei.mantle_bloom or {version=1,next_id=0,colonies={},members={},encasements={},queue=scheduler.ensure_deadline_queue(),encasement_queue=scheduler.ensure_deadline_queue(),cleanup=false}
    storage.ei.mantle_bloom.balance_version=1 -- Legacy records reconcile at their own bounded visit.
    storage.ei.mantle_bloom.presentation_version=1 -- Optional art references repair at the same bounded visit.
    local s=storage.ei.mantle_bloom
    s.destruction=s.destruction or {};s.sterilized=s.sterilized or {}
    s.sterile_queue=scheduler.ensure_deadline_queue(s.sterile_queue)
    s.sterilization_version=2 -- Existing ledger/heap entries stay authoritative.
    s.pending_ground=s.pending_ground or {}
    s.pending_ground_queue=scheduler.ensure_deadline_queue(s.pending_ground_queue)
    return s
end
---@return LuaForce
function model.force()
    local force=game.forces[config.force_name] or game.create_force(config.force_name)
    for _,other in pairs(game.forces) do
        if other~=force and other.name~="neutral" then force.set_friend(other,false);force.set_cease_fire(other,false);other.set_friend(force,false);other.set_cease_fire(force,false) end
    end
    return force
end

---@param surface LuaSurface
---@param position MapPosition
---@param tick MapTick
---@return boolean
local function allowed_ground(surface,position,tick)
    if not surface.is_chunk_generated({math.floor(position.x/32),math.floor(position.y/32)}) then return false end
    if surface.get_tile(position).collides_with("water_tile") then return false end
    if owners.protected_site and owners.protected_site(surface,position) then return false end
    if owners.sterile and owners.sterile(surface,position,tick) then return false end
    local s=model.state();local key=surface.index..":"..math.floor(position.x)..":"..math.floor(position.y)
    if (s.sterilized[key] or 0)>tick then return false end
    local pending=s.pending_ground[key]
    if pending and pending.expiry>tick then return false end
    return true
end

---@param entity LuaEntity
---@return boolean
function model.can_encase(entity)
    return lib.entity_check(entity) and entity.unit_number~=nil and entity.destructible and entity.health~=nil
        and entity.force.name~=config.force_name and entity.force.name~="neutral" and not excluded[entity.type]
        and entity.prototype.selectable_in_game and entity.type~="simple-entity" and entity.name~="ei-artifact-flag"
        and not (owners.protected_site and owners.protected_site(entity.surface,entity.position))
end

---@param entity LuaEntity
---@return number
function model.material_value(entity)
    local box=entity.bounding_box
    local area=(box.right_bottom.x-box.left_top.x)*(box.right_bottom.y-box.left_top.y)
    return math.min(64,math.max(material_value[entity.type] or 4,math.ceil(area*2)))
end

---@param surface LuaSurface
---@param position MapPosition
---@return integer
function model.local_stage(surface,position)
    local s=storage.ei and storage.ei.mantle_bloom
    if not s or not next(s.colonies) then return 0 end
    local stage=0
    for _,entity in ipairs(surface.find_entities_filtered{position=position,radius=32,force=config.force_name,limit=32}) do
        local member=s.members[entity.unit_number];local colony=member and s.colonies[member.colony]
        if colony then stage=math.max(stage,config.bloom_stage(colony.biomass)) end
    end
    return stage
end

---@param surface LuaSurface
---@param position MapPosition
---@return BloomColony?
function model.nearby_colony(surface,position)
    local s=storage.ei and storage.ei.mantle_bloom;if not s or not next(s.colonies) then return end
    local selected
    for _,entity in ipairs(surface.find_entities_filtered{position=position,radius=32,force=config.force_name,limit=32}) do
        local member=s.members[entity.unit_number];local colony=member and s.colonies[member.colony]
        if colony and (not selected or colony.id<selected.id) then selected=colony end
    end
    return selected
end

---@param colony BloomColony
---@param kind string
---@param position MapPosition
---@param mass number
---@param tick MapTick
---@param seed boolean?
---@return LuaEntity?
local function spawn(colony,kind,position,mass,tick,seed)
    local mobile=kind=="scavenger" or kind=="carrier"
    local organ=kind~="blight" and kind~="cocoon" and not mobile
    if mobile and colony.mobile_count>=config.colony_mobile_cap or organ and colony.organ_count>=config.colony_organ_cap then return end
    if not seed and (colony.stock<mass or colony.heat<mass*10000) then return end
    local surface=game.surfaces[colony.surface_index];if not surface then return end
    -- Nearby native placement can move away from a previously checked origin.
    -- Every final body destination keeps the same protection and sterile checks.
    if not allowed_ground(surface,position,tick) then return end
    local name=prefix..kind
    if not surface.can_place_entity{name=name,position=position,force=config.force_name} then return end
    if not seed then colony.stock=colony.stock-mass;colony.heat=colony.heat-mass*10000 end
    -- Cocoon artwork is centred on an existing body, including even-sized
    -- machines whose centre is not on this three-tile prototype's build grid.
    local entity=surface.create_entity{name=name,position=position,force=config.force_name,raise_built=false,
        snap_to_grid=kind~="cocoon"}
    if not entity then if not seed then colony.stock=colony.stock+mass;colony.heat=colony.heat+mass*10000 end;return end
    local member={entity=entity,colony=colony.id,kind=kind,mass=mass,anchor=math.floor(position.x)..":"..math.floor(position.y)}
    local s=model.state();s.members[entity.unit_number]=member
    member.registration=script.register_on_object_destroyed(entity);s.destruction[member.registration]=entity.unit_number
    if mobile then colony.mobiles[entity.unit_number]=true;colony.mobile_count=colony.mobile_count+1
    elseif organ then colony.organs[entity.unit_number]=true;colony.organ_count=colony.organ_count+1 end
    if kind=="root" then colony.roots[entity.unit_number]=true end
    return entity
end

---@param surface LuaSurface
---@param position MapPosition
---@param victim_force LuaForce
---@param tick MapTick
---@return BloomColony?
function model.release(surface,position,victim_force,tick,seed_heat)
    if not settings.global["ei-geothermal-mantle-bloom"].value or not allowed_ground(surface,position,tick) then return end
    model.force();local s=model.state();s.next_id=s.next_id+1
    local colony={id=s.next_id,surface_index=surface.index,origin={x=position.x,y=position.y},biomass=96,stock=32,heat=seed_heat or 0,
        seed_biomass=96,consumed_biomass=0,lost_biomass=0,stage=1,cells={},cell_order={},occupied=0,roots={},organs={},mobiles={},
        organ_count=0,mobile_count=0,tokens=0,last_tick=tick,growth_multiplier=settings.global["ei-geothermal-bloom-growth-multiplier"].value,
        frontier=scheduler.ensure_queue(),frontier_records={},victim_force=victim_force.index}
    s.colonies[colony.id]=colony
    -- A breach occurs under existing equipment; place the root on nearby valid ground without replacing it.
    local root_position=surface.find_non_colliding_position(prefix.."root",position,16,1)
    if not root_position then s.colonies[colony.id]=nil;return end
    local root=spawn(colony,"root",root_position,64,tick,true)
    if not root then s.colonies[colony.id]=nil;return end
    local x,y=math.floor(root_position.x),math.floor(root_position.y);local key=x..":"..y
    local first={x=x,y=y,root=root.unit_number,key=key};colony.frontier_records[key]=first
    scheduler.queue_push_unique(colony.frontier,key,first)
    scheduler.deadline_put(s.queue,colony.id,tick+1)
    alerts.record_incident("operational","geothermal-bloom",{entity=root,force=victim_force,message={"ei-alerts.name-geothermal-bloom"}},tick)
    if owners.threat_changed then owners.threat_changed(root,tick) end
    return colony
end

---@param record Encasement
local function clear_contact_visual(record)
    if lib.entity_check(record.contact_visual) then record.contact_visual.destroy() end
    record.contact_visual=nil
end

---@param entity LuaEntity Valid target; callers already checked its lifetime.
---@return integer
local function presentation_band(entity)
    local box=entity.bounding_box
    local extent=math.max(box.right_bottom.x-box.left_top.x,box.right_bottom.y-box.left_top.y)
    for band,size in ipairs(config.encasement_size_bands) do if extent<=size+0.01 then return band end end
    return #config.encasement_size_bands
end

-- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#threat-presentation
---@param record Encasement
local function reconcile_contact_visual(record)
    local entity=record.entity;local band=presentation_band(entity)
    local visual=lib.get_valid_entity(record.contact_visual)
    if visual and visual.surface~=entity.surface then clear_contact_visual(record);visual=nil end
    if visual and (visual.position.x~=entity.position.x or visual.position.y~=entity.position.y) then
        if not visual.teleport(entity.position,nil,false,false) then clear_contact_visual(record);visual=nil end
    end
    if not visual then
        visual=entity.surface.create_entity{name=prefix.."contact",position=entity.position,force="neutral",snap_to_grid=false}
        record.contact_visual=visual
        if visual then visual.destructible=false;visual.minable_flag=false end
    end
    if visual then visual.graphics_variation=band end
    record.presentation_band=band
end

---@param record Encasement
---@param tick MapTick
function model.release_equipment(record,tick)
    clear_contact_visual(record)
    if record.registration then model.state().destruction[record.registration]=nil end
    local entity=record.entity
    if lib.entity_check(entity) then
        if record.changed_disabled and entity.disabled_by_script then
            -- A machine owner may have received shutdown while the cocoon held
            -- this flag. Release cannot briefly restart that native operation.
            entity.disabled_by_script=record.original_disabled or (owners.keep_suspended and owners.keep_suspended(entity)) or false
        end
        if record.changed_minable and not entity.minable_flag then entity.minable_flag=record.original_minable end
        alerts.clear_source("operational","encasement:"..entity.unit_number,tick)
    end
end

-- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#operational-settings
---@param record Encasement
---@param tick MapTick
---@return integer
function model.rescue_stage(record,tick)
    local duration=record.rescue_duration or config.rescue_ticks
    local started=record.encased_at or ((record.deadline or tick)-duration)
    return math.min(4,1+math.floor(math.max(0,tick-started)/math.max(1,duration)*4))
end

---@param entity LuaEntity
---@param colony BloomColony
---@param tick MapTick
function model.contact(entity,colony,tick)
    if not model.can_encase(entity) then return end
    local s=model.state();local record=s.encasements[entity.unit_number]
    if not record then
        record={entity=entity,colony=colony.id,started=tick,last_contact=tick};s.encasements[entity.unit_number]=record
        record.registration=script.register_on_object_destroyed(entity);s.destruction[record.registration]=entity.unit_number
        scheduler.deadline_put(s.encasement_queue,entity.unit_number,tick+60)
        if owners.threat_changed then owners.threat_changed(entity,tick) end
    elseif record.colony~=colony.id then return end
    record.last_contact=tick
    if not record.cocoon then reconcile_contact_visual(record) end
    if not record.cocoon and tick-record.started>=config.contact_ticks then
        local cocoon=spawn(colony,"cocoon",entity.position,4,tick)
        if not cocoon then return end
        record.cocoon=cocoon;record.encased_at=tick
        cocoon.graphics_variation=((record.presentation_band or presentation_band(entity))-1)*4+1
        clear_contact_visual(record)
        record.rescue_duration=settings.global["ei-geothermal-rescue-seconds"].value*60
        record.deadline=tick+record.rescue_duration
        record.original_disabled=entity.disabled_by_script;record.original_minable=entity.minable_flag
        record.changed_disabled=supported[entity.type] and entity.is_updatable and not record.original_disabled or false
        record.changed_minable=record.original_minable
        if record.changed_disabled then entity.disabled_by_script=true end
        if record.changed_minable then entity.minable_flag=false end
        s.members[cocoon.unit_number].encased=entity.unit_number
        alerts.set_condition("operational",entity.unit_number,"geothermal-encased",true,{entity=entity,
            source_id="encasement:"..entity.unit_number,message={"ei-geothermal.rescue-countdown",record.rescue_duration/60}},tick)
    end
end

---@param colony BloomColony
---@param position MapPosition
---@param tick MapTick
local function feed(colony,position,tick,siphon)
    local surface=game.surfaces[colony.surface_index]
    local nearby=surface.find_entities_filtered{position=position,radius=siphon and 8 or 4,force={config.force_name,"neutral"},invert=true,limit=12}
    table.sort(nearby,function(a,b) return (a.unit_number or 0)<(b.unit_number or 0) end)
    for _,entity in ipairs(nearby) do
        if model.can_encase(entity) then
            if lib.is_within_range_squared(position,entity.position,16) then model.contact(entity,colony,tick) end
            local allowance=siphon and 4e6 or 1e6
            if entity.type=="heat-pipe" or entity.type=="reactor" then
                local heat=entity.prototype.heat_buffer_prototype
                local energy=math.min(allowance,math.max(0,entity.temperature-25)*heat.specific_heat)
                entity.temperature=entity.temperature-energy/heat.specific_heat;colony.heat=math.min(1e9,colony.heat+energy)
            else
                -- Active recipe storages can differ from the prototype's ports.
                -- Read only this entity's current local storage, never its segment.
                for index=1,entity.fluids_count do
                    local fluid=entity.get_fluid(index)
                    if fluid and fluid.temperature>60 then
                        local per_unit=prototypes.fluid[fluid.name].heat_capacity*(fluid.temperature-25)
                        local removed=entity.remove_fluid(index,math.min(fluid.amount,allowance/per_unit))
                        if removed then colony.heat=math.min(1e9,colony.heat+removed.amount*per_unit) end
                        break
                    end
                end
            end
        end
    end
end

---@param colony BloomColony
local function reconnect(colony)
    colony.connectivity_dirty=false
    colony.connectivity={queue=scheduler.ensure_queue(),seen={},sweep=1,members=nil,member_cursor=1}
    for _,id in ipairs(lib.sorted_scalar_keys(colony.roots)) do
        local member=model.state().members[id]
        if member and lib.entity_check(member.entity) then
            local x,y=math.floor(member.entity.position.x),math.floor(member.entity.position.y)
            scheduler.queue_push_unique(colony.connectivity.queue,x..":"..y,{x=x,y=y,key=x..":"..y})
        end
    end
end

---@param colony BloomColony
---@param key string
local function remove_cell(colony,key)
    local cell=colony.cells[key];if not cell then return end
    -- Dense occupied membership is bounded by the live tile cap, even after
    -- repeated reclamation/regrowth. Swap removal must revisit the moved cell.
    local index=cell.index;local last=colony.cell_order[#colony.cell_order]
    if index then
        colony.cell_order[index]=last;colony.cell_order[#colony.cell_order]=nil
        if last~=key then colony.cells[last].index=index end
        local work=colony.connectivity
        if work and index<work.sweep then work.sweep=index end
    end
    colony.cells[key]=nil;colony.occupied=colony.occupied-1
    colony.connectivity_dirty=true
    if not colony.connectivity then reconnect(colony) end
end

---@param colony BloomColony
---@param tick MapTick
local function connectivity_step(colony,tick)
    local work=colony.connectivity
    local first=scheduler.queue_peek(work.queue)
    local point=first and scheduler.queue_pop(work.queue,first.key)
    if point then
        local key=point.x..":"..point.y
        if not work.seen[key] then
            work.seen[key]=true
            for _,offset in ipairs{{1,0},{-1,0},{0,1},{0,-1}} do
                local x,y=point.x+offset[1],point.y+offset[2];local adjacent=x..":"..y
                if colony.cells[adjacent] and not work.seen[adjacent] then scheduler.queue_push_unique(work.queue,adjacent,{x=x,y=y,key=adjacent}) end
            end
        end
    else
        local key=colony.cell_order[work.sweep];work.sweep=work.sweep+1
        if not key then
            if not work.members then
                work.members=lib.sorted_scalar_keys(colony.organs)
                for _,id in ipairs(lib.sorted_scalar_keys(colony.mobiles)) do work.members[#work.members+1]=id end
            end
            local id=work.members[work.member_cursor];work.member_cursor=work.member_cursor+1
            if not id then
                colony.connectivity=nil
                if colony.connectivity_dirty then reconnect(colony) end
                return
            end
            local member=model.state().members[id]
            if member then member.detached=not work.seen[member.anchor] end
            return
        end
        local cell=colony.cells[key]
        if cell and not work.seen[key] then
            if lib.entity_check(cell.entity) then cell.entity.die(game.forces.neutral) end
            if colony.cells[key] then remove_cell(colony,key);colony.biomass=math.max(0,colony.biomass-1);colony.lost_biomass=colony.lost_biomass+1 end
        end
    end
end

---@param colony BloomColony
---@param tick MapTick
local function grow(colony,tick)
    local first=scheduler.queue_peek(colony.frontier)
    local candidate=first and scheduler.queue_pop(colony.frontier,first.key);if not candidate then return end
    colony.frontier_records=colony.frontier_records or {};colony.frontier_records[candidate.key or candidate.x..":"..candidate.y]=nil
    local root=model.state().members[candidate.root]
    if not root or not lib.entity_check(root.entity) then return end
    local position={x=candidate.x+0.5,y=candidate.y+0.5};local key=candidate.x..":"..candidate.y
    if colony.cells[key] then return end
    if not lib.is_within_range_squared(position,root.entity.position,config.root_radius^2) then return end
    local connected=math.floor(root.entity.position.x)==candidate.x and math.floor(root.entity.position.y)==candidate.y
    for _,d in ipairs{{1,0},{0,1},{-1,0},{0,-1}} do
        if colony.cells[(candidate.x+d[1])..":"..(candidate.y+d[2])] then connected=true;break end
    end
    if not connected then return end
    local surface=game.surfaces[colony.surface_index]
    if not allowed_ground(surface,position,tick) then return end
    if colony.occupied>=config.colony_tile_cap then
        colony.saturated=true;colony.frontier_records[key]=candidate;scheduler.queue_push_unique(colony.frontier,key,candidate);return
    end
    colony.saturated=false
    local blight=spawn(colony,"blight",position,1,tick)
    if not blight then colony.frontier_records[key]=candidate;scheduler.queue_push_unique(colony.frontier,key,candidate);return end
    colony.cell_order[#colony.cell_order+1]=key
    colony.cells[key]={entity=blight,root=candidate.root,index=#colony.cell_order};colony.occupied=colony.occupied+1
    model.state().members[blight.unit_number].cell=key
    -- Rotate cardinal admission deterministically; adjacency itself is the growth route.
    local offsets={{1,0},{0,1},{-1,0},{0,-1}}
    local offset=(colony.occupied+colony.id)%4
    for i=1,4 do
        local d=offsets[(i+offset-1)%4+1];local x,y=candidate.x+d[1],candidate.y+d[2];local adjacent=x..":"..y
        if not colony.cells[adjacent] and not colony.frontier_records[adjacent] then
            local next_cell={x=x,y=y,root=candidate.root,key=adjacent};colony.frontier_records[adjacent]=next_cell
            scheduler.queue_push_unique(colony.frontier,adjacent,next_cell)
        end
    end
    feed(colony,position,tick)
    if colony.stage>=3 and colony.occupied%128==0 then colony.root_pending=true end
    if colony.stage>=2 and colony.occupied%16==0 and not colony.root_pending then
        local kind=colony.stage>=4 and ({"siphon","brood-loom","furnace"})[(colony.organ_count%3)+1] or "node"
        local place=surface.find_non_colliding_position(prefix..kind,position,4,1)
        if place and allowed_ground(surface,place,tick) then
            local organ=spawn(colony,kind,place,kind=="node" and 16 or 64,tick)
            if organ then model.state().members[organ.unit_number].anchor=key end
        end
    end
    if colony.stage>=3 and colony.stock>=256 and colony.root_pending then
        local place=surface.can_place_entity{name=prefix.."root",position=position,force=config.force_name} and position
        if place then
            local new_root=spawn(colony,"root",place,256,tick)
            if new_root then
                colony.root_pending=false
                -- The new root was bought on connected occupied ground. Transfer
                -- adjacent pending fronts to it so its own radius can extend growth.
                for _,d in ipairs(offsets) do
                    local adjacent=(candidate.x+d[1])..":"..(candidate.y+d[2])
                    local front=colony.frontier_records[adjacent]
                    if front then front.root=new_root.unit_number end
                end
            end
        end
    end
end

---@param colony BloomColony
---@param tick MapTick
local function organ_step(colony,tick)
    local s=model.state();local ids=lib.sorted_scalar_keys(colony.organs)
    if #ids==0 then return end
    colony.organ_cursor=(colony.organ_cursor or 0)%#ids+1
    local member=s.members[ids[colony.organ_cursor]]
    if not member or not lib.entity_check(member.entity) then return end
    local entity=member.entity
    if member.detached or not next(colony.roots) then entity.damage(20,game.forces.neutral,"fire");return end
    feed(colony,entity.position,tick,member.kind=="siphon")
    if colony.saturated or colony.mobile_count>=config.colony_mobile_cap or colony.organ_count>=config.colony_organ_cap then
        -- At a cap, invest stock in an existing organ. Allocation changes form,
        -- never total biomass; destruction still debits the entire upgraded mass.
        local investment=math.min(8,colony.stock,math.max(0,192-member.mass))
        if investment>0 and colony.heat>=investment*10000 then
            colony.stock=colony.stock-investment;member.mass=member.mass+investment;colony.heat=colony.heat-investment*10000
            entity.health=math.min(entity.max_health,entity.health+investment*10)
        end
    end
    if member.kind=="brood-loom" or member.kind=="root" and colony.stage>=2 then
        local kind=colony.stage>=4 and "carrier" or "scavenger"
        local position=entity.surface.find_non_colliding_position(prefix..kind,entity.position,8,0.5)
        local mobile=position and spawn(colony,kind,position,kind=="carrier" and 32 or 8,tick)
        if mobile then
            s.members[mobile.unit_number].anchor=member.anchor
            local targets=entity.surface.find_entities_filtered{position=entity.position,radius=64,
                type={"pipe","storage-tank","heat-pipe","reactor","generator","assembling-machine"},force={config.force_name,"neutral"},invert=true,limit=32}
            table.sort(targets,function(a,b) return (a.unit_number or 0)<(b.unit_number or 0) end)
            local selected,score
            for _,target in ipairs(targets) do
                if model.can_encase(target) then
                    local heat=0
                    if target.type=="heat-pipe" or target.type=="reactor" then heat=math.max(0,target.temperature-60)*target.prototype.heat_buffer_prototype.specific_heat
                    else
                        for index=1,math.min(4,target.fluids_count) do
                            local fluid=target.get_fluid(index)
                            if fluid then heat=heat+math.max(0,fluid.temperature-60)*fluid.amount*prototypes.fluid[fluid.name].heat_capacity end
                        end
                    end
                    if heat>0 and (not score or heat>score) then selected=target;score=heat end
                end
            end
            local commandable=mobile.commandable
            if commandable then
                if selected then commandable.set_command{type=defines.command.attack,target=selected,distraction=defines.distraction.by_enemy}
                else commandable.set_command{type=defines.command.attack_area,destination=colony.origin,radius=64,distraction=defines.distraction.by_enemy} end
            end
        end
    elseif member.kind=="furnace" and colony.heat>=2e6 then
        local targets=entity.surface.find_entities_filtered{position=entity.position,radius=8,force={config.force_name,"neutral"},invert=true,limit=12}
        for _,target in ipairs(targets) do
            if model.can_encase(target) then colony.heat=colony.heat-2e6;target.damage(40,entity.force,"fire",entity);break end
        end
    end
end

---@param colony BloomColony
---@param tick MapTick
local function step(colony,tick)
    local elapsed=math.max(0,tick-colony.last_tick)/60;colony.last_tick=tick
    colony.stage=config.bloom_stage(colony.biomass)
    local planet=game.surfaces[colony.surface_index].planet
    local profile=planet and config.planets[planet.name] or config.planets.nauvis
    colony.tokens=math.min(4,colony.tokens+elapsed*({0.2,0.5,1,2})[colony.stage]*profile.growth*(colony.growth_multiplier or 1))
    colony.growth_multiplier=settings.global["ei-geothermal-bloom-growth-multiplier"].value
    colony.heat=math.max(0,colony.heat-colony.biomass*50*math.min(elapsed,2))
    if colony.heat>0 and next(colony.roots) and settings.global["ei-geothermal-effects"].value~="off" and tick>=(colony.next_sound or 0) then
        colony.next_sound=tick+360
        game.surfaces[colony.surface_index].play_sound{path="ei-geothermal-mantle-pulse",position=colony.origin,
            volume_modifier=settings.global["ei-geothermal-effects"].value=="reduced" and 0.5 or 1}
    end
    if colony.connectivity then connectivity_step(colony,tick)
    elseif colony.tokens>=1 and colony.heat>0 then colony.tokens=colony.tokens-1;grow(colony,tick) end
    if tick>=(colony.next_organ or 0) then
        colony.next_organ=tick+60;organ_step(colony,tick)
        local mobiles=lib.sorted_scalar_keys(colony.mobiles)
        if #mobiles>0 then
            colony.mobile_cursor=(colony.mobile_cursor or 0)%#mobiles+1
            local member=model.state().members[mobiles[colony.mobile_cursor]]
            if member and lib.entity_check(member.entity) and (member.detached or not next(colony.roots)) then
                local commandable=member.entity.commandable
                if commandable then commandable.set_command{type=defines.command.stop} end
                member.entity.damage(math.max(20,member.entity.max_health*0.1),game.forces.neutral,"fire")
            end
        end
    end
    if (colony.heat<=0 or not next(colony.roots)) and tick>=(colony.next_starve or 0) then
        colony.next_starve=tick+60
        local lost=math.min(colony.stock,1);colony.stock=colony.stock-lost;colony.biomass=colony.biomass-lost;colony.lost_biomass=colony.lost_biomass+lost
        if lost==0 then
            local ids=lib.sorted_scalar_keys(colony.organs)
            for _,id in ipairs(lib.sorted_scalar_keys(colony.mobiles)) do ids[#ids+1]=id end
            colony.starve_cursor=#ids>0 and (colony.starve_cursor or 0)%#ids+1 or 1
            local id=ids[colony.starve_cursor];local member=id and model.state().members[id]
            if member and lib.entity_check(member.entity) then member.entity.damage(20,game.forces.neutral,"fire") end
        end
    end
end

---@param surface LuaSurface
---@param position MapPosition
---@param tick MapTick
function model.sterilize(surface,position,tick)
    local s=model.state();local key=surface.index..":"..math.floor(position.x)..":"..math.floor(position.y)
    local previous=s.sterilized[key]
    local expiry=tick+config.sterile_ticks
    s.sterilized[key]=math.max(previous or 0,expiry)
    -- Refresh the authoritative expiry without touching the heap for every hit.
    -- An older queued deadline reconciles against this value when popped.
    if not previous then scheduler.deadline_put(s.sterile_queue,key,expiry) end
    if s.pending_ground[key] then
        s.pending_ground[key]=nil;scheduler.deadline_remove(s.pending_ground_queue,key)
    end
end

---@param surface LuaSurface
---@param position MapPosition
---@return boolean? protected Nil means legacy protection has not been classified.
local function ground_protection(surface,position)
    if owners.protected_site_status then return owners.protected_site_status(surface,position) end
    return owners.protected_site and owners.protected_site(surface,position) or false
end

-- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#sterilization
---@param surface LuaSurface
---@param position MapPosition
---@param tick MapTick
---@return integer treated_tiles
function model.sterilize_area(surface,position,tick)
    local x,y=math.floor(position.x),math.floor(position.y)
    local fx,fy=position.x-x,position.y-y
    local radius=config.purge_radius
    if not sterile_mask or sterile_mask.x~=fx or sterile_mask.y~=fy or sterile_mask.radius~=radius then
        local offsets={}
        for dx=math.floor(fx-radius),math.floor(fx+radius) do
            for dy=math.floor(fy-radius),math.floor(fy+radius) do
                local ax=math.max(dx-fx,fx-dx-1,0)
                local ay=math.max(dy-fy,fy-dy-1,0)
                -- Positive-area circle/square intersection. Mere tangency adds
                -- no covered ground; partial edge and corner tiles are included.
                if ax*ax+ay*ay<radius*radius then offsets[#offsets+1]={x=dx,y=dy} end
            end
        end
        sterile_mask={x=fx,y=fy,radius=radius,offsets=offsets}
    end
    local treated=0
    for _,offset in ipairs(sterile_mask.offsets) do
        local p={x=x+offset.x,y=y+offset.y}
        if surface.is_chunk_generated({lib.get_chunk_coordinates(p,32)})
            and not surface.get_tile(p).collides_with("water_tile") then
            local protected=ground_protection(surface,p)
            if protected==false then
                model.sterilize(surface,p,tick);treated=treated+1
            elseif protected==nil then
                local s=model.state();local key=surface.index..":"..p.x..":"..p.y
                local pending=s.pending_ground[key]
                if pending then pending.expiry=math.max(pending.expiry,tick+config.sterile_ticks)
                else
                    s.pending_ground[key]={surface_index=surface.index,position=p,expiry=tick+config.sterile_ticks}
                    scheduler.deadline_put(s.pending_ground_queue,key,tick+1)
                end
                treated=treated+1
            end
        end
    end
    return treated
end

---@param event EventData.on_script_trigger_effect
function model.on_ground_impact(event)
    local surface=game.surfaces[event.surface_index]
    if surface and surface.valid and event.target_position then
        model.sterilize_area(surface,event.target_position,event.tick)
    end
end

---@param event EventData.on_script_trigger_effect
function model.on_script_trigger_effect(event)
    local entity=lib.get_valid_entity(event.target_entity)
    if not entity then return end
    local s=storage.ei and storage.ei.mantle_bloom;local member=s and s.members[entity.unit_number]
    if not member then return end
    member.sterilized=true;model.sterilize(entity.surface,entity.position,event.tick)
end

---@param id uint
---@param tick MapTick
local function remove_member(id,tick)
    local s=model.state();local member=s.members[id]
    if member then
        local entity=lib.get_valid_entity(member.entity)
        local colony=s.colonies[member.colony]
        if colony then
            colony.biomass=math.max(0,colony.biomass-member.mass);colony.lost_biomass=colony.lost_biomass+member.mass
            if colony.organs[id] then colony.organs[id]=nil;colony.organ_count=colony.organ_count-1 end
            if colony.mobiles[id] then colony.mobiles[id]=nil;colony.mobile_count=colony.mobile_count-1 end
            if member.cell and colony.cells[member.cell] then remove_cell(colony,member.cell) end
            if colony.roots[id] then colony.roots[id]=nil;reconnect(colony) end
            if member.encased then
                local record=s.encasements[member.encased]
                if record then model.release_equipment(record,tick);s.encasements[member.encased]=nil;scheduler.deadline_remove(s.encasement_queue,member.encased) end
            end
            if entity and member.kind~="blight" and member.kind~="cocoon" and not s.cleanup then
                entity.surface.spill_item_stack{position=entity.position,stack={name=member.sterilized and "ei-geothermal-inert-mantle-biomass" or "ei-geothermal-live-mantle-material",count=math.max(1,math.min(16,math.floor(member.mass/8)))},enable_looted=true}
            end
        end
        if member.registration then s.destruction[member.registration]=nil end
        s.members[id]=nil
    end
end

---@param event EventData.on_entity_died|EventData.script_raised_destroy
function model.on_removed(event)
    local entity=event.entity;if not lib.entity_check(entity) or not entity.unit_number then return end
    local s=storage.ei and storage.ei.mantle_bloom;if not s then return end
    local tick=event.tick;local member=s.members[entity.unit_number]
    if member then remove_member(entity.unit_number,tick)
    elseif model.can_encase(entity) then
        local cause=lib.get_valid_entity(event.cause);local attacker=cause and s.members[cause.unit_number]
        if attacker and not attacker.detached then
            local colony=s.colonies[attacker.colony];local mass=model.material_value(entity)
            if colony and next(colony.roots) then colony.stock=colony.stock+mass;colony.biomass=colony.biomass+mass;colony.consumed_biomass=colony.consumed_biomass+mass end
        end
    end
    local record=s.encasements[entity.unit_number]
    if record then
        clear_contact_visual(record)
        if record.registration then s.destruction[record.registration]=nil end
        alerts.clear_source("operational","encasement:"..entity.unit_number,tick)
        s.encasements[entity.unit_number]=nil
        scheduler.deadline_remove(s.encasement_queue,entity.unit_number)
        if lib.entity_check(record.cocoon) then record.cocoon.die(game.forces.neutral) end
    end
end

---@param event EventData.on_object_destroyed
function model.on_object_destroyed(event)
    local s=storage.ei and storage.ei.mantle_bloom
    local id=s and s.destruction and s.destruction[event.registration_number]
    if not id then return end
    s.destruction[event.registration_number]=nil
    remove_member(id,event.tick)
    local record=s.encasements[id]
    if record then
        clear_contact_visual(record)
        s.encasements[id]=nil;scheduler.deadline_remove(s.encasement_queue,id)
        alerts.clear_source("operational","encasement:"..id,event.tick)
        if lib.entity_check(record.cocoon) then record.cocoon.die(game.forces.neutral) end
    end
end

---@param event EventData.on_player_selected_area
function model.on_selected(event)
    if event.item~="ei-geothermal-rescue-tool" then return end
    local player=game.get_player(event.player_index);if not player then return end
    for _,entity in ipairs(event.entities) do
        if lib.entity_check(entity) and entity.force.name==config.force_name and lib.is_within_range_squared(player.position,entity.position,32^2) then
            if player.remove_item{name="ei-geothermal-emergency-purge",count=1}>0 then
                local s=model.state();local member=s.members[entity.unit_number];if member then member.sterilized=true end
                model.sterilize(entity.surface,entity.position,event.tick)
                entity.damage(1200,player.force,"fire",player.character)
            else player.print{"ei-geothermal.missing-purge"};break end
        end
    end
end

---@param tick MapTick
local function encasement_step(tick)
    local s=model.state()
    local id=scheduler.deadline_pop_due(s.encasement_queue,tick);if not id then return end
    local record=s.encasements[id]
    if not record then return end
    if not model.can_encase(record.entity) then
        model.release_equipment(record,tick);s.encasements[id]=nil
        if lib.entity_check(record.cocoon) then record.cocoon.die(game.forces.neutral) end
        return
    end
    if record.cocoon then
        if not lib.entity_check(record.cocoon) then model.release_equipment(record,tick);s.encasements[id]=nil
        elseif tick>=record.deadline then
            local entity=record.entity;entity.die(game.forces[config.force_name],record.cocoon)
        else
            -- blueprint-ref: .codex/esir/blueprints/mantle-bloom.md#threat-presentation
            -- Derived indices may change when art gains a size band. Recompute
            -- during this existing bounded visit without touching the clock.
            record.presentation_band=presentation_band(record.entity)
            local position=record.entity.position
            if record.cocoon.position.x~=position.x or record.cocoon.position.y~=position.y then
                record.cocoon.teleport(position,nil,false,false)
            end
            local stage=(record.presentation_band-1)*4+model.rescue_stage(record,tick)
            if record.cocoon.graphics_variation~=stage then record.cocoon.graphics_variation=stage end
        end
    else
        local colony=s.colonies[record.colony]
        local contacts=record.entity.surface.find_entities_filtered{position=record.entity.position,radius=4,
            name={prefix.."blight",prefix.."root",prefix.."node",prefix.."siphon",prefix.."brood-loom",prefix.."furnace"},limit=8}
        local touching=false
        for _,entity in ipairs(contacts) do local member=s.members[entity.unit_number];if member and member.colony==record.colony then touching=true;break end end
        if touching and colony then model.contact(record.entity,colony,tick)
        else
            -- Observed separation breaks the uninterrupted contact interval.
            -- A cleanup grace must never carry progress across a contact gap.
            model.release_equipment(record,tick);s.encasements[id]=nil
        end
    end
    if s.encasements[id] then scheduler.deadline_put(s.encasement_queue,id,tick+60) end
end

-- Expiry is semantic in allowed_ground; this bounded pass only retires storage.
---@param s {sterilized: table<string, MapTick>, sterile_queue: RuntimeDeadlineQueue}
---@param tick MapTick
local function sterile_step(s,tick)
    if s.sterile_queue then
        for _=1,config.growth_budget do
            local key=scheduler.deadline_pop_due(s.sterile_queue,tick);if not key then break end
            local expiry=s.sterilized[key]
            if expiry and expiry>tick then scheduler.deadline_put(s.sterile_queue,key,expiry)
            else s.sterilized[key]=nil end
        end
    end
end

-- At most one cold protection query and sixteen tile visits per dispatch.
-- The terrain owner classifies; the impact handler never searches entities.
---@param s table
---@param tick MapTick
local function pending_ground_step(s,tick)
    if not s.pending_ground_queue then return end
    local classified=false
    for _=1,config.growth_budget do
        local key=scheduler.deadline_pop_due(s.pending_ground_queue,tick);if not key then break end
        local pending=s.pending_ground[key]
        local surface=pending and game.surfaces[pending.surface_index]
        if pending and pending.expiry>tick and surface and surface.valid
            and surface.is_chunk_generated({lib.get_chunk_coordinates(pending.position,32)})
            and not surface.get_tile(pending.position).collides_with("water_tile") then
            local protected=ground_protection(surface,pending.position)
            if protected==nil then
                if classified then scheduler.deadline_put(s.pending_ground_queue,key,tick+1);break end
                classified=true
                protected=owners.protected_site(surface,pending.position)
            end
            if protected==false then
                model.sterilize(surface,pending.position,pending.expiry-config.sterile_ticks)
            end
        end
        s.pending_ground[key]=nil
    end
end

---@param tick MapTick
---@param growth_budget integer? Shared environmental/growth admission budget.
function model.tick(tick,growth_budget)
    local s=storage.ei and storage.ei.mantle_bloom;if not s then return end
    sterile_step(s,tick)
    pending_ground_step(s,tick)
    if not settings.global["ei-geothermal-mantle-bloom"].value then
        s.cleanup=true
        for _=1,config.growth_budget do
            local id,record=next(s.encasements)
            if id then model.release_equipment(record,tick);s.encasements[id]=nil
            else
                local member_id,member=next(s.members)
                if not member_id then s.colonies={};s.destruction={};s.queue=scheduler.ensure_deadline_queue();s.encasement_queue=scheduler.ensure_deadline_queue();s.cleanup=false;return end
                if lib.entity_check(member.entity) then member.entity.destroy{raise_destroy=false} end
                s.members[member_id]=nil
            end
        end
        return
    end
    if next(s.colonies)==nil and next(s.encasements)==nil then return end
    local budget=growth_budget or config.work_budgets[settings.global["ei-geothermal-work-budget"].value].growth
    for _=1,budget do
        local id=scheduler.deadline_pop_due(s.queue,tick);if not id then break end
        local colony=s.colonies[id]
        if colony and game.surfaces[colony.surface_index] then
            step(colony,tick)
            if colony.biomass<=0 and colony.organ_count==0 and colony.mobile_count==0 and colony.occupied==0 then s.colonies[id]=nil
            else scheduler.deadline_put(s.queue,id,tick+1) end
        end
    end
    -- Exact deadlines are independent of growth tokens. Each target is a bounded visit.
    for _=1,config.growth_budget do encasement_step(tick) end
end

---@param surface_index uint
---@param tick MapTick
function model.remove_surface(surface_index,tick)
    local s=model.state()
    local surface_prefix=surface_index..":"
    for key in pairs(s.sterilized) do
        if string.sub(key,1,#surface_prefix)==surface_prefix then
            s.sterilized[key]=nil;scheduler.deadline_remove(s.sterile_queue,key)
        end
    end
    for key in pairs(s.pending_ground) do
        if string.sub(key,1,#surface_prefix)==surface_prefix then
            s.pending_ground[key]=nil;scheduler.deadline_remove(s.pending_ground_queue,key)
        end
    end
    for id,record in pairs(s.encasements) do
        if not lib.entity_check(record.entity) or record.entity.surface.index==surface_index then model.release_equipment(record,tick);s.encasements[id]=nil end
    end
    for id in pairs(s.encasement_queue.indices) do if not s.encasements[id] then scheduler.deadline_remove(s.encasement_queue,id) end end
    for id,colony in pairs(s.colonies) do if colony.surface_index==surface_index then s.colonies[id]=nil;scheduler.deadline_remove(s.queue,id) end end
    for id,member in pairs(s.members) do if not s.colonies[member.colony] then s.members[id]=nil end end
end
return model
