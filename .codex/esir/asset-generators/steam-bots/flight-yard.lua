-- Private interactive scene. The network dispatches all 48 robots normally.
require("yard-media")
local yard_session = require("yard-session")
local reopened = yard_session.reopened
local previous_live_positions = {}
local live_reported = false
local logistic_name = "rp-steam-logistic-bot"
local builder_name = "rp-steam-construction-bot"
local supplies = {"iron-gear-wheel", "copper-cable", "iron-plate", "steel-plate"}

local function open_yard(tick)
    local surface = game.create_surface("Steam Bot Flight Yard", {
        width = 128, height = 96, autoplace_controls = {},
        autoplace_settings = {entity = {treat_missing_as_default = false}},
    })
    surface.request_to_generate_chunks({0, 0}, 2)
    surface.force_generate_chunk_requests()
    local tiles = {}
    for x = -29, 29 do
        for y = -16, 16 do
            local lane = math.abs(y) < 4 or math.abs(x) == 17
            tiles[#tiles+1] = {name = lane and "refined-concrete" or "concrete", position = {x,y}}
        end
    end
    surface.set_tiles(tiles)
    surface.destroy_decoratives{area = {{-30,-17}, {30,17}}}
    surface.daytime = 0
    surface.freeze_daytime = true
    local state = {surface = surface, started = tick, ports = {}, providers = {}, requesters = {},
        banks = {{},{}}, previous = {}, peak_logistic = 0, peak_construction = 0}
    local function place(name, x, y)
        return assert(surface.create_entity{name = name, position = {x,y}, force = "player"})
    end
    for _,x in ipairs{-13, 0, 13} do
        local port = place("roboport", x, 10)
        port.energy = 100000000
        local robots = port.get_inventory(defines.inventory.roboport_robot)
        assert(robots.insert{name = logistic_name, count = 8} == 8)
        assert(robots.insert{name = builder_name, count = 8} == 8)
        port.get_inventory(defines.inventory.roboport_material).insert{name = "repair-pack", count = 100}
        state.ports[#state.ports+1] = port
    end
    for i,supply in ipairs(supplies) do
        local side = i % 2 == 0 and 1 or -1
        local y = -8 + (i-1)*4
        local provider = place("passive-provider-chest", side*16, y)
        provider.insert{name = supply, count = 400}
        local requester = place("requester-chest", -side*16, y)
        requester.get_logistic_sections().add_section("Flight yard").set_slot(1,
            {value = {name = supply, quality = "normal", comparator = "="}, min = 400})
        state.providers[i], state.requesters[i] = provider, requester
    end
    for side,bank in ipairs(state.banks) do
        for i = 0, 23 do
            local x = (side == 1 and -11 or 4) + i % 8
            local y = -6 + math.floor(i/8)*3
            bank[#bank+1] = place("stone-wall", x, y)
        end
    end
    game.forces.player.chart(surface, {{-32,-20},{32,20}})
    for _,player in pairs(game.connected_players) do
        player.set_controller{type = defines.controllers.spectator}
        player.teleport({0,0}, surface)
        player.zoom = 0.95
        player.opened = nil
        player.print("Steam Bot Flight Yard — 24 logistic bots and 24 construction bots. Delivery and repair jobs repeat.")
    end
    return state
end

script.on_nth_tick(15, function(event)
    if #game.connected_players == 0 then return end
    local state = storage.flight_yard
    if not state then
        state = open_yard(event.tick)
        storage.flight_yard = state
    end
    local elapsed = event.tick - state.started
    for _,port in ipairs(state.ports) do
        port.energy = 100000000
        if elapsed % 300 == 0 then
            port.get_inventory(defines.inventory.roboport_material).insert{name="repair-pack",count=12}
        end
    end
    if elapsed % 120 == 0 then
        for i,supply in ipairs(supplies) do
            state.providers[i].insert{name = supply, count = 100}
            state.requesters[i].get_inventory(defines.inventory.chest).clear()
        end
    end
    -- Alternate real damage on opposite sides so builders cross the yard.
    if elapsed % 420 == 0 then
        local bank = state.banks[1 + math.floor(elapsed/420)%2]
        for _,wall in ipairs(bank) do
            if wall.health > wall.max_health*0.28 then
                wall.damage(wall.health - wall.max_health*0.24, "enemy", "physical")
            end
        end
    end
    if state.ready and (not reopened or live_reported) then return end
    local moving = { [logistic_name] = 0, [builder_name] = 0 }
    local positions = {}
    local last = reopened and previous_live_positions or state.previous
    for _,bot in pairs(state.surface.find_entities_filtered{name = {logistic_name,builder_name}}) do
        local pos = bot.position
        local old = last[bot.unit_number]
        if old and (math.abs(pos.x-old.x)+math.abs(pos.y-old.y)) > 0.05 then
            moving[bot.name] = moving[bot.name]+1
        end
        positions[bot.unit_number] = pos
    end
    if reopened then
        previous_live_positions = positions
        if moving[logistic_name] >= 8 and moving[builder_name] >= 8 then
            helpers.write_file(yard_session.marker,helpers.table_to_json{tick=event.tick,
                logistic_in_motion=moving[logistic_name], construction_in_motion=moving[builder_name]}, false)
            live_reported = true
        end
        return
    end
    state.previous = positions
    state.peak_logistic = math.max(state.peak_logistic, moving[logistic_name])
    state.peak_construction = math.max(state.peak_construction, moving[builder_name])
    if moving[logistic_name] >= 8 and moving[builder_name] >= 8 then
        state.ready = true
        game.take_screenshot{surface=state.surface,position={0,0},resolution={1600,900},zoom=1,
            path="steam-bot-flight-yard.png",show_gui=false}
        helpers.write_file("steam-bot-flight-yard.json", helpers.table_to_json{
            tick=event.tick,logistic_in_motion=moving[logistic_name],construction_in_motion=moving[builder_name],
            logistic_stock=24,construction_stock=24}, false)
    end
end)
