-- Supplemental graphical review only; numerical acceptance lives in runtime.lua.
local source = "ei-fluid-rupture-pollution"
script.on_init(function()
    if remote.interfaces.freeplay then remote.call("freeplay", "set_skip_intro", true) end
end)
script.on_event(defines.events.on_tick, function(event)
    local player = game.get_player(1)
    if not player then return end
    if not storage.review then
        player.set_controller{type=defines.controllers.god}
        local surface = game.planets["ei-rupture-qc-pollution"].create_surface()
        surface.request_to_generate_chunks({0,0}, 1)
        surface.force_generate_chunk_requests()
        for _, entity in ipairs(surface.find_entities()) do entity.destroy() end
        local tiles = {}
        for x=-20,20 do for y=-20,20 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        player.teleport({0,8}, surface)
        local tank = surface.create_entity{name="storage-tank", position={0,0}, force=player.force}
        tank.insert_fluid{name="crude-oil", amount=10000}
        local fluid = tank.get_fluid(1)
        local proto = prototypes.fluid[fluid.name]
        local expected = fluid.amount * proto.fuel_value / 1000000 * proto.emissions_multiplier / 54
        tank.die(player.force)
        storage.review = {start=event.tick, surface=surface, expected=expected}
    end
    local state = storage.review
    if event.tick == state.start+30 then
        local actual = state.surface.pollution_statistics.get_input_count(source)
        assert(math.abs(actual-state.expected)<0.0001, "Graph review source amount")
        player.opened = defines.gui_type.production
        helpers.write_file("fluid-rupture-pollution/ready.json", helpers.table_to_json{
            passed=true, expected=state.expected, actual=actual, engine=script.active_mods.base}, false)
    end
    if event.tick > state.start+30 and event.tick % 120 == 0 and player.opened_gui_type == defines.gui_type.production then
        game.take_screenshot{player=player, surface=state.surface, position=player.position,
            resolution={1600,1000}, show_gui=true, path="fluid-rupture-pollution/graph.png"}
    end
end)
