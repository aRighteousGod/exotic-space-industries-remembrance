-- Private real-player capture. The bridge invokes the ordinary admission callback.
local variants={"witness-engine","palimpsest","black-suture","classic"}
local cues={168,90,90,20}

local function skip_freeplay_intro()
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true)
        remote.call("freeplay","set_disable_crashsite",true)
    end
end
script.on_init(skip_freeplay_intro)
script.on_configuration_changed(skip_freeplay_intro)

local function capture(player,phase)
    for name,daytime in pairs{day=0,night=0.5} do
        game.take_screenshot{player=player,by_player=player,surface=player.surface,position=player.position,
            zoom=1,resolution={1280,864},daytime=daytime,show_gui=true,hide_clouds=true,hide_fog=true,
            force_render=true,path="arrival-settings/"..variants[storage.case].."-"..name.."-"..phase..".png"}
    end
end
script.on_event(defines.events.on_tick,function(event)
    if storage.finished then return end
    local player=game.connected_players[1]
    if not storage.initialized then
        storage.initialized=true
        game.tick_paused=false
        log("Arrival review initialized at "..event.tick.." with "..#game.connected_players.." connected player(s)")
    end
    if not (player and player.character and event.tick>10) then return end
    if not storage.case then
        local s=game.create_surface("arrival-settings-review",{width=128,height=96,autoplace_controls={}})
        s.request_to_generate_chunks({0,0},2)
        s.force_generate_chunk_requests()
        local tiles={}
        for x=-32,32 do for y=-24,24 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        s.set_tiles(tiles)
        for _,item in pairs(s.find_entities_filtered{area={{-30,-22},{30,22}}}) do
            if item.valid and item.type~="character" then item.destroy() end
        end
        s.destroy_decoratives{area={{-30,-22},{30,22}}}
        for x=-16,16,4 do
            s.create_entity{name="assembling-machine-2",position={x,-6},force=player.force}
            s.create_entity{name="pipe",position={x,4},force=player.force}
        end
        player.teleport({0,0},s)
        player.opened=nil
        storage.case=1
        storage.start=event.tick+5
    end
    local elapsed=event.tick-storage.start
    if elapsed==0 then
        log("Capturing arrival "..variants[storage.case])
        player.clear_console()
        remote.call("arrival-settings-review","start",player.index,storage.case,event.tick)
    elseif elapsed==2 then
        capture(player,"entry")
        game.auto_save("arrival-entry-"..variants[storage.case])
    elseif elapsed==cues[storage.case]+6 then capture(player,"warning")
    elseif elapsed==cues[storage.case]+126 then
        if storage.case==#variants then
            game.set_wait_for_screenshots_to_finish()
            helpers.write_file("arrival-settings/report.json",helpers.table_to_json{complete=true,captures=16},false)
            storage.finished=true
        else
            storage.case=storage.case+1
            storage.start=event.tick+70
        end
    end
end)
