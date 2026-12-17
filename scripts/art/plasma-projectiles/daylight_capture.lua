-- Private recorder. The second take repeats the first take's particle births at the same coordinates.
return function(families,surface,fire_all,origin,samples,restore,ground)
    local floors={1,2,3,1,1,4}
    local actors,centers,focus,wide_ticks={},{},{},{}
    local first,impact,replay,done
    local records,soil_ticks={},{}
    local function sample(t)
        return t>=0 and (t<=96 or (t<=132 and t%2==0))
    end
    local function photo(p,path,center,zoom,w,h)
        game.take_screenshot{player=p,surface=surface(),position=center,zoom=zoom,resolution={w,h},
            show_gui=false,show_entity_info=false,hide_health_bars=true,anti_alias=true,
            hide_clouds=true,hide_fog=true,force_render=true,path="daylight/"..path..".png"}
    end
    local function patch(points,at,shore)
        -- Compose around several adjacent releases. The shoreline favors the water-side spray.
        local best,score=nil,-1
        for x=-12,12,.5 do for y=-12,12,.5 do
            local cx,cy=at.x+x,at.y+y
            local sum=0
            for _,v in ipairs(points) do
                local dx,dy=(v[1]-cx)/4.1,(v[2]-.35-cy)/2.45
                local weight=(v[3]=="droplet" and shore) and 9 or (v[4]=="dust" and 4 or (v[4]=="chip" and 2 or 1))
                sum=sum+weight*math.max(0,1-dx*dx-dy*dy)
            end
            if sum>score then score=sum;best={x=cx,y=cy} end
        end end
        return best
    end
    return function(tick)
        local p=game.get_player(1)
        if done or not p or not p.connected then return end
        local s=surface()
        if not first then
            first=tick
            s.daytime=0
            s.freeze_daytime=true
            s.wind_speed=0
            storage.day_trace={}
            for i,f in ipairs(families) do
                ground.floor(s,floors[i],origin(i),samples)
                storage.day_trace[f.key]={}
            end
        end
        if tick==first+60 then assert(fire_all(tick)) end
        if not impact and storage.lanes[1].impact then
            impact=storage.lanes[1].impact
            for i,l in ipairs(storage.lanes) do
                assert(l.impact==impact)
                centers[i]=l.ground.center
            end
        end
        local age=impact and tick-impact
        if (not impact and tick>=first+84 and tick%2==0) or (age and sample(age)) then
            wide_ticks[#wide_ticks+1]=tick
            for i,f in ipairs(families) do photo(p,f.key.."/wide-"..tick,origin(i),.47,424,424) end
            game.set_wait_for_screenshots_to_finish()
        end
        if age==495 then
            assert(s.darkness<.01)
            storage.day_first=storage.day_trace
            storage.day_trace={}
            storage.ground_study_mode="particles"
            for i,f in ipairs(families) do
                local lane=storage.lanes[i]
                assert(lane.phase=="ready" and lane.last_ground.births==#storage.day_first[f.key])
                for j=1,4 do assert(lane.hits[j]==1) end
                restore(i)
                for _,e in ipairs(lane.targets) do assert(e.destroy()) end
                focus[i]=patch(storage.day_first[f.key],centers[i],floors[i]==4)
                storage.day_trace[f.key]={}
                photo(p,f.key.."/clean",focus[i],2.35,648,424)
            end
            game.set_wait_for_screenshots_to_finish()
            replay=tick+8
        end
        if not replay or tick<replay then return end
        local t=tick-replay
        if t<=140 then
            for i,f in ipairs(families) do
                if t==0 then actors[i]=ground.start(s,f.key,centers[i],tick,storage.lanes[i].shots) end
                if actors[i] and not ground.update(s,actors[i],tick) then actors[i]=nil end
                if sample(t) then photo(p,f.key.."/detail-"..t,focus[i],2.35,648,424) end
            end
        end
        if sample(t) then game.set_wait_for_screenshots_to_finish() end
        if t==140 then
            for i,f in ipairs(families) do
                local source,matched=storage.day_first[f.key],storage.day_trace[f.key]
                assert(#source==#matched and #source>0)
                local counts,stages={},{}
                for n,v in ipairs(source) do
                    for j=1,#v do assert(v[j]==matched[n][j],"unmatched particle birth") end
                    counts[v[3]]=(counts[v[3]] or 0)+1
                    stages[v[7]]=(stages[v[7]] or 0)+1
                end
                records[f.key]={material=ground.floors[floors[i]],births=#source,particles=counts,
                    stages=stages,wide_center=origin(i),focus=focus[i]}
                if floors[i]==4 then assert(counts.droplet and counts["soil-chip"],"mixed shoreline") end
                ground.floor(s,1,origin(i),samples)
                storage.day_trace[f.key]={}
            end
        end
        -- One common floor and camera scale expose the six silhouettes. Wait for
        -- the last particles of the close-up to expire before recording this take.
        local soil_age=t-195
        if soil_age<0 then return end
        for i,f in ipairs(families) do
            if soil_age==0 then actors[i]=ground.start(s,f.key,centers[i],tick,storage.lanes[i].shots) end
            if actors[i] and not ground.update(s,actors[i],tick) then actors[i]=nil end
            if soil_age<=154 and soil_age%2==0 then
                photo(p,f.key.."/soil-"..soil_age,origin(i),.38,384,352)
            end
        end
        if soil_age<=154 and soil_age%2==0 then
            soil_ticks[#soil_ticks+1]=soil_age
            game.set_wait_for_screenshots_to_finish()
        end
        if soil_age==156 then
            for _,f in ipairs(families) do
                local trace=storage.day_trace[f.key]
                local stages,roles={},{}
                for _,v in ipairs(trace) do
                    stages[v[7]]=(stages[v[7]] or 0)+1
                    roles[v[4]]=(roles[v[4]] or 0)+1
                end
                assert(#trace==1152 and stages.contact==288 and stages.front==648 and stages.fallout==216)
                assert(roles.grit==720 and roles.dust==228 and roles.chip==204)
                records[f.key].soil={births=#trace,roles=roles,stages=stages}
            end
            helpers.write_file("daylight/take.json",helpers.table_to_json({daytime=s.daytime,darkness=s.darkness,
                impact=impact,wide_ticks=wide_ticks,soil_ticks=soil_ticks,families=records,engine=script.active_mods.base,
                pack=script.active_mods["helios-plasma-effects"]}),false)
            done=true
        end
    end
end
