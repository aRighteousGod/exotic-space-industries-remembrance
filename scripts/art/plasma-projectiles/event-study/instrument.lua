if script.mod_name=="esir-plasma-effect-assets" then
    local wave=require("__esir-plasma-effect-assets__.lib.ground_shockwave")
    local emit=wave.emit
    local capture=false
    local light_only=false
    local rows={}
    wave.emit=function(surface,shot,age,anchors,material,terrain)
        if light_only then return end
        if not capture then return emit(surface,shot,age,anchors,material,terrain) end
        local function birth(p)
            rows[#rows+1]={game.tick,shot.born,shot.key,surface.index,p.name,p.position[1],p.position[2],
                p.movement[1],p.movement[2],p.height,p.vertical_speed,p.frame_speed}
            surface.create_particle(p)
        end
        local proxy={index=surface.index,get_tile=surface.get_tile,create_particle=birth}
        emit(proxy,shot,age,anchors,material,terrain)
    end
    remote.add_interface("helios-event-witness",{
        trace=function() capture=true end,light_only=function(v) light_only=v end,
        flush=function() helpers.write_file("study/traces.json",helpers.table_to_json(rows),false) end,
        state=function()
            local active=storage.active or {}
            local seen,births={},0
            for _,q in pairs(storage.queues or {}) do
                for due,list in pairs(q.due) do
                    for _,shot in ipairs(list) do seen[shot]=true end
                end
            end
            local actors=#active
            for _,shot in ipairs(active) do births=births+shot.births end
            for shot in pairs(seen) do actors=actors+1;births=births+shot.births end
            return {ticking=script.get_event_handler(defines.events.on_tick)~=nil,
                trigger=script.get_event_handler(defines.events.on_script_trigger_effect)~=nil,
                started=storage.shots or 0,actors=actors,births=births}
        end})
end
