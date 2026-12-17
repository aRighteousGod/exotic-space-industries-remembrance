-- This module runs only in the gallery recorder's private copy of the range.
return function(families, surface, fire_all, x_of, origin, ember)
    local function photo(player, name, center, zoom, width)
        game.take_screenshot{player=player,surface=surface(),position=center,zoom=zoom,
            resolution={width,544},anti_alias=true,hide_clouds=true,hide_fog=true,show_gui=false,
            show_entity_info=false,hide_health_bars=true,force_render=true,path="demos/"..name..".png"}
    end
    return function(tick)
        local p=game.get_player(1)
        if not p or not p.connected or p.surface~=surface() then return end
        if not storage.film then
            storage.film={start=tick,rows={},previous={},flight_ticks={}}
            surface().min_brightness=.25
        end
        local f=storage.film
        if f.done then return end
        local age=tick-f.start
        if age==60 then assert(fire_all(tick)) end
        if age<52 then return end
        local hit=storage.lanes[1].impact
        local elapsed=hit and tick-hit or -1
        if not hit and age>170 then error("The recorded volley never landed") end
        local active=not hit and surface().count_entities_filtered{name="range-"..families[1].key.."-shot"}>0
        if active and not f.launch then f.launch=tick end
        local sample=active or (not hit and age%3==1) or
            (elapsed>=0 and ((elapsed<=192 and elapsed%2==0) or (elapsed>192 and elapsed%4==0) or elapsed==479))
        if sample then
            local index=#f.rows+1
            local phase=hit and (elapsed>=480 and "settled" or (elapsed>=192 and "cooling" or "impact"))
                or (active and "flight" or "turret")
            local row={i=index,tick=tick,phase=phase,elapsed=elapsed}
            for i,design in ipairs(families) do
                local lane=storage.lanes[i]
                local family=design.key
                local x=x_of(i)
                local detail,zoom={x,23.0},1.62
                local left,left_zoom={x,-7},.217
                if active then
                    local shot=assert(surface().find_entities_filtered{name="range-"..family.."-shot",limit=1}[1])
                    local pos=shot.position
                    local old=f.previous[i]
                    local dy=old and (pos.y-old.y) or -.10
                    -- Account for the between-update render, the projectile height,
                    -- and the space needed for detached motes behind the orb.
                    detail={pos.x,pos.y+dy+1.45}
                    zoom=1.55
                    f.previous[i]={x=pos.x,y=pos.y}
                    f.flight_ticks[i]=(f.flight_ticks[i] or 0)+1
                elseif hit then
                    assert(lane.impact==hit)
                    local target=origin(i)
                    detail={target.x,target.y}
                    zoom=.545
                    if elapsed<100 then
                        local biter=lane.targets[1].position
                        left={biter.x,biter.y-.65}
                        left_zoom=1.04
                    else
                        left={target.x+ember[i][1],target.y-ember[i][2]}
                        left_zoom=1.45
                    end
                end
                local prefix=string.format("%s/%03d-",family,index)
                photo(p,prefix.."wide",left,left_zoom,304)
                photo(p,prefix.."detail",detail,zoom,656)
            end
            f.rows[index]=row
            game.set_wait_for_screenshots_to_finish()
        end
        if elapsed==492 then
            local hits={}
            for i,design in ipairs(families) do
                local lane=storage.lanes[i]
                assert(lane.shots==1 and f.flight_ticks[i]>=20)
                assert(not lane.ground and lane.last_ground and lane.last_ground.births==1152)
                assert(surface().count_entities_filtered{name="ei-plasma-"..design.key.."-scar-cold",position=origin(i),radius=1}==1)
                for j=1,4 do assert(lane.hits[j]==1) end
                hits[design.key]=lane.hits
            end
            helpers.write_file("demos/frames.json",helpers.table_to_json({rows=f.rows,launch=f.launch,
                impact=hit,flight_ticks=f.flight_ticks,hits=hits,daytime=surface().daytime,
                pack=script.active_mods["helios-plasma-effects"],base=script.active_mods.base}),false)
            f.done=true
        end
    end
end
