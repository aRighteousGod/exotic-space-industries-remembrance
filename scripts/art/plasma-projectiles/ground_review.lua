-- Injected only into the private review copy. The playable range has no capture loop.
return function(families,surface,fire,fire_all,origin,set_floor,restore,ground)
    local result={}
    local capture_ages={[4]=true,[12]=true,[20]=true,[32]=true,[44]=true,[58]=true,
        [72]=true,[92]=true,[116]=true,[145]=true,[479]=true,[480]=true}
    local takes={{floor=1,pilot=true},{floor=2,pilot=true},{floor=4,pilot=true}}
    for _,mode in ipairs({"off","light","particles","both"}) do
        takes[#takes+1]={floor=1,mode=mode,isolated=true}
    end
    for floor=1,4 do takes[#takes+1]={floor=floor,mode="both"} end
    local function photo(p,path,center,zoom,size)
        game.take_screenshot{player=p,surface=surface(),position=center,zoom=zoom or .41,
            resolution={size or 320,size or 320},show_gui=false,show_entity_info=false,
            hide_clouds=true,hide_fog=true,force_render=true,path="ground-review/"..path..".png"}
    end
    return function(tick)
        local p=game.get_player(1)
        if not p or not p.connected then return end
        if not storage.ground_review then storage.ground_review={step=0,start=tick} end
        local review=storage.ground_review
        if review.done then return end
        if review.step==0 then
            -- Identical terrain and exposure in both resolution tests for each family.
            local age=tick-review.start
            if age==5 or age==16 or age==27 then
                for i,f in ipairs(families) do
                    local at=origin(i)
                    if age>5 then
                        local side=age==16 and 128 or 256
                        rendering.draw_light{sprite="range-ground-"..f.key.."-study-"..side,target=at,
                            surface=surface(),scale=32*27.5/side,color={1,1,1},intensity=.90,time_to_live=7}
                    end
                end
            elseif age==7 or age==18 or age==29 then
                local label=age==7 and "unlit" or (age==18 and "128" or "256")
                for i,f in ipairs(families) do photo(p,"resolution/"..f.key.."-"..label,origin(i),.76,704) end
                game.set_wait_for_screenshots_to_finish()
            elseif age==40 then review.step=1;review.start=tick+1 end
            return
        end
        local take=takes[review.step]
        if not take then
            helpers.write_file("ground-review/done.json",helpers.table_to_json({takes=result,version=script.active_mods.base,
                pack=script.active_mods["helios-plasma-effects"]}),false)
            review.done=true
            return
        end
        local age=tick-review.start
        if age==0 then
            assert(set_floor(take.floor),"floor busy")
            storage.ground_study_mode=take.mode
            if not take.isolated and not take.pilot and take.floor==1 then
                for i,f in ipairs(families) do photo(p,"handoff/"..f.key.."-ground",origin(i),1,960) end
                game.set_wait_for_screenshots_to_finish()
            end
            review.hit=nil
            review.actors={}
            if take.isolated then
                for i,f in ipairs(families) do review.actors[i]=ground.start(surface(),f.key,origin(i),tick,17) end
                review.hit=tick
            elseif take.pilot then
                assert(fire(2,tick) and fire(5,tick))
            else
                assert(fire_all(tick))
            end
            if not take.isolated then assert(not set_floor(take.floor),"busy floor change") end
        end
        if take.isolated then
            for i,actor in pairs(review.actors) do if not ground.update(surface(),actor,tick) then review.actors[i]=nil end end
        elseif not review.hit then
            local impact=storage.lanes[2].impact
            if impact and impact>=review.start then review.hit=impact end
        end
        if not review.hit then return end
        local t=tick-review.hit
        local prefix=take.pilot and ("pilot-"..take.floor) or (take.isolated and ("only-"..take.mode) or ("floor-"..take.floor))
        if capture_ages[t] and (not take.isolated or t<146) then
            for i,f in ipairs(families) do
                if not take.pilot or i==2 or i==5 then
                    if t<146 or (not take.pilot and take.floor==1) then
                        photo(p,prefix.."/"..f.key.."-"..t,origin(i),t>=479 and 1 or .41,t>=479 and 960 or 320)
                    end
                end
            end
            game.set_wait_for_screenshots_to_finish()
        end
        if not take.pilot and not take.isolated and take.floor==1 and t==26 then
            game.auto_save("plasma-ground-active")
        end
        if (take.isolated and t==150) or (not take.isolated and t==490) then
            local counts={}
            if not take.isolated then
                for i,f in ipairs(families) do
                    if not take.pilot or i==2 or i==5 then
                        local lane=storage.lanes[i]
                        assert(not lane.ground and lane.phase=="ready" and lane.last_ground.births>0,f.key)
                        for j=1,4 do assert(lane.hits[j]==1,f.key.." target "..j) end
                        assert(surface().count_entities_filtered{name="ei-plasma-"..f.key.."-scar-cold",position=origin(i),radius=1}==1,prefix.." missing settled "..f.key)
                        counts[f.key]=lane.last_ground
                        local expected=({1152,806,408})[take.floor]
                        if expected then assert(lane.last_ground.births==expected,f.key.." floor count "..lane.last_ground.births) end
                        restore(i)
                    end
                end
            end
            result[prefix]=counts
            review.step=review.step+1
            review.start=tick+1
        end
    end
end
