-- A private review scenario. Copy as scenarios/release-review/control.lua in
-- an isolated write-data directory, then launch with --load-scenario release-review.
local function move(unit, x, y)
    unit.commandable.set_command{type=defines.command.go_to_location, destination={x,y},
        radius=0.25, distraction=defines.distraction.none}
end

script.on_event(defines.events.on_player_created, function(event)
    local player = game.get_player(event.player_index)
    local style = settings.startup["ei-bullet-lingering-style"].value
    assert(style ~= "original", "The native release review needs custom lingering effects.")
    log("ESIR release review: "..style)
    local surface = game.create_surface("release-review", {width=64, height=64,
        autoplace_settings={entity={treat_missing_as_default=false}, decorative={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({0,0}, 1)
    surface.force_generate_chunk_requests()
    surface.always_day = true
    local tiles = {}
    for x=-13,13 do
        for y=-14,14 do
            tiles[#tiles+1]={name=y<0 and "sand-1" or "grass-1", position={x,y}}
        end
    end
    surface.set_tiles(tiles)
    player.set_controller{type=defines.controllers.god}
    player.teleport({0,0}, surface)
    player.zoom=1.5
    player.force.chart(surface, {{-16,-8},{16,8}})
    storage.hosts={}
    storage.hosts={{family="cryo",y=-7},{family="corrosive",y=7}}
    storage.start=game.tick+30
end)

script.on_event(defines.events.on_tick, function(event)
    if not storage.start then return end
    local t = event.tick-storage.start
    if t < 0 or t > 366 then return end
    local s = game.surfaces["release-review"]
    for _,host in ipairs(storage.hosts) do
        if t==0 then
            host.unit=assert(s.create_entity{name="medium-biter",position={-2.8,host.y},force="player"})
            -- Suppress damage splashes from the mod profile in this visual fixture.
            host.unit.destructible=false
            for _,suffix in ipairs({"-ammo-sticker","-ammo-accent-sticker"}) do
                assert(s.create_entity{name="ei-"..host.family..suffix, target=host.unit,position=host.unit.position})
            end
            move(host.unit,4.2,host.y)
        elseif t==120 then move(host.unit,-4,host.y+0.35)
        elseif t==204 then host.unit.commandable.set_command{type=defines.command.stop}
        elseif t==270 then move(host.unit,4.2,host.y) end
        local detail=(t>=11 and t<=15) or (t>=61 and t<=65)
        local movie=t%3==0 and t<=363
        if movie or detail then
            local camera={0,host.unit.position.y-0.27}
            local path=string.format("release-review/%s/%03d.png",host.family,t)
            game.take_screenshot{player=1,surface=s,position=camera,zoom=1.5,resolution={704,192},
                path=path,show_gui=false,show_entity_info=false,hide_health_bars=true,force_render=true}
        end
    end
    if t%3==0 and t<=363 then
        local a,b=storage.hosts[1].unit.position,storage.hosts[2].unit.position
        helpers.write_file("release-review/positions.csv",table.concat({t,a.x,a.y,b.x,b.y},",").."\n",true)
    elseif t==366 then
        helpers.write_file("release-review/done.txt","Two active hosts, 122 movie frames per host.")
        log("ESIR release review finished")
    end
end)
