--==============================================================================
-- ESIR FILE MAP
-- owns: advanced roboport mode replacement, relative controls and coverage preview
-- loaded_by: control.lua
-- cadence: GUI, input and entity settings events only
-- forwarded_events: on_opened, on_closed, on_click, on_input, on_pasted, on_destroyed, close
-- storage_roots: storage.ei_port_viewers (active GUI sessions)
-- gui_ids: ei_advanced_port_modes
-- remote_interfaces: none
-- rebuild_on: open, mode switch; close on destruction or player departure
--==============================================================================
-- blueprint: .codex/esir/blueprints/robot-progression.md#contract
local catalog = require("lib/advanced-roboport-modes")
local ei_lib = require("lib/lib")
local port = {gui = "ei_advanced_port_modes", input = catalog.input}
local inventory_ids = {defines.inventory.roboport_robot, defines.inventory.roboport_material}

local function mode_label(role)
    return {"ei-port." .. role.key}
end

local function clear_preview(viewer)
    for _, object in ipairs(viewer.preview) do
        if object.valid then object.destroy() end
    end
    viewer.preview = {}
end

function port.close(index)
    local viewers = storage.ei_port_viewers
    local viewer = viewers and viewers[index]
    if not viewer then return end
    clear_preview(viewer)
    if viewer.frame.valid then viewer.frame.destroy() end
    viewers[index] = nil
    if not next(viewers) then storage.ei_port_viewers = nil end
end

local function stats(role, quality)
    local power = role.charge * quality.logistic_cell_charging_energy_multiplier
    return {"ei-port.stats", role.logistics, role.construction, role.pads,
        string.format("%g", power), role.idle, role.input}
end

local function update(viewer)
    local entity = viewer.entity
    local current = catalog.by_name[entity.name]
    local selected = catalog.by_name[viewer.selected]
    local body = viewer.frame.body
    body.current.caption = {"ei-port.active", mode_label(current)}
    body.actual.caption = stats(current, entity.quality)
    body.proposed.caption = {"ei-port.proposed", mode_label(selected)}
    body.details.caption = stats(selected, entity.quality)
    body.apply.enabled = selected ~= current
    for _, role in ipairs(catalog.list) do
        body.choices[role.key].toggled = role == selected
    end
    local cell = entity.logistic_cell
    body.load.caption = {"ei-port.load", cell and #cell.neighbours or 0,
        cell and cell.charging_robot_count or 0, cell and cell.to_charge_robot_count or 0}
end

---@param player LuaPlayer
---@param entity LuaEntity
local function open(player, entity)
    port.close(player.index)
    local frame = player.gui.relative.add{type = "frame", name = port.gui, direction = "vertical",
        caption = {"ei-port.title"}, anchor = {gui = defines.relative_gui_type.roboport_gui,
        position = defines.relative_gui_position.right}}
    local body = frame.add{type = "frame", name = "body", direction = "vertical", style = "inside_shallow_frame"}
    body.style.padding = 8
    body.add{type = "label", name = "current", style = "heading_2_label"}
    body.add{type = "label", name = "actual"}.style.single_line = false
    local choices = body.add{type = "table", name = "choices", column_count = 2}
    for _, role in ipairs(catalog.list) do
        local b = choices.add{type = "button", name = role.key,
            caption = {"", "[img=" .. role.sprite .. "] ", mode_label(role)},
            tooltip = {"", mode_label(role), "\n", {"ei-port.tip-" .. role.key}, "\n", stats(role, entity.quality)},
            tags = {parent_gui = port.gui, role = role.name}}
        b.style.horizontally_stretchable = true
        b.style.horizontal_align = "left"
    end
    body.add{type = "label", name = "proposed", style = "heading_2_label"}
    body.add{type = "label", name = "details"}.style.single_line = false
    body.add{type = "label", name = "load"}
    body.add{type = "button", name = "apply", caption = {"ei-port.apply"}, tags = {parent_gui = port.gui, apply = true}}
    local viewer = {entity = entity, frame = frame, selected = entity.name, preview = {},
        registration = script.register_on_object_destroyed(entity)}
    storage.ei_port_viewers = storage.ei_port_viewers or {}
    storage.ei_port_viewers[player.index] = viewer
    update(viewer)
end

function port.on_opened(event)
    local index = event.player_index
    local entity = event.gui_type == defines.gui_type.entity and ei_lib.get_valid_entity(event.entity)
    if entity and catalog.by_name[entity.name] then
        open(game.get_player(index), entity)
    else
        port.close(index)
    end
end

function port.on_closed(event)
    local viewer = storage.ei_port_viewers and storage.ei_port_viewers[event.player_index]
    if viewer and (not viewer.entity.valid or event.entity == viewer.entity
        or game.get_player(event.player_index).opened ~= viewer.entity) then port.close(event.player_index) end
end

function port.on_destroyed(event)
    if not storage.ei_port_viewers then return end
    for index, viewer in pairs(storage.ei_port_viewers) do
        if viewer.registration == event.registration_number then port.close(index) end
    end
end

local function draw_preview(player, viewer, role)
    clear_preview(viewer)
    local entity = viewer.entity
    local center = entity.position
    local function outline(radius, color, width)
        local line = rendering.draw_rectangle{color = color, width = width, filled = false,
            left_top = {center.x-radius, center.y-radius}, right_bottom = {center.x+radius, center.y+radius},
            surface = entity.surface, players = {player.index}, draw_on_ground = true}
        table.insert(viewer.preview, line)
    end
    outline(role.construction, {r=0.2,g=1,b=0.25}, 5)
    outline(role.logistics, {r=1,g=0.55,b=0.06}, 2)
end

-- blueprint-ref: .codex/esir/blueprints/robot-progression.md#port-modes
-- Both ports exist only inside this event. The old one keeps its wires and settings until commit.
local function transfer(source, target, moved)
    target.copy_settings(source)
    target.health = source.health
    target.energy = source.energy
    target.backer_name = source.backer_name
    target.last_user = source.last_user
    for id, connector in pairs(source.get_wire_connectors(false)) do
        local replacement = target.get_wire_connector(id, true)
        for _, wire in ipairs(connector.connections) do
            local peer = wire.target
            if peer.owner == source then peer = target.get_wire_connector(peer.wire_connector_id, true) end
            if not replacement.is_connected_to(peer, wire.origin) then
                assert(replacement.connect_to(peer, false, wire.origin), "wire")
            end
        end
    end
    for _, id in ipairs(inventory_ids) do
        local from, to = source.get_inventory(id), target.get_inventory(id)
        assert(from and to and #from == #to, "inventory size")
        for slot = 1, #from do
            if from[slot].valid_for_read then
                assert(to[slot].swap_stack(from[slot]), "inventory transfer")
                moved[#moved+1] = {from[slot], to[slot]}
            end
        end
    end
end

---@param source LuaEntity
---@param name string
---@return LuaEntity? result
function port.switch(source, name)
    if not ei_lib.entity_check(source) or not catalog.by_name[source.name] or not catalog.by_name[name] then return end
    if source.name == name then return source end
    if source.to_be_deconstructed() or source.to_be_upgraded() then return end
    local candidate = source.surface.create_entity{name = name, position = source.position, force = source.force,
        direction = source.direction, quality = source.quality, create_build_effect_smoke = false}
    if not candidate then return end
    local viewers, moved = {}, {}
    for index, viewer in pairs(storage.ei_port_viewers or {}) do
        if viewer.entity == source then viewers[#viewers+1] = index end
    end
    local ok, reason = pcall(transfer, source, candidate, moved)
    if not ok or not source.destroy() then
        for i = #moved, 1, -1 do moved[i][1].swap_stack(moved[i][2]) end
        candidate.destroy()
        log("Advanced roboport replacement rolled back: " .. tostring(reason))
        return
    end
    for _, index in ipairs(viewers) do
        local player = game.get_player(index)
        if player and player.connected then
            -- Setting opened raises the ordinary open event immediately.
            player.opened = candidate
        end
    end
    return candidate
end

local function can_change(player, entity)
    local group = player.permission_group
    return entity.force == player.force and entity.operable and player.can_reach_entity(entity)
        and (not group or group.allows_action(defines.input_action.paste_entity_settings))
end

local function apply(player, entity, name)
    local position = entity.position
    local result = port.switch(entity, name)
    player.create_local_flying_text{position = position,
        text = result and mode_label(catalog.by_name[name]) or {"ei-port.busy"}}
end

function port.on_click(event)
    local player = game.get_player(event.player_index)
    local viewer = storage.ei_port_viewers and storage.ei_port_viewers[event.player_index]
    if not viewer or not viewer.frame.valid or not ei_lib.entity_check(viewer.entity)
        or player.opened ~= viewer.entity then port.close(event.player_index); return end
    local tags = event.element.tags
    if tags.apply then
        if can_change(player, viewer.entity) then apply(player, viewer.entity, viewer.selected) end
    elseif catalog.by_name[tags.role] then
        viewer.selected = tags.role
        draw_preview(player, viewer, catalog.by_name[tags.role])
        update(viewer)
    end
end

function port.on_input(event)
    local player = game.get_player(event.player_index)
    local entity = ei_lib.get_valid_entity(player.selected)
    local current = entity and catalog.by_name[entity.name]
    if current and can_change(player, entity) then
        apply(player, entity, catalog.list[current.index % #catalog.list + 1].name)
    end
end

function port.on_pasted(event)
    local source, destination = ei_lib.get_valid_entity(event.source), ei_lib.get_valid_entity(event.destination)
    if source and destination and catalog.by_name[source.name] and catalog.by_name[destination.name]
        and source.name ~= destination.name then
        apply(game.get_player(event.player_index), destination, source.name)
    end
end

return port
