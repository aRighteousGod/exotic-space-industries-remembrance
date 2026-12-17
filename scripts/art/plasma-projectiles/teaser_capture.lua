-- Camera and terrain dressing for a private recorder. The release pack owns every effect.
return function(families,surface,fire,x_of,origin,samples)
    local scenes={
        {time=.33,terrain="sand",tile="sand-1",subject=1,focus={-7,-4}},
        {time=.50,terrain="cobbles",tile="stone-path",subject=2,focus={6,-3}},
        {time=.78,terrain="concrete",tile="refined-concrete",subject=3,focus={-5,-5}},
        {time=.38,terrain="metal",tile="range-metal-plate",subject=1,focus={-3,-4}},
        {time=.66,terrain="shore",tile="dirt-5",subject=2,focus={-7,1}},
        {time=0,terrain="grass",tile="grass-2",subject=1,focus={-5,-4}},
    }
    local current,start,launch,last_y,frames=1,nil,nil,nil,{}
    local function dress(s,i)
        local scene,c=scenes[i],origin(i)
        s.daytime=scene.time
        s.freeze_daytime=true
        s.min_brightness=.25
        s.wind_speed=0
        if i>1 then
            for _,e in pairs(s.find_entities_filtered{name="ei-plasma-"..families[i-1].key.."-scar-cold"}) do e.destroy() end
        end
        -- Only the filmed lane needs victims. Firing restores that lane's four targets.
        for other,lane in ipairs(storage.lanes) do
            if other~=i then
                for _,entity in ipairs(lane.targets) do if entity.valid then entity.destroy() end end
            end
        end
        local tiles={}
        for dx=-29,29 do for y=-51,42 do
            local dy=y-c.y
            local tile=scene.tile
            local band=math.sin(dx*.19+dy*.11)+math.sin(dx*.09-dy*.18)
            if scene.terrain=="sand" and band>.92 then tile="sand-2"
            elseif scene.terrain=="grass" and band>.78 then tile="grass-1"
            elseif scene.terrain=="concrete" and math.abs(dx)>11 then tile="concrete"
            elseif scene.terrain=="metal" and math.abs(dx)>=11 then
                tile=math.abs(dx)==11 and y%18<4 and "hazard-concrete-left" or "refined-concrete"
            elseif scene.terrain=="shore" then
                local bank=-6.4-.27*dy+1.65*math.sin(dy*.23)+.9*math.cos(dy*.11)
                if math.abs(dy)<6 then bank=math.min(bank,-5.9) end
                for _,v in ipairs(samples) do
                    local edge=20-(dy-v[3])^2
                    if edge>0 then bank=math.min(bank,v[2]-math.sqrt(edge)) end
                end
                if dx<bank then tile="water" end
            end
            tiles[#tiles+1]={name=tile,position={c.x+dx,y}}
        end end
        s.set_tiles(tiles,true,false,false)
    end
    return function(tick)
        local p=game.get_player(1)
        if current>#families or not p or not p.connected or p.surface~=surface() then return end
        local s=surface()
        local key=families[current].key
        local scene=scenes[current]
        if not start then
            start=tick
            dress(s,current)
            for _,obj in pairs(rendering.get_all_objects(script.mod_name)) do
                if obj.type=="text" then obj.destroy() end
            end
        end
        local age=tick-start
        local lane,c=storage.lanes[current],origin(current)
        local function photo(part,t,center,zoom)
            local path=string.format("teasers/%s/%s-%04d.png",key,part,t)
            game.take_screenshot{player=p,surface=s,position=center,zoom=zoom,resolution={1280,720},
                anti_alias=true,hide_clouds=true,hide_fog=true,show_gui=false,hide_health_bars=true,
                show_entity_info=false,force_render=true,path=path}
            frames[#frames+1]={part=part,t=t,tick=tick,path=path}
        end
        local before=#frames
        if age==30 then assert(fire(current,tick)) end
        local hit=lane.impact
        if not hit then
            assert(age<175,"turret did not hit: "..key)
            local shot=s.find_entities_filtered{name="range-"..key.."-shot",limit=1}[1]
            if shot then
                launch=launch or tick
                local pos=shot.position
                local dy=last_y and pos.y-last_y or -.10
                if tick-launch<8 then photo("muzzle",age,{x_of(current),21.8},1.43) end
                photo("flight",tick-launch,{pos.x,pos.y+dy+2.55},2.04)
                last_y=pos.y
            elseif age>=25 and age%3==1 then photo("muzzle",age,{x_of(current),21.8},1.43) end
        else
            local t=tick-hit
            if t<=60 and t%2==0 then photo("impact",t,c,.72) end
            if t<=64 and t%2==0 then
                local v=samples[scene.subject]
                photo("hit",t,{c.x+v[2],c.y+v[3]-.95},2.28)
            end
            if t>=32 and t<=140 and t%3==0 then
                local focus=scene.focus
                photo("detail",t,{c.x+focus[1],c.y+focus[2]},1.42)
            end
            if t>=120 and ((t<=256 and t%4==0) or (t>256 and t%8==0) or t==479 or t==480 or t==494) then
                photo("scar",t,c,.89)
            end
            if t==498 then
                assert(launch and hit-launch>15 and lane.shots==1)
                for j=1,4 do assert(lane.hits[j]==1 and lane.targets[j].health<lane.targets[j].max_health) end
                assert(s.count_entities_filtered{name="ei-plasma-"..key.."-scar-cold",position=c,radius=1}==1)
                helpers.write_file("teasers/"..key.."/take.json",helpers.table_to_json({
                    family=key,daytime=s.daytime,darkness=s.darkness,terrain=scene.terrain,
                    target=samples[scene.subject][1],hits=lane.hits,impact=hit,launch=launch,
                    frames=frames,engine=script.active_mods.base,pack=script.active_mods["helios-plasma-effects"]}),false)
                current=current+1
                start,launch,last_y,frames=nil,nil,nil,{}
            end
        end
        if #frames>before then game.set_wait_for_screenshots_to_finish() end
    end
end
