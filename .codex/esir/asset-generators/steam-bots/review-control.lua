-- Private graphical fixture. Both jobs are issued by a real logistic network.
local logistic_name = "rp-steam-logistic-bot"
local construction_name = "rp-steam-construction-bot"
local function setup(tick)
    local surface = game.create_surface("steam-bot-art-review", {
        width = 96, height = 96, autoplace_controls = {},
        autoplace_settings = {entity = {treat_missing_as_default = false}},
    })
    surface.request_to_generate_chunks({0, 0}, 2)
    surface.force_generate_chunk_requests()
    local tiles = {}
    for x = -20, 20 do
        for y = -12, 12 do
            tiles[#tiles + 1] = {name = "concrete", position = {x, y}}
        end
    end
    surface.set_tiles(tiles)
    surface.destroy_decoratives{area = {{-20, -12}, {20, 12}}}
    surface.daytime = 0
    surface.freeze_daytime = true
    local function place(name, x, y)
        return assert(surface.create_entity{name = name, position = {x, y}, force = "player"})
    end
    local port = place("roboport", 0, 7)
    port.energy = 100000000
    local material = port.get_inventory(defines.inventory.roboport_material)
    material.insert{name = "repair-pack", count = 20}
    local bots = port.get_inventory(defines.inventory.roboport_robot)
    assert(bots.insert{name = logistic_name, count = 1} == 1)
    assert(bots.insert{name = construction_name, count = 1} == 1)
    local provider = place("passive-provider-chest", -5, 0)
    local requester = place("requester-chest", 5, 0)
    provider.insert{name = "iron-gear-wheel", count = 100}
    requester.get_logistic_sections().add_section("Steam-bot art review").set_slot(1, {
        value = {name = "iron-gear-wheel", quality = "normal", comparator = "="}, min = 100,
    })
    local target = place("stone-wall", 0, 1)
    target.damage(target.max_health * 0.65, "enemy", "physical")
    for _, player in pairs(game.connected_players) do
        player.teleport({0, 10}, surface)
        player.zoom = 1.25
    end
    game.forces.player.chart(surface, {{-20, -12}, {20, 12}})
    return {surface = surface, port = port, target = target, requester = requester,
        started = tick, health = target.health, repair_ticks = 0, pictures = 0, captures = {}}
end

local function capture(state, name, position, zoom, width, height)
    game.take_screenshot{surface = state.surface, position = position, zoom = zoom,
        resolution = {width, height}, path = "steam-bots/" .. name .. ".png", show_gui = false}
end

script.on_event(defines.events.on_tick, function(event)
    if storage.finished or #game.connected_players == 0 then return end
    local state = storage.steam_bots
    if not state then
        state = setup(event.tick)
        storage.steam_bots = state
    end
    state.port.energy = 100000000
    if state.target.health > state.health then
        state.repair_ticks = state.repair_ticks + 1
        state.last_repair = event.tick
    end
    if state.target.health > state.target.max_health * 0.65 then
        state.target.damage(state.target.max_health * 0.35, "enemy", "physical")
    end
    state.health = state.target.health
    local logistic = state.surface.find_entities_filtered{name = logistic_name, limit = 1}[1]
    local builder = state.surface.find_entities_filtered{name = construction_name, limit = 1}[1]
    local loaded = logistic and logistic.get_inventory(defines.inventory.robot_cargo).get_item_count("iron-gear-wheel") > 0
    if builder and loaded and state.last_repair and event.tick - state.last_repair <= 2 and state.repair_ticks >= 4 then
        if state.pictures < 12 and (not state.previous or event.tick - state.previous >= 2) then
            state.pictures = state.pictures + 1
            state.previous = event.tick
            local id = string.format("%02d", state.pictures)
            capture(state, "together-" .. id, {0, -0.7}, 2, 1152, 480)
            capture(state, "delivery-" .. id, {logistic.position.x, logistic.position.y - 1}, 5, 384, 320)
            capture(state, "repair-" .. id, {builder.position.x, builder.position.y - 1}, 5, 384, 320)
            state.captures[#state.captures + 1] = {tick = event.tick, cargo = logistic.position,
                claw = builder.position, target_health = state.health}
        end
    end
    local delivered = state.requester.get_inventory(defines.inventory.chest).get_item_count("iron-gear-wheel")
    if (state.pictures == 12 and delivered > 0) or event.tick - state.started > 7200 then
        helpers.write_file("steam-bots-review.json", helpers.table_to_json{
            passed = state.pictures == 12 and delivered > 0,
            repair_ticks = state.repair_ticks, delivered = delivered, captures = state.captures,
        }, false)
        storage.finished = true
    end
end)
