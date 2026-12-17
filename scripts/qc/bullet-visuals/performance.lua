-- Fixed native benchmark scene; no screenshots or periodic refill work.
local families=require("bullet-families")
local config=require("performance-config")
local benchmark_zoom=2^(-7/3)
local function snapshot(s)
    local rounds,damage=0,0
    for _,lane in ipairs(s.lanes) do
        local inventory=lane.gun.get_inventory(defines.inventory.turret_ammo)
        for i=1,#inventory do local a=inventory[i];if a.valid_for_read then rounds=rounds+(a.count-1)*a.prototype.magazine_size+a.ammo end end
        damage=damage+(lane.health-lane.target.health)
    end
    return {rounds=rounds,damage=damage,population=#s.lanes,projectiles=#s.surface.find_entities_filtered{type="projectile"}}
end
script.on_init(function()
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true) end
    local surface=game.create_surface("bullet-performance",{width=1024,height=512,autoplace_controls={},autoplace_settings={entity={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({140,50},7);surface.force_generate_chunk_requests()
    for _,e in pairs(surface.find_entities()) do e.destroy() end
    local tiles={};for x=-8,310 do for y=-8,130 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles);surface.freeze_daytime=true;surface.daytime=.5
    local s={surface=surface,start=game.tick,lanes={}};storage.bullet_performance=s
    for i=0,100 do
        local x=i<100 and (i%10)*30 or 0
        local y=i<100 and math.floor(i/10)*11 or 120
        local f=families[i%#families+1]
        local target=assert(surface.create_entity{name="esir-bullet-qc-target",position={x+18,y},force="enemy"})
        local gun=assert(surface.create_entity{name=i<100 and "esir-bullet-perf-gun" or "esir-bullet-perf-minigun",position={x,y},force="player"})
        gun.orientation=.25;gun.shooting_target=target
        gun.get_inventory(defines.inventory.turret_ammo).insert{name=f.ammo,count=1000}
        s.lanes[#s.lanes+1]={gun=gun,target=target,health=target.health}
    end
    surface.create_entity{name="esir-bullet-perf-power",position={-5,120},force="player"}
    surface.create_entity{name="substation",position={-3,117},force="player"}
    s.camera_anchor=surface.create_entity{name="esir-bullet-perf-power",position={140,58},force="player"}
    s.initial=snapshot(s)
end)
script.on_event(defines.events.on_tick,function(event)
    local s=storage.bullet_performance
    if not s then return end
    local player=game.get_player(1)
    if player and player.connected and (not s.viewer or (s.ready and event.tick-s.start<1200)) then
        if not s.viewer then player.set_controller{type=defines.controllers.spectator} end
        -- Settle join/arrival controller changes during warmup, then leave the
        -- camera untouched throughout the measured interval.
        player.centered_on=s.camera_anchor
        player.zoom_limits={closest={zoom=benchmark_zoom},furthest={zoom=benchmark_zoom},furthest_game_view={zoom=.1}}
        player.zoom=benchmark_zoom;player.force.chart(s.surface,{{-20,-20},{330,150}});s.viewer=true
    end
    if event.tick-s.start==60 then
        s.surface.destroy_decoratives{}
        for _,e in pairs(s.surface.find_entities()) do
            if e.name~="esir-bullet-qc-target" and e.name~="esir-bullet-perf-gun"
                and e.name~="esir-bullet-perf-minigun" and e.name~="esir-bullet-perf-power"
                and e.name~="substation" then e.destroy() end
        end
    end
    if game.is_multiplayer() and not s.ready and event.tick-s.start>=600 then
        for i,lane in ipairs(s.lanes) do assert(lane.target.health<lane.health,"Idle performance lane "..i) end
        s.ready=true;s.baseline=snapshot(s)
        helpers.write_file("bullet-performance-ready.json",helpers.table_to_json{run_id=config.run_id,engine_version=script.active_mods.base,
            fidelity=config.fidelity,inventory=s.baseline,mods=script.active_mods},false)
        game.server_save("bullet-performance")
    elseif s.ready then
        -- The checkpoint is taken at tick 600. Benchmark replays may retain the
        -- server save's multiplayer flag; use the saved tick boundary instead.
        local elapsed=event.tick-s.start-600
        local camera
        if s.viewer and (elapsed==600 or elapsed==3500) then
            camera={surface=player.surface.name,position=player.position,zoom=player.zoom,render_mode=player.render_mode,
                controller=player.controller_type,anchored=player.centered_on==s.camera_anchor}
            helpers.write_file("bullet-performance-camera.json",helpers.table_to_json(camera),false)
            assert(player.surface==s.surface and player.render_mode~=defines.render_mode.chart
                and camera.anchored and math.abs(player.zoom-benchmark_zoom)<.00001,
                "Performance camera left native world view: "..helpers.table_to_json(camera))
        end
        if elapsed==600 then helpers.write_file("bullet-performance-warm.json",helpers.table_to_json{run_id=config.run_id,tick=event.tick,camera=camera},false) end
        if elapsed==3500 then
            local ending=snapshot(s)
            helpers.write_file("bullet-performance-end.json",helpers.table_to_json{run_id=config.run_id,engine_version=script.active_mods.base,
                fidelity=config.fidelity,elapsed=elapsed,viewer=s.viewer==true,camera=camera,inventory=ending,
                shots=s.baseline.rounds-ending.rounds,damage=ending.damage-s.baseline.damage},false)
        end
    end
end)
