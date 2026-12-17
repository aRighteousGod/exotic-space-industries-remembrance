--==============================================================================
-- ESIR FILE MAP
-- owns: deterministic surface geology, bore sites and force knowledge
-- loaded_by: scripts/control/geothermal.lua, geothermal-wells.lua, geothermal-gui.lua
-- cadence: admission, survey, bore lifecycle and analytical recovery
-- forwarded_events: state, planet, hash, candidate, admit, on_chunk_generated, environment_tick, at, knowledge, confidence, survey, recover, unlock_layer, bore, boundary, confirm, merge_forces, remove_surface
-- storage_roots: storage.ei.geothermal
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: module schema changes only
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
-- Surface geology is generated on demand; force discoveries never own resource ledgers.
local config=require("lib/geothermal-config")
local lib=require("lib/lib")
local policy=require("lib/terrain-policy")
local scheduler=require("lib/runtime-scheduler")
local balance=require("scripts/control/geothermal-balance")
local model={}

---@class GeothermalField
---@field id string
---@field surface_index uint
---@field planet string
---@field position MapPosition
---@field radius number
---@field layers table[]
---@field accessible integer
---@field sustainable number Watts, after permanent rupture loss.
---@field reserve number Joules.
---@field reserve_capacity number Joules.
---@field fluid number Underground fluid units.
---@field fluid_capacity number
---@field minerals table<string, number>
---@field stress number
---@field causes table<string, number>
---@field damage integer
---@field last_tick MapTick
---@field geological_limit integer
---@field biological_seal integer?
---@field absolute_limit integer
---@field faults table[]
---@field rated_sum number
---@field requested_sum number
---@field wells table<uint, boolean>
---@field pending_impulses table<string, number>? Stress impulses owned by completed physical transfers.
---@field window_override_id uint? Producing operator override responsible for this interval.
---@field window_override_bore string? Original bore of that producing override.
---@field balance GeothermalBalancePolicy? Coefficients applied through last_tick.
---@field accounting_window GeothermalAccountingWindow?
---@field rupture_due table? A settled decision, revalidated by the incident owner.

---@class GeothermalAccountingWindow
---@field closed boolean
---@field ratio number
---@field policy GeothermalBalancePolicy?
---@field sustainable number?
---@field seconds number?

---@class BoreSite
---@field id string
---@field surface_index uint
---@field position MapPosition
---@field field_id string?
---@field depth integer
---@field casing integer
---@field casing_sections table<integer, integer> Installed grade by completed 100-metre section.
---@field deep_completion boolean?
---@field biological_opened boolean? A contained or successfully released seal crossing.
---@field condition number
---@field target integer
---@field force_index uint
---@field installation uint?
---@field damaged boolean
---@field lost boolean
---@field capped boolean
---@field bypass boolean Never serialized into a construction blueprint or settings paste.
---@field treatment_debt number?
---@field service_debt number?
---@field pending_service table? Retained when a head is removed; replacement cannot erase earned upkeep.
---@field marker LuaEntity?

---@return table
function model.state()
    storage.ei=storage.ei or {}
    local s=storage.ei.geothermal
    if not s then
        s={version=config.version,fields={},cells={},bores={},installations={},surveys={},surfaces={},next_installation=0}
        storage.ei.geothermal=s
    end
    return s
end

---@param surface LuaSurface
---@return string?
function model.planet(surface)
    local planet=policy.planet(surface)
    if planet and config.planets[planet] and not surface.platform then return planet end
end

-- Multiplication stays below 2^53; no mutable RNG or exploration-order state.
---@param seed number
---@param x integer
---@param y integer
---@param salt integer
---@return number
function model.hash(seed,x,y,salt)
    local n=(seed+x*73856093+y*19349663+salt*83492791)%2147483647
    n=(n*48271)%2147483647
    return n/2147483647
end

---@param surface LuaSurface
---@param cx integer
---@param cy integer
---@param introductory boolean?
---@return GeothermalField?
function model.candidate(surface,cx,cy,introductory)
    local planet=model.planet(surface);if not planet then return end
    local profile=config.planets[planet];local seed=surface.map_gen_settings.seed or 0
    local settings=surface.map_gen_settings.autoplace_controls or {}
    local control=settings["ei-geothermal"] or {frequency=1,size=1,richness=1}
    local frequency=control.frequency or 1;local size=control.size or 1;local richness=control.richness or 1
    if frequency<=0 or size<=0 or richness<=0 then return end
    local salt=0;for i=1,#planet do salt=salt+planet:byte(i)*i end
    local function random(offset) return model.hash(seed,cx,cy,salt+offset) end
    if not introductory and random(1)>=math.min(1,profile.admission*frequency) then return end
    local x=(cx+0.25+random(2)*0.5)*config.cell_size
    local y=(cy+0.25+random(3)*0.5)*config.cell_size
    local multiplier=profile.heat*richness*(0.8+random(4)*0.4)
    local field={id=surface.index..":"..cx..":"..cy,surface_index=surface.index,planet=planet,
        position={x=x,y=y},radius=math.min(config.maximum_radius,(72+random(5)*56)*math.sqrt(size)),
        layers={},accessible=1,reserve=0,reserve_capacity=0,sustainable=0,fluid=0,fluid_capacity=0,
        minerals={},stress=0,causes={},damage=0,last_tick=0,faults={},rated_sum=0,requested_sum=0,wells={}}
    for index,layer in ipairs(config.layers) do
        local depth=math.floor((layer.min+(layer.max-layer.min)*random(10+index)+profile.depth)/100+0.5)*100
        field.layers[index]={id=layer.id,depth=math.max(100,depth),power=layer.power*multiplier,
            temperature=layer.temperature,resistance=layer.resistance,service=layer.service}
    end
    field.balance=balance.current();balance.recalculate(field)
    field.reserve=field.reserve_capacity;field.fluid_capacity=60000*richness;field.fluid=field.fluid_capacity
    for index,metal in ipairs{"iron","copper","sulfur","gold"} do field.minerals[metal]=math.floor((2000+random(20+index)*8000)*richness) end
    field.geological_limit=field.layers[4].depth+500
    field.absolute_limit=math.min(32000,field.layers[5].depth+1000+math.floor(random(30)*3000/100)*100)
    if random(31)<profile.anomaly then field.biological_seal=field.layers[5].depth-200 end
    local angle=random(32)*math.pi*2
    field.faults={{x=math.cos(angle),y=math.sin(angle)},{x=-math.sin(angle),y=math.cos(angle)}}
    return field
end

---@param surface LuaSurface
---@param cx integer
---@param cy integer
---@param tick MapTick
---@return GeothermalField?
function model.admit(surface,cx,cy,tick)
    local s=model.state();local key=surface.index..":"..cx..":"..cy
    if s.cells[key]~=nil then return s.fields[s.cells[key]] end
    local field=model.candidate(surface,cx,cy);s.cells[key]=field and field.id or false
    if field then field.last_tick=tick;s.fields[field.id]=field end
    return field
end

---@param event EventData.on_chunk_generated
function model.on_chunk_generated(event)
    local surface=event.surface
    if not model.planet(surface) then return end
    local s=model.state();s.environment_queue=scheduler.ensure_queue(s.environment_queue)
    local key=surface.index..":"..math.floor(event.position.x/16)..":"..math.floor(event.position.y/16)
    scheduler.queue_push_unique(s.environment_queue,key)
end

---@param tick MapTick
---@param protected_site fun(surface: LuaSurface, position: MapPosition): boolean
---@param budget integer
---@return integer admitted
function model.environment_tick(tick,protected_site,budget)
    local s=storage.ei and storage.ei.geothermal
    if not s or not s.environment_queue or not settings.global["ei-geothermal-enabled"].value then return 0 end
    local admitted=0
    for _=1,budget do
        local key=scheduler.queue_pop_queued(s.environment_queue);if not key then break end
        admitted=admitted+1
        local index,cx,cy=key:match("^(%d+):(-?%d+):(-?%d+)$")
        local surface=game.surfaces[tonumber(index)]
        if surface and surface.valid then
            local field=model.admit(surface,tonumber(cx),tonumber(cy),tick)
            if field and not lib.entity_check(field.clue) then
                -- A clue never changes tiles, resource entities or infrastructure.
                -- Later chunk events may retry a cell whose centre was not generated yet.
                for attempt=0,3 do
                    local angle=model.hash(surface.map_gen_settings.seed,tonumber(cx),tonumber(cy),200+attempt)*math.pi*2
                    local position={x=field.position.x+math.cos(angle)*attempt*16,y=field.position.y+math.sin(angle)*attempt*16}
                    if surface.is_chunk_generated({math.floor(position.x/32),math.floor(position.y/32)}) and
                        not surface.get_tile(position).collides_with("water_tile") and not protected_site(surface,position) and
                        surface.count_entities_filtered{position=position,radius=2,limit=1}==0 then
                        field.clue=surface.create_entity{name="ei-geothermal-thermal-anomaly",position=position,force="neutral",raise_built=false}
                        if field.clue then field.clue.destructible=false;field.clue.minable_flag=false end
                        break
                    end
                end
            end
        end
    end
    return admitted
end

---@param surface LuaSurface
---@param position MapPosition
---@param tick MapTick
---@return GeothermalField?
function model.at(surface,position,tick)
    if not model.planet(surface) then return end
    local cx,cy=math.floor(position.x/config.cell_size),math.floor(position.y/config.cell_size)
    for x=cx-1,cx+1 do for y=cy-1,cy+1 do
        local field=model.admit(surface,x,y,tick)
        if field and lib.is_within_range_squared(position,field.position,field.radius^2) then return field end
    end end
end

---@param force_index uint
---@return table
function model.knowledge(force_index)
    local s=model.state();s.surveys[force_index]=s.surveys[force_index] or {fields={},stations={}}
    return s.surveys[force_index]
end

---@param force LuaForce
---@param field GeothermalField
---@return integer
function model.confidence(force,field)
    -- Presentation also uses this query. Reading knowledge must not admit geology
    -- or create a force ledger merely because an interface is open.
    local state=storage.ei and storage.ei.geothermal
    local surveyed=state and state.surveys[force.index]
    local knowledge=surveyed and surveyed.fields[field.id]
    if not knowledge then return 0 end
    if force.technologies["ei-geothermal-abyssal-tomography"].researched then return 5 end
    if force.technologies["ei-geothermal-thermal-intrusion-drilling"].researched then return 4 end
    if force.technologies["ei-geothermal-reservoir-tomography"].researched then return 3 end
    return knowledge.confirmed and 2 or 1
end

---@param surface LuaSurface
---@param position MapPosition
---@param force LuaForce
---@param tick MapTick
---@return string[]
function model.survey(surface,position,force,tick)
    local result={};if not model.planet(surface) then return result end
    local known=model.knowledge(force.index)
    local radius=config.survey_radius
    for x=math.floor((position.x-radius-128)/512),math.floor((position.x+radius+128)/512) do
        for y=math.floor((position.y-radius-128)/512),math.floor((position.y+radius+128)/512) do
            local field=model.admit(surface,x,y,tick)
            if field and lib.is_within_range_squared(position,field.position,(radius+field.radius)^2) then
                known.fields[field.id]=known.fields[field.id] or {surveyed=tick,confirmed=false}
                result[#result+1]=field.id
            end
        end
    end
    return result
end

---@param field GeothermalField
---@param tick MapTick
function model.recover(field,tick)
    balance.ensure(field)
    local elapsed=math.max(0,tick-field.last_tick)/60
    field.reserve=math.min(field.reserve_capacity,field.reserve+field.sustainable*elapsed)
    local previous_window=field.accounting_window
    field.stress_tick=field.stress_tick or field.last_tick
    local settled=balance.settle(field,tick)
    field.last_tick=tick
    if settled or not previous_window then
        balance.adopt(field);field.accounting_window.policy=field.balance
    else field.accounting_window.policy=field.accounting_window.policy or field.balance end
end

---@param field GeothermalField
---@param depth integer
---@param tick MapTick
---@return integer
function model.unlock_layer(field,depth,tick)
    model.recover(field,tick)
    local layer=1
    for index,row in ipairs(field.layers) do if depth>=row.depth then layer=index end end
    if layer>field.accessible then
        field.accessible=layer;balance.recalculate(field)
        -- New access increases future recharge; it never refills the existing reserve.
    end
    return layer
end

---@param surface LuaSurface
---@param position MapPosition
---@param force LuaForce
---@param tick MapTick
---@return BoreSite
function model.bore(surface,position,force,tick)
    local s=model.state();local key=surface.index..":"..math.floor(position.x*2+0.5)..":"..math.floor(position.y*2+0.5)
    if s.bores[key] then
        local existing=s.bores[key]
        if not lib.entity_check(existing.marker) then
            existing.marker=surface.create_entity{name="ei-geothermal-bore-site",position=position,force=force,raise_built=false}
            if existing.marker then existing.marker.destructible=false;existing.marker.minable_flag=false end
        end
        return existing
    end
    local field=model.at(surface,position,tick)
    local bore={id=key,surface_index=surface.index,position={x=position.x,y=position.y},field_id=field and field.id,
        depth=0,casing=0,casing_sections={},condition=100,target=100,force_index=force.index,damaged=false,lost=false,capped=false,bypass=false}
    s.bores[key]=bore
    bore.marker=surface.create_entity{name="ei-geothermal-bore-site",position=position,force=force,raise_built=false}
    if lib.entity_check(bore.marker) then bore.marker.destructible=false;bore.marker.minable_flag=false end
    return bore
end

---@param bore BoreSite
---@param force LuaForce
---@return integer, string
function model.boundary(bore,force)
    local state=storage.ei and storage.ei.geothermal
    local field=state and state.fields[bore.field_id]
    if not field then return 100,"dry-bore" end
    local confidence=model.confidence(force,field)
    if bore.depth<100 then return 100,"test-bore" end
    local unresolved=confidence<5 and (field.layers[confidence+1].depth-100) or 32000
    local depth,kind=unresolved,"unresolved-boundary"
    if bore.depth<=field.geological_limit and field.geological_limit<depth then depth,kind=field.geological_limit,"surveyed-stop" end
    if field.biological_seal and bore.depth<=field.biological_seal and field.biological_seal<depth then depth,kind=field.biological_seal,"biological-seal" end
    if field.absolute_limit<depth then depth,kind=field.absolute_limit,"absolute-seal" end
    return depth,kind
end

---@param bore BoreSite
---@param tick MapTick
function model.confirm(bore,tick)
    local field=model.state().fields[bore.field_id];if not field then return end
    local known=model.knowledge(bore.force_index)
    known.fields[field.id]=known.fields[field.id] or {surveyed=tick}
    known.fields[field.id].confirmed=true;known.fields[field.id].confirmed_tick=tick
    model.unlock_layer(field,bore.depth,tick)
end

---@param source uint
---@param destination uint
function model.merge_forces(source,destination)
    local s=model.state();local old=s.surveys[source];local new=model.knowledge(destination)
    if old then
        for id,row in pairs(old.fields) do
            if not new.fields[id] or row.confirmed then new.fields[id]=row end
        end
        for id,row in pairs(old.stations) do new.stations[id]=row end
    end
    s.surveys[source]=nil
    for _,bore in pairs(s.bores) do if bore.force_index==source then bore.force_index=destination;bore.bypass=false end end
end

---@param surface_index uint
function model.remove_surface(surface_index)
    local s=model.state()
    for id,field in pairs(s.fields) do if field.surface_index==surface_index then s.fields[id]=nil end end
    for id in pairs(s.cells) do if id:match("^(%d+):")==tostring(surface_index) then s.cells[id]=nil end end
    for id,bore in pairs(s.bores) do if bore.surface_index==surface_index then s.bores[id]=nil end end
    for id,vent in pairs(s.vents or {}) do if not s.fields[vent.field_id] then s.vents[id]=nil end end
    for _,known in pairs(s.surveys) do
        for id in pairs(known.fields) do if not s.fields[id] then known.fields[id]=nil end end
        for id in pairs(known.stations) do if id:match("^(%d+):")==tostring(surface_index) then known.stations[id]=nil end end
    end
    s.surfaces[surface_index]=nil
end
return model
