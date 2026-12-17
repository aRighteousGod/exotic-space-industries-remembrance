-- Runs only in the private film scenario. Shots and ground effects are created by the real turrets.
return function(families,surface,fire,fire_all,origin)
    local uhd=require("film_uhd")
    local film_family=require("film_family")
    local resolution=uhd and {3840,2160} or {1920,1080}
    -- These are world-camera zooms. Doubling the resolution alone would double the visible footprint.
    local zooms={gun=5.4,flight=8.4,arrival=2.27,blast=2.27,particles=4.15,scar=2.32,terrain=2.32,
                 formation=.654,finale=.608}
    local scenes={
        {day=.32,tile="sand-1",other="sand-2",focus={-5,-4}},
        {day=.50,tile="stone-path",focus={5,-3}},
        {day=.78,tile="refined-concrete",focus={-4,-4}},
        {day=.39,tile="range-metal-plate",focus={-4,-2}},
        {day=.64,tile="dirt-5",shore=true,focus={-4,-3}},
        {day=.00,tile="grass-2",other="grass-1",focus={-5,-3}},
    }
    local start={x=0,y=81}
    local finish={x=0,y=-59}
    local index,begin,launch,solo,rows,previous=1,nil,nil,nil,{},nil
    local stands={}
    local volley_ticks,volley_launch={},{}
    local function terrain(s,scene)
        local tiles={}
        for x=-116,110 do for y=-91,108 do
            local tile=scene.tile
            if scene.other and math.sin(x*.071+y*.12)+math.cos(x*.037-y*.19)>.85 then tile=scene.other end
            if scene.shore and x < -9+1.4*math.sin(y*.14)+1.6*math.cos(y*.045) then tile="water" end
            if tile=="range-metal-plate" and math.abs(x)>12 then tile="refined-concrete" end
            tiles[#tiles+1]={name=tile,position={x,y}}
        end end
        s.set_tiles(tiles,true,false,false)
        s.daytime=scene.day
        s.freeze_daytime=true
        s.min_brightness=.26
        s.wind_speed=0
    end
    local function photo(p,s,key,part,t,tick,center,zoom)
        if film_family and key~=film_family and key~="volley" then return end
        local file=string.format("%s/%s-%04d.jpg",key,part,t)
        local actual_zoom=uhd and zooms[part] or zoom
        game.take_screenshot{player=p,surface=s,position=center,zoom=actual_zoom,resolution=resolution,quality=99,
            anti_alias=true,show_gui=false,hide_clouds=true,hide_fog=true,hide_health_bars=true,show_entity_info=false,
            force_render=true,path="showcase/"..file}
        rows[#rows+1]={part=part,t=t,tick=tick,file=file}
    end
    return function(tick)
        local p=game.get_player(1)
        if index>7 or not p or not p.connected or p.surface~=surface() then return end
        local s=surface()
        local live=index<=6
        local key=live and families[index].key or "volley"
        local lane=storage.lanes[live and index or 1]
        if not begin then
            begin=tick
            if film_family then game.speed=(key==film_family or key=="volley") and 1 or 32 end
            for _,v in pairs(rendering.get_all_objects(script.mod_name)) do if v.type=="text" then v.destroy() end end
            if live then
                if index==1 then
                    for i,l in ipairs(storage.lanes) do
                        stands[i]={name=l.turret.name,position=l.turret.position}
                        l.turret.destroy()
                        l.turret=nil
                    end
                end
                terrain(s,scenes[index])
                storage.showcase_aim=finish
                solo=assert(s.create_entity{name=stands[index].name,position=start,force="player"})
                solo.orientation=0
                solo.energy=1.6e9
                lane.turret=solo
                for _,l in ipairs(storage.lanes) do
                    for _,target in ipairs(l.targets) do if target.valid then target.destroy() end end
                end
            else
                terrain(s,{day=.405,tile="dirt-7",other="dirt-5"})
                for i,l in ipairs(storage.lanes) do
                    assert(l.phase=="ready")
                    l.impact=nil
                    l.turret=assert(s.create_entity{name=stands[i].name,position=stands[i].position,force="player"})
                    l.turret.orientation=0
                    l.turret.energy=1.6e9
                end
            end
        end
        local age=tick-begin
        if film_family and live and age==20 then photo(p,s,key,"terrain",0,tick,finish,1.10) end
        if age==(uhd and 138 or 32) then
            if live then
                assert(fire(index,tick))
                if not film_family then
                    for _,v in ipairs(lane.targets) do if v.valid then v.destroy() end end
                end
            else assert(fire_all(tick)) end
        end
        local impact=lane.impact
        local before=#rows
        if not impact then
            assert(age<(uhd and 410 or 210),"missed shot: "..key)
            if live then
                local shot=s.find_entities_filtered{name="range-"..key.."-shot",limit=1}[1]
                if shot then
                    launch=launch or tick
                    local pos=shot.position
                    local dy=previous and pos.y-previous.y or -.1
                    local elapsed=tick-launch
                    if elapsed<10 then photo(p,s,key,"gun",age,tick,{start.x,start.y-2.2},2.15) end
                    local center={pos.x,pos.y+dy+(uhd and 1.90 or 2.55)}
                    photo(p,s,key,"flight",elapsed,tick,center,2.85)
                    if pos.y-finish.y<26 then photo(p,s,key,"arrival",elapsed,tick,finish,1.00) end
                    previous={x=pos.x,y=pos.y}
                elseif age>=20 and (uhd or age%2==0) then photo(p,s,key,"gun",age,tick,{start.x,start.y-2.2},2.15) end
            else
                local sy
                for i,f in ipairs(families) do
                    local proj=s.find_entities_filtered{name="range-"..f.key.."-shot",limit=1}[1]
                    if proj then volley_launch[i]=volley_launch[i] or tick;sy=proj.position.y end
                end
                if age>=20 and (uhd or sy or age%2==0) then
                    if sy then launch=launch or tick end
                    photo(p,s,key,"formation",age,tick,{0,sy and (sy+2) or 20},.304)
                end
            end
        else
            local t=tick-impact
            if live then
                if t<=(uhd and 155 or 80) and (uhd or t%2==0 or t==1) then photo(p,s,key,"blast",t,tick,finish,1.00) end
                if t>=48 and t<=150 and (uhd or t%2==0) then
                    local f=scenes[index].focus
                    photo(p,s,key,"particles",t,tick,{finish.x+f[1],finish.y+f[2]},1.64)
                end
                if t>=138 and (uhd or t%4==0 or (t<255 and t%2==0) or (t>=475 and t<=484) or t==494) then
                    photo(p,s,key,"scar",t,tick,finish,1.10)
                end
            else
                if t<=492 and (uhd or t%4==0 or (t<132 and t%2==0) or t==1 or (t>=475 and t<=484)) then
                    photo(p,s,key,"finale",t,tick,{0,-26},.304)
                end
            end
            if t==500 then
                if live then
                    local glass=assert(s.find_entities_filtered{name="ei-plasma-"..key.."-scar-cold",position=finish,radius=1}[1])
                    glass.destroy()
                    assert(lane.shots==1 and launch and impact-launch>=40,
                        key.." shot count "..lane.shots.." and flight ticks "..tostring(launch and impact-launch))
                    lane.turret=nil
                    solo.destroy()
                    storage.showcase_aim=nil
                else
                    for i,f in ipairs(families) do
                        local l=storage.lanes[i]
                        assert(l.shots==2 and volley_launch[i] and l.impact)
                        assert(s.count_entities_filtered{name="ei-plasma-"..f.key.."-scar-cold",position=origin(i),radius=1}==1)
                        volley_ticks[i]=l.impact
                    end
                end
                if film_family and live then
                    for j=1,4 do assert(lane.hits[j] and lane.hits[j]>0,key.." missing hit "..j) end
                end
                if #rows>0 then helpers.write_file("showcase/"..key.."/take.json",helpers.table_to_json({family=key,rows=rows,
                    begin=begin,launch=launch,impact=impact,daytime=s.daytime,darkness=s.darkness,
                    volley_impacts=volley_ticks,volley_launch=volley_launch,settled=true,
                    capture_resolution=resolution,camera_zooms=uhd and zooms or nil,
                    hit_counts=lane.hits,film_family=film_family or nil,
                    engine=script.active_mods.base,pack=script.active_mods["helios-plasma-effects"]}),false) end
                index,begin,launch,previous,solo,rows=index+1,nil,nil,nil,nil,{}
                return
            end
        end
        if #rows>before then game.set_wait_for_screenshots_to_finish() end
    end
end
