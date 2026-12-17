-- Installed only in the isolated graphics fixture. Each pass uses the same floor and path.
local families=require("families")
local directions={{0,-1},{1,0},{0,1},{-1,0}}
local passes={"empty","body","original","light","pivot"}
local shots={}
local start

script.on_event(defines.events.on_tick,function(event)
    local player=game.get_player(1)
    if not player or not player.connected then return end
    local surface=player.surface
    if not start then
        start=event.tick
        surface=game.create_surface("orb light fixture",{default_enable_all_autoplace_controls=false,
            autoplace_settings={entity={treat_missing_as_default=false,settings={}},
                decorative={treat_missing_as_default=false,settings={}}}})
        player.set_controller{type=defines.controllers.spectator}
        player.teleport({0,0},surface)
        surface.always_day=false
        surface.daytime=.5
        surface.freeze_daytime=true
        surface.request_to_generate_chunks({0,0},3)
        surface.force_generate_chunk_requests()
        local pad={}
        for x=-60,60 do for y=-60,60 do
            pad[#pad+1]={name="lab-dark-1",position={x,y}}
        end end
        surface.set_tiles(pad,true,true,true)
        return
    end
    local age=event.tick-start-1
    local group=math.floor(age/33)
    local dir=math.floor(group/#passes)+1
    if dir>#directions then
        if dir==#directions+1 and age%33==0 then helpers.write_file("orb/done.json","{}",false) end
        return
    end
    local dx,dy=directions[dir][1],directions[dir][2]
    local mode=passes[group%#passes+1]
    local frame=age%33
    if frame==0 then
        for i,f in ipairs(families) do
            local offset=(i-3.5)*14
            local x,y=-27*dx-offset*dy,-27*dy+offset*dx
            shots[i]=assert(surface.create_entity{name=f.key.."-probe-"..mode,force="player",
                position={x,y},target={x+dx*68,y+dy*68},speed=.1})
        end
    elseif frame==5 or frame==14 or frame==23 then
        for i,shot in ipairs(shots) do
            local pos=shot.position
            local speed=.1+.13*frame
            game.take_screenshot{player=player,surface=surface,position={pos.x+dx*speed,pos.y+dy*speed-.5},
                resolution={288,288},zoom=1,anti_alias=false,show_gui=false,show_entity_info=false,
                hide_clouds=true,hide_fog=true,force_render=true,
                path=("orb/%s/%d-%02d-%s.png"):format(families[i].key,dir,frame,mode)}
        end
        game.set_wait_for_screenshots_to_finish()
    end
end)
