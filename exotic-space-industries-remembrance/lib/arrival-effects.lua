--==============================================================================
-- ESIR FILE MAP
-- owns: fixed-origin custom and classic arrivals, admission RNG, presentation objects and cue deadlines
-- loaded_by: lib/echo-codex.lua
-- cadence: admission and indexed due cues; native animations advance without per-frame Lua
-- forwarded_events: start, has_due, update, cancel, repair
-- storage_roots: storage.ei.arrival_effects
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: configuration change or explicit arrival repair; original variant/timing retained
--==============================================================================
-- blueprint: .codex/esir/blueprints/startup-and-integration.md#contract
local scheduler = require("lib/runtime-scheduler")
---@type ArrivalEffectsManifest
local assets = require("lib/arrival-effects-manifest")

---@class ArrivalEffectsModule
---@field start fun(player: LuaPlayer, tick: MapTick): boolean, Color? Distinct entry; a color indicates a played ritual.
---@field has_due fun(tick: MapTick): boolean
---@field update fun(tick: MapTick)
---@field cancel fun(player_index: uint)
---@field repair fun(tick: MapTick)
---@type ArrivalEffectsModule
local arrival = {}
local default_phases = {36, 90, 168, 228}
local light_levels = {0.15, 0.35, 0.85, 0.45, 0.12}
local classic = {name="classic", frames=300}
local warning_styles = {
    ["witness-engine"]={tick=168, y=-6.5, color={0.92,0.85,1}},
    palimpsest={tick=90, y=-6.6, color={0.95,0.98,1}},
    ["black-suture"]={tick=90, y=-9.9, color={1,0.86,0.89}, light={1,0.86,0.89}},
    classic={tick=20, y=-6.5, color={0.94,0.95,1}, shadow={0.16,0.07,0.26}},
}

---@class ArrivalEffectRecord
---@field player_index uint
---@field character LuaEntity
---@field character_unit_number uint64? Stable identity across native character-reference refreshes on load.
---@field surface LuaSurface
---@field position MapPosition Fixed admission position; never follows the player.
---@field variant uint Original manifest index, or zero for classic lightning.
---@field started MapTick
---@field duration uint? Authored ticks selected at admission. Older records used the shared clock.
---@field handles table<string, LuaRenderObject>
---@field light LuaRenderObject?
---@field timed_warning boolean? Only new admissions use the timed warning.
---@field caption LuaRenderObject?
---@field caption_shadow LuaRenderObject?
---@field caption_light LuaRenderObject?
---@field next_ring uint? Next unserviced classic ring, zero based.
---@field classic_objects (LuaEntity|LuaRenderObject)[]?
---@class ArrivalEffectsState
---@field active table<uint, ArrivalEffectRecord>
---@field due RuntimeDeadlineQueue
---@field rng LuaRandomGenerator?
---@field revision uint
---@field quiet table<uint, {unit: uint64, surface: uint, until_tick: MapTick}>? Reminder-only entries with lazy expiry.

---@return ArrivalEffectsState
local function state()
    storage.ei = storage.ei or {}
    local root = storage.ei.arrival_effects
    if not root then
        root = {active={}, due=scheduler.ensure_deadline_queue(), revision=1}
        storage.ei.arrival_effects = root
        -- Development installs can retain the same mod version. First admission
        -- also retires an old queue when no configuration-change event occurred.
        storage.ei.arrival_waves = nil
        storage.ei.arrival_waves_next_due_tick = nil
    end
    return root
end

---@param record ArrivalEffectRecord
---@return boolean
-- blueprint-ref: .codex/esir/blueprints/startup-and-integration.md#arrival-rituals
local function valid(record)
    local player = game.get_player(record.player_index)
    if not (player and player.valid and record.surface and record.surface.valid) then return false end
    local character = ei_lib.get_valid_entity(player.character)
    if not character then return false end
    -- Loading can invalidate the saved LuaEntity reference while the player's
    -- current character retains the same native unit number. Rebind that identity;
    -- a respawn/replacement has a different unit and must start a new arrival.
    local unit_number = record.character_unit_number
    if not unit_number then
        local previous = ei_lib.get_valid_entity(record.character)
        unit_number = previous and ei_lib.get_entity_unit_number(previous)
        record.character_unit_number = unit_number
    end
    if not unit_number or ei_lib.get_entity_unit_number(character) ~= unit_number
        or player.surface.index ~= record.surface.index then return false end
    record.character = character
    return true
end

---@param record ArrivalEffectRecord
local function clear_handles(record)
    for _, handle in pairs(record.handles or {}) do
        if handle.valid then handle.destroy() end
    end
    if record.light and record.light.valid then record.light.destroy() end
    if record.caption and record.caption.valid then record.caption.destroy() end
    if record.caption_shadow and record.caption_shadow.valid then record.caption_shadow.destroy() end
    if record.caption_light and record.caption_light.valid then record.caption_light.destroy() end
    for _,object in ipairs(record.classic_objects or {}) do
        if object.valid then object.destroy() end
    end
end

---@param root ArrivalEffectsState
---@param index uint
local function remove(root, index)
    local record = root.active[index]
    if type(record) == "table" then clear_handles(record) end
    root.active[index] = nil
    scheduler.deadline_remove(root.due, index)
end

---@param player_index uint
function arrival.cancel(player_index)
    local root = storage.ei and storage.ei.arrival_effects
    if root then
        if root.quiet then root.quiet[player_index]=nil end
        remove(root, player_index)
    end
end

local function selected_variant(index)
    if index==0 then return classic end
    return assets.variants[index]
end

-- The warning shares the ritual clock. Repair reconstructs only the remaining
-- visible interval, including its shadow, without printing another entry line.
local function warning_deadline(record, variant, elapsed, next_due)
    if not record.timed_warning then return next_due end
    local style=warning_styles[variant.name]
    if elapsed<style.tick then return math.min(next_due,record.started+style.tick) end
    local remaining=style.tick+120-elapsed
    if remaining<=0 then return next_due end
    local y=style.y
    -- The centered Hanging Tear master places its opening below the older copper fork.
    if variant.name=="black-suture" and variant.frames==480 then y=-4.6 end
    local x,top=record.position.x,record.position.y+y
    -- Suture's high caption sits beyond the light cast by its portal at night.
    if style.light and not (record.caption_light and record.caption_light.valid) then
        record.caption_light=rendering.draw_light{sprite="utility/light_medium",surface=record.surface,
            target={x,top-0.3},color=style.light,scale=1.1,intensity=0.8,
            minimum_darkness=0.25,time_to_live=remaining}
    end
    local function draw(dx,dy,color)
        return rendering.draw_text{text={"ei-arrival.seen"},font="ei-arrival-warning",surface=record.surface,
            target={x+dx,top+dy},color=color,alignment="center",vertical_alignment="bottom",
            time_to_live=remaining,scale=1.05}
    end
    if not (record.caption_shadow and record.caption_shadow.valid) then
        record.caption_shadow=draw(0.0625,0.0625,style.shadow or {0.08,0.05,0.10})
    end
    if not (record.caption and record.caption.valid) then record.caption=draw(0,0,style.color) end
    return next_due
end

local function classic_burst(record)
    local surface,pos=record.surface,record.position
    record.classic_objects={}
    for _=1,5 do
        local at={x=pos.x+math.random()*2-1,y=pos.y+math.random()*2-1}
        if math.random()>0.3 then
            local beam,flash=ei_lib.strike_lightning(surface,at,"ei-arrival-classic-beam")
            table.insert(record.classic_objects,beam)
            table.insert(record.classic_objects,flash)
        end
    end
    surface.create_entity{name="big-artillery-explosion",position=pos,force=record.character.force}
    surface.create_trivial_smoke{name="electric-smoke",position=pos}
end

local function classic_deadline(record,elapsed,next_due)
    local pos=record.position
    while record.next_ring<3 do
        local ring=record.next_ring
        local offset=ring*10
        if elapsed<offset then return math.min(next_due,record.started+offset) end
        if elapsed==offset then
            for i=1,16 do
                local angle=i*math.pi/8+ring*0.2
                local radius=2+ring*1.5
                local source={x=pos.x+math.cos(angle)*radius,y=pos.y+math.sin(angle)*radius}
                local beam=record.surface.create_entity{name="ei-arrival-classic-beam",position=source,
                    source=source,target=pos,duration=60-offset,force=record.character.force}
                table.insert(record.classic_objects,beam)
            end
        end
        record.next_ring=ring+1
    end
    return next_due
end

-- blueprint-ref: .codex/esir/blueprints/startup-and-integration.md#arrival-rituals
-- Each layer's offset, trim interval and light cues use its selected ritual's clock.
-- No entity target, damage action, random call or per-frame Lua animation is used.
---@param root ArrivalEffectsState
---@param record ArrivalEffectRecord
---@param tick MapTick
local function service(root, record, tick)
    local elapsed = tick - record.started
    local variant = selected_variant(record.variant)
    local duration = variant and (variant.frames or assets.frames)
    if not duration or elapsed >= duration or not valid(record) then remove(root, record.player_index); return end
    -- Active saves can carry handles with the old atlas offsets and shorter TTL.
    if (record.duration or assets.frames) ~= duration then
        clear_handles(record)
        record.handles = {}
        record.light = nil
    end
    record.duration = duration
    local next_due = warning_deadline(record, variant, elapsed, record.started + duration)
    if variant==classic then
        if not (record.light and record.light.valid) then
            record.light=rendering.draw_light{sprite="utility/light_medium",target=record.position,
                surface=record.surface,color={0.8,0.1,1},intensity=2,scale=5,time_to_live=duration-elapsed}
        end
        scheduler.deadline_put(root.due,record.player_index,classic_deadline(record,elapsed,next_due))
        return
    end
    local phase = 1
    for i, offset in ipairs(variant.light_phases or default_phases) do
        if elapsed < offset then
            next_due = math.min(next_due, record.started + offset)
        else
            phase = math.min(i + 1, #light_levels)
        end
    end
    for _, layer in ipairs(variant.layers) do
        local first = record.started + layer.offset
        local last = first + layer.frames
        local handle = record.handles[layer.name]
        if tick < first then
            next_due = math.min(next_due, first)
        elseif tick < last then
            next_due = math.min(next_due, last)
            if not (handle and handle.valid) then
                record.handles[layer.name] = rendering.draw_animation{
                    animation=layer.prototype, target=record.position, surface=record.surface,
                    -- Negative offsets read back but are ignored by the renderer.
                    -- Rendering follows the callback tick by one; normalize the
                    -- cancellation into this segment's nonnegative frame range.
                    animation_speed=1, animation_offset=(-first-1)%layer.frames,
                    time_to_live=last-tick, render_layer=layer.render_layer,
                    light_mode=layer.light_mode or "occluder",
                }
            elseif handle.render_layer ~= layer.render_layer then
                -- A saved arrival can still own handles created with the previous draw order.
                handle.render_layer = layer.render_layer
            end
        elseif handle then
            if handle.valid then handle.destroy() end
            record.handles[layer.name] = nil
        end
    end
    if not (record.light and record.light.valid) then
        record.light = rendering.draw_light{sprite="utility/light_medium", target=record.position,
            surface=record.surface, color=variant.light_color, scale=2.5,
            intensity=light_levels[phase], time_to_live=duration-elapsed}
    else
        record.light.intensity = light_levels[phase]
    end
    scheduler.deadline_put(root.due, record.player_index, next_due)
end

---@param player LuaPlayer
---@param tick MapTick
---@return boolean admitted Includes a distinct reminder-only entry when the startup switch is off.
---@return Color? announcement_color
function arrival.start(player, tick)
    if not (player and player.valid and player.character and player.character.valid) then return false end
    local root = state()
    local previous = root.active[player.index]
    local prior_variant = previous and selected_variant(previous.variant)
    if prior_variant and tick < previous.started + (prior_variant.frames or assets.frames)
        and valid(previous) then return false end
    if previous then remove(root, player.index) end
    if not settings.startup["ei-arrival-effects-enabled"].value then
        root.quiet=root.quiet or {}
        local prior=root.quiet[player.index]
        local unit=ei_lib.get_entity_unit_number(player.character)
        if prior and prior.unit==unit and prior.surface==player.surface.index and tick<prior.until_tick then return false end
        root.quiet[player.index]={unit=unit,surface=player.surface.index,until_tick=tick+assets.frames}
        return true
    end
    local eligible={}
    for i,variant in ipairs(assets.variants) do
        if settings.global["ei-arrival-"..variant.name.."-enabled"].value then eligible[#eligible+1]=i end
    end
    local selected=eligible[1] or 0
    if #eligible>1 then
        if not root.rng then root.rng=game.create_random_generator() end
        selected=eligible[root.rng(1,#eligible)]
    end
    local variant=selected_variant(selected)
    local record = {player_index=player.index, character=player.character, surface=player.surface,
        character_unit_number=ei_lib.get_entity_unit_number(player.character),
        position={x=player.position.x,y=player.position.y}, variant=selected, started=tick, handles={},
        duration=variant.frames or assets.frames,timed_warning=true}
    root.active[player.index] = record
    if variant==classic then
        record.next_ring=0
        classic_burst(record)
    end
    service(root, record, tick)
    if variant.sound then record.surface.play_sound{path=variant.sound, position=record.position, volume_modifier=0.42} end
    return true, warning_styles[variant.name].color
end

---@param tick MapTick
---@return boolean
function arrival.has_due(tick)
    local root = storage.ei and storage.ei.arrival_effects
    local _, due = scheduler.deadline_peek(root and root.due)
    return due ~= nil and due <= tick
end

---@param tick MapTick
function arrival.update(tick)
    local root = storage.ei and storage.ei.arrival_effects
    if not root then return end
    while true do
        local index = scheduler.deadline_pop_due(root.due, tick)
        if not index then break end
        local record = root.active[index]
        if record then service(root, record, tick) end
    end
end

---@param tick MapTick
function arrival.repair(tick)
    local root = state()
    -- Retire pending legacy emissions, leaving already-created ephemeral entities alone.
    storage.ei.arrival_waves = nil
    storage.ei.arrival_waves_next_due_tick = nil
    root.due = scheduler.ensure_deadline_queue()
    local enabled=settings.startup["ei-arrival-effects-enabled"].value
    if enabled then root.quiet=nil end
    for index, record in pairs(root.active) do
        if type(record) ~= "table" or not selected_variant(record.variant)
            or type(record.started) ~= "number" or tick < record.started then
            remove(root, index)
        elseif not enabled then
            if valid(record) and tick<record.started+(record.duration or assets.frames) then
                root.quiet=root.quiet or {}
                root.quiet[index]={unit=record.character_unit_number,surface=record.surface.index,
                    until_tick=record.started+(record.duration or assets.frames)}
            end
            remove(root,index)
        else
            record.handles = record.handles or {}
            service(root, record, tick)
        end
    end
end

return arrival
