-- Private main-mod fixture: two real connected clients, save and native rejoin.
local arrival_mp=require("lib/arrival-effects")
local arrival_mp_echo=require("lib/echo-codex")
local arrival_mp_config=require("__esir-qc-native-tests__.arrival-mp-config")
local function arrival_mp_report(label,tick)
    local fixture=storage.arrival_mp
    local rows={}
    for _,player in pairs(game.connected_players) do
        local root=storage.ei and storage.ei.arrival_effects
        local record=root and root.active[player.index]
        rows[#rows+1]={player=player.index,variant=record and record.variant,
            started=record and record.started,elapsed=record and tick-record.started}
    end
    table.sort(rows,function(a,b)return a.player<b.player end)
    local report={passed=true,label=label,tick=tick,run_id=arrival_mp_config.run_id,
        input_hash=arrival_mp_config.input_hash,engine=script.active_mods.base,connected=#game.connected_players,
        original=fixture.original,active=rows}
    local text=helpers.table_to_json(report)
    local path="arrival-multiplayer/"..label..".json"
    helpers.write_file(path,text,false,0)
    for _,player in pairs(game.connected_players) do helpers.write_file(path,text,false,player.index) end
end
remote.add_interface("esir-arrival-multiplayer",{
    joined=function()
        local q=storage.arrival_mp
        if q and q.awaiting_reload and #game.connected_players==2 then game.tick_paused=false end
    end,
    step=function(tick)
        local q=storage.arrival_mp
        if not q then
            if #game.connected_players==0 then return end
            q={first=true};storage.arrival_mp=q
            arrival_mp_report("first-client",tick)
        end
        if not q.started and #game.connected_players==2 then
            q.started=tick;q.original={};q.handles={}
            for _,player in pairs(game.connected_players) do arrival_mp_echo.cancel_arrival(player.index);arrival_mp_echo.queue_arrival(player.index) end
            arrival_mp_echo.flush_pending_arrivals{tick=tick}
            for _,player in pairs(game.connected_players) do
                local record=assert(storage.ei.arrival_effects.active[player.index])
                q.original[player.index]={variant=record.variant,started=record.started}
            end
            arrival_mp_report("both-clients",tick)
        end
        if not q.started then return end
        local elapsed=tick-q.started
        if elapsed==90 and not q.awaiting_reload then
            for _,record in pairs(storage.ei.arrival_effects.active) do
                for _,handle in pairs(record.handles) do q.handles[#q.handles+1]=handle end
            end
            assert(#q.handles>=4,"Expected visible native animation handles")
            arrival_mp_report("active",tick)
        elseif elapsed==120 and not q.awaiting_reload then
            q.awaiting_reload=true
            game.tick_paused=true
            arrival_mp_report("checkpoint",tick)
            game.server_save("arrival-mp-checkpoint")
        elseif q.awaiting_reload and not q.resumed and #game.connected_players==2 then
            for index,original in pairs(q.original) do
                local record=assert(storage.ei.arrival_effects.active[index])
                assert(record.variant==original.variant and record.started==original.started,"Join rerolled or restarted a saved arrival")
                local live=0
                for _,handle in pairs(record.handles) do if handle.valid then live=live+1 end end
                assert(live==4 and record.light and record.light.valid,"Saved arrival lost its native render objects")
            end
            q.resumed=true
            arrival_mp_report("rejoined",tick)
        elseif q.resumed and elapsed>=288 and not q.complete then
            for index in pairs(q.original) do assert(storage.ei.arrival_effects.active[index]==nil,"Completed multiplayer arrival remains active") end
            for _,handle in ipairs(q.handles) do assert(not handle.valid,"Completed native handle leaked") end
            q.complete=true
            arrival_mp_report("complete",tick)
        end
    end,
})
