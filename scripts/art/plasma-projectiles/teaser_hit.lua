-- Isolated close-up take of the real area-delivery hit at the same range positions.
return function(families,surface,fire,origin,samples)
    local settings={{.33,"sand-1",3},{.50,"stone-path",3},{.78,"refined-concrete",3},
        {.38,"range-metal-plate",1},{.66,"dirt-5",2},{0,"grass-2",1}}
    local i,start,rows,layers=1,nil,{},nil
    return function(tick)
        local p=game.get_player(1)
        if i>6 or not p or not p.connected or p.surface~=surface() then return end
        local s,scene,c=surface(),settings[i],origin(i)
        local target=samples[scene[3]]
        local center={x=c.x+target[2],y=c.y+target[3]-1.2}
        local key=families[i].key
        if not start then
            start=tick
            s.daytime=scene[1]
            s.min_brightness=.25
            s.freeze_daytime=true
            local tiles={}
            for x=-24,24 do for y=-16,16 do
                tiles[#tiles+1]={name=scene[2],position={center.x+x,math.floor(center.y)+y}}
            end end
            s.set_tiles(tiles,true,false,false)
            p.teleport(center,s)
            p.zoom=2
        end
        if tick==start+30 then assert(fire(i,tick)) end
        local lane=storage.lanes[i]
        if not lane.impact then assert(tick-start<140);return end
        local t=tick-lane.impact
        local function photo(path,gui)
            game.take_screenshot{player=p,surface=s,position=center,zoom=2.55,resolution={1280,720},
                anti_alias=true,hide_fog=true,hide_clouds=true,show_gui=gui,hide_health_bars=true,
                show_entity_info=false,force_render=true,path=path}
        end
        if t==2 then
            layers={}
            for _,v in pairs(rendering.get_all_objects("helios-plasma-effects")) do
                if v.type=="animation" and v.valid then layers[#layers+1]=v.animation end
            end
            assert(#layers==16,"expected color and glow layers on four victims: "..#layers)
        end
        if t>=2 and t<=94 and t%2==0 then
            local path=string.format("teaser-hits/%s/hit-%04d.png",key,t)
            photo(path,false)
            if t==24 then photo("teaser-hits/"..key.."/with-gui.png",true) end
            rows[#rows+1]={part="hit",t=t,tick=tick,path=path}
            game.set_wait_for_screenshots_to_finish()
        end
        if t==100 then
            for j=1,4 do assert(lane.hits[j]==1) end
            helpers.write_file("teaser-hits/"..key.."/take.json",helpers.table_to_json(
                {family=key,impact=lane.impact,frames=rows,layers=layers,hits=lane.hits}),false)
            i,start,rows,layers=i+1,nil,{},nil
        end
    end
end
