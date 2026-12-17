-- blueprint: .codex/esir/blueprints/plasma-effect-library.md#contract
-- blueprint-ref: .codex/esir/blueprints/plasma-effect-library.md#native-expiry
local root="__helios-plasma-effects__."
local ground=require(root.."lib.ground_motion")
local wave=require(root.."lib.ground_shockwave")
local specs=require(root.."ground")
local hits=require(root.."hit_playback")
local trigger=defines.events.on_script_trigger_effect
local prefix="helios-event-"

-- Entries are appended at impact time so simultaneous pulses keep the reference's ordering.
local function arm(surface,q,now,due,center)
    if q.alarm and q.alarm.valid and q.deadline<=due then return end
    if not (q.alarm and q.alarm.valid) then
        q.alarm=surface.create_entity{name=prefix.."alarm",position=center,force="neutral"}
        q.alarm.destructible=false
    end
    -- Expiry tests zero on the robot's next update. A robot born before entity
    -- updates can arrive one tick early; the receiver re-arms from its own phase.
    q.alarm.time_to_live=math.max(0,due-now-1)
    q.deadline=due
end

local function append(surface,queue,now,tick,shot)
    local list=queue.due[tick]
    if not list then
        list={};queue.due[tick]=list
        queue.last=math.max(queue.last or tick,tick)
        arm(surface,queue,now,tick,shot.center)
    end
    list[#list+1]=shot
end

local function enqueue(surface,shot,tick)
    local queues=storage.queues
    if not queues then queues={};storage.queues=queues end
    local q=queues[surface.index]
    if not q then q={due={}};queues[surface.index]=q end
    for _,age in ipairs(wave.pulse_ages(shot.key)) do
        local due=shot.born+age
        if due>tick then
            append(surface,q,tick,due,shot)
        end
    end
    -- A save upgraded during an existing impact retains its already-visible scripted light.
    if shot.light and shot.light.valid then
        for due=tick+1,shot.born+132 do
            if not wave.has_pulse(shot.key,due-shot.born) then append(surface,q,tick,due,shot) end
        end
    end
    if not q.last then queues[surface.index]=nil end
end

local function wake(event)
    local qs=storage.queues
    local q=qs and qs[event.surface_index]
    if not q then return end
    local surface=game.get_surface(event.surface_index)
    if not surface then return end
    q.alarm=nil
    local terrain={}
    local due=q.deadline
    while due<=event.tick do
        local list=q.due[due]
        if list then
            q.due[due]=nil
            for _,shot in ipairs(list) do ground.update(surface,shot,due,nil,terrain) end
        end
        due=due+1
    end
    while due<=q.last and not q.due[due] do due=due+1 end
    if due<=q.last then arm(surface,q,event.tick,due,q.due[due][1].center)
    else qs[event.surface_index]=nil end
end

local function effect(event)
    if event.effect_id==prefix.."due" then wake(event);return end
    local key=storage.enabled[event.effect_id]
    if not key then return end
    if event.effect_id=="esir-plasma-fx-"..key.."-hit" then
        hits.on_script_trigger_effect{effect_id="ei-plasma-"..key.."-hit",target_entity=event.target_entity,
            target_position=event.target_position,surface_index=event.surface_index}
        return
    end
    local center=event.target_position
    if not center and event.target_entity and event.target_entity.valid then center=event.target_entity.position end
    local surface=game.get_surface(event.surface_index)
    if not center or not surface then return end
    storage.shots=((storage.shots or 0)%1000000)+1
    local shot=ground.start(surface,key,center,event.tick,storage.shots,"particles")
    local variant=storage.ground_variants and storage.ground_variants[event.effect_id]
    if variant then
        shot.scale=variant.scale
        shot.prefix="esir-plasma-ground"..variant.suffix.."-"
        shot.ground_id=event.effect_id
    end
    surface.create_entity{name=prefix..key..(variant and variant.suffix or "").."-light",position=center,snap_to_grid=false}
    enqueue(surface,shot,event.tick)
end

local function removed(event)
    if storage.queues then storage.queues[event.surface_index]=nil end
end
local function subscribe()
    script.on_event(trigger,storage.enabled and effect or nil)
    script.on_event({defines.events.on_pre_surface_deleted,defines.events.on_pre_surface_cleared},storage.has_ground and removed or nil)
end
local function configure()
    local enabled={}
    local variants={}
    storage.has_ground=nil
    for key in pairs(specs) do
        local name="esir-plasma-fx-"..key
        local marker=prototypes.mod_data[name]
        if marker then
            if marker.data.hit then enabled[name.."-hit"]=key end
            if marker.data.ground then enabled[name.."-ground"]=key end
            for suffix,scale in pairs(marker.data.ground_scales or {}) do
                local id=name..suffix.."-ground"
                enabled[id]=key
                variants[id]={suffix=suffix,scale=scale}
            end
            if marker.data.ground or marker.data.ground_scales then storage.has_ground=true end
        end
    end
    storage.enabled=next(enabled) and enabled or nil
    storage.ground_variants=next(variants) and variants or nil
    for index,q in pairs(storage.queues or {}) do
        for due,list in pairs(q.due) do
            for i=#list,1,-1 do
                if not enabled[list[i].ground_id or ("esir-plasma-fx-"..list[i].key.."-ground")] then
                    local light=list[i].light
                    if light and light.valid then light.destroy() end
                    table.remove(list,i)
                end
            end
            if #list==0 then
                q.due[due]=nil
            end
        end
        if not next(q.due) then
            storage.queues[index]=nil
            if q.alarm and q.alarm.valid then q.alarm.destroy() end
        end
    end
    local now=game.tick
    local terrain={}
    for _,shot in ipairs(storage.active or {}) do
        local s=game.get_surface(shot.surface)
        if s and enabled["esir-plasma-fx-"..shot.key.."-ground"] and shot.born+133>now then
            -- On an upgrade game.tick is the first update still due from the old save.
            ground.update(s,shot,now,nil,terrain)
            enqueue(s,shot,now)
        elseif shot.light and shot.light.valid then shot.light.destroy() end
    end
    storage.active=nil
    subscribe()
end
script.on_init(configure)
script.on_configuration_changed(configure)
script.on_load(subscribe)
