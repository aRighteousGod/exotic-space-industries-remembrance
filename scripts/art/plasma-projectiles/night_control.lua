-- Private scenario dispatcher. All moving art and scar lifetimes belong to the engine.
local families=require("families")
local layouts=require("night_layout")
local playback=require("__helios-plasma-effects__.hit_playback")
local ground=require("ground_motion")
local capture_mode=require("range_capture_mode")
local surface_name="Plasma night range"
local baseline,impact_y=24,-26
local samples={
    {"range-target-biter",-9,3},{"range-target-biter",8,-6},
    {"range-target-tank",-4,-8},{"range-reinforced-chest",9,5},
}
local colors={{1,.69,.36},{1,.49,.83},{1,.82,.37},{1,.55,.51},{.42,.77,1},{.62,.94,.45}}
local hit_lane,impact_lane={},{}
for i,f in ipairs(families) do
    hit_lane[(capture_mode and "ei-plasma-" or "esir-plasma-fx-")..f.key.."-hit"]=i
end
for _,layout in ipairs(layouts) do
    for i,row in ipairs(layout) do impact_lane["range-"..row.id.."-impact"]=i end
end
local function display_rows() return layouts[storage.layout or 1] end
local function effects(i) return prototypes.mod_data["range-"..display_rows()[i].id].data end
local function x_of(i) return (i-3.5)*34 end
local function origin(i) return {x=x_of(i),y=impact_y} end
local function surface() return game.surfaces[surface_name] end

local function board(p)
    local panel=p.gui.top.plasma_range
    if panel and panel.floor_row and (#layouts==1 or panel.floor_row.range_layout) then return panel end
    if panel then panel.destroy() end
    panel=p.gui.top.add{type="frame",name="plasma_range",direction="vertical",caption="Plasma night range"}
    local row=panel.add{type="flow",name="controls",direction="horizontal"}
    local items={}
    for i,f in ipairs(display_rows()) do items[i]=i.."  "..f.label end
    row.add{type="drop-down",name="lane",items=items,selected_index=1,tooltip="Select and inspect a lane"}
    row.add{type="button",name="fire",caption="Fire lane",tooltip="Fire one aimed plasma shot"}
    row.add{type="button",name="all",caption="Fire all six",style="confirm_button",tooltip="Fire the six ready turrets together"}
    row.add{type="button",name="range_close_view",caption="Close view"}
    row.add{type="button",name="range_impact_view",caption="Impact view",tooltip="Inspect the target hits and cooling scar in this lane"}
    row.add{type="button",name="overview",caption="Overview"}
    row.add{type="button",name="range_reset",caption="Reset range",tooltip="Clear settled glass and restore the targets"}
    local floors=panel.add{type="flow",name="floor_row",direction="horizontal"}
    if #layouts>1 then
        local choices={"Six families"}
        for _,f in ipairs(families) do choices[#choices+1]=f.impact.." sizes" end
        floors.add{type="label",caption="Compare"}
        floors.add{type="drop-down",name="range_layout",items=choices,selected_index=storage.layout or 1}
    end
    floors.add{type="label",caption="Impact pads"}
    floors.add{type="drop-down",name="range_floor",items=ground.floors,selected_index=storage.floor_index or 1}
    panel.add{type="label",name="status",caption="Six lanes ready  ·  Select a lane for a close view"}
    return panel
end

local function update_panels()
    for _,p in pairs(game.connected_players) do
        if p.surface.name==surface_name then
            local panel=board(p)
            local i=panel.controls.lane.selected_index
            local lane=storage.lanes[i]
            local busy=0
            for _,other in ipairs(storage.lanes) do if other.phase~="ready" then busy=busy+1 end end
            panel.controls.fire.enabled=lane.phase=="ready"
            panel.controls.all.enabled=busy==0
            panel.controls.range_reset.enabled=busy==0
            panel.floor_row.range_floor.enabled=busy==0
            panel.floor_row.range_floor.selected_index=storage.floor_index or 1
            if panel.floor_row.range_layout then
                panel.floor_row.range_layout.enabled=busy==0
                panel.floor_row.range_layout.selected_index=storage.layout or 1
            end
            local row=display_rows()[i]
            panel.status.caption=row.name.."  ·  "..row.label.."  ·  "..lane.phase.."  ·  "..(6-busy).."/6 lanes ready"
        end
    end
end

local function view(p,i,impact)
    local s=surface()
    if p.controller_type~=defines.controllers.spectator then p.set_controller{type=defines.controllers.spectator} end
    p.set_zoom_limits(defines.controllers.spectator,{furthest={zoom=.10},furthest_game_view={zoom=.10},closest={zoom=3}})
    p.teleport({i and x_of(i) or 0,impact and impact_y or -5},s)
    local dim=p.display_resolution
    local columns=impact and 45 or (i and 54 or 209)
    local rows=impact and 39 or (i and 83 or 104)
    p.zoom=math.min(dim.width/(32*columns),dim.height/(32*rows))
end

local function restore(i)
    local lane=storage.lanes[i]
    local s=surface()
    for j,spec in ipairs(samples) do
        local pos={x=x_of(i)+spec[2],y=impact_y+spec[3]}
        local e=lane.targets[j]
        if e and e.valid then e.teleport(pos)
        else
            e=assert(s.create_entity{name=spec[1],position=pos,force="range-samples"})
            lane.targets[j]=e
        end
        e.health=e.max_health
        if e.type=="car" then e.orientation=.125 end
        if e.commandable then
            e.commandable.set_command{type=defines.command.stop,distraction=defines.distraction.none}
        end
    end
    for _,e in pairs(s.find_entities_filtered{name=effects(i).scar.."-cold",
                                                position=origin(i),radius=2}) do e.destroy() end
end

local function fire(i,tick)
    local lane=storage.lanes[i]
    if lane.phase~="ready" then return false end
    restore(i)
    local s=surface()
    local mark=assert(s.create_entity{name="range-"..display_rows()[i].id.."-aim",position=origin(i),force="enemy"})
    lane.mark=mark
    lane.phase="firing"
    lane.armed=tick
    lane.impact=nil
    lane.hits={}
    lane.turret.energy=1.6e9
    lane.turret.shooting_target=mark
    return true
end

local function fire_all(tick)
    for _,l in ipairs(storage.lanes) do if l.phase~="ready" then return false end end
    for i=1,6 do assert(fire(i,tick)) end
    return true
end

local function set_floor(index)
    if not ground.floors[index] then return false end
    for _,lane in ipairs(storage.lanes) do if lane.phase~="ready" then return false end end
    for i=1,#families do
        restore(i)
        if storage.floor_index~=index then ground.floor(surface(),index,origin(i),samples) end
    end
    storage.floor_index=index
    update_panels()
    return true
end

local function place_turret(i)
    local s,lane,row=surface(),storage.lanes[i],display_rows()[i]
    local x=x_of(i)
    local turret=assert(s.create_entity{name="range-"..row.id.."-turret",position={x,baseline},force="player"})
    turret.destructible=false
    turret.minable_flag=false
    turret.orientation=0
    turret.energy=1.6e9
    lane.turret=turret
    lane.label=rendering.draw_text{text=i.."  "..row.label,surface=s,target={x,baseline+5.7},color=colors[i],
        scale=1,scale_with_zoom=true,alignment="center",font="default-semibold"}
end

local function set_layout(index)
    if not layouts[index] or index==(storage.layout or 1) then return end
    for _,lane in ipairs(storage.lanes) do if lane.phase~="ready" then return end end
    -- Older range saves drew the six ground labels without retaining their handles.
    if not storage.lanes[1].label then
        for _,obj in pairs(rendering.get_all_objects(script.mod_name)) do
            if obj.type=="text" and obj.surface==surface() then obj.destroy() end
        end
    end
    for i,lane in ipairs(storage.lanes) do
        restore(i)
        lane.turret.destroy()
        if lane.label and lane.label.valid then lane.label.destroy() end
        lane.impact=nil
        lane.shots=0
    end
    storage.layout=index
    local items={}
    for i,row in ipairs(display_rows()) do
        place_turret(i)
        items[i]=i.."  "..row.label
    end
    for _,p in pairs(game.connected_players) do
        if p.surface.name==surface_name then
            local selector=board(p).controls.lane
            local selected=selector.selected_index
            selector.items=items
            selector.selected_index=selected
        end
    end
    update_panels()
end

local function make_range()
    local s=game.create_surface(surface_name,{width=256,height=128,seed=71321,default_enable_all_autoplace_controls=false,
        autoplace_settings={entity={treat_missing_as_default=false,settings={}},
                            decorative={treat_missing_as_default=false,settings={}}}})
    s.always_day=false
    s.daytime=.5
    s.freeze_daytime=true
    s.min_brightness=.17
    s.request_to_generate_chunks({0,0},4)
    s.force_generate_chunk_requests()
    local tiles={}
    for x=-107,106 do for y=-46,38 do
        local floor="dirt-7"
        if (y>=18 and y<=30) or y>=35 then floor="refined-concrete" end
        if y>=-42 and y<34 and (x+102)%34==0 then floor="stone-path" end
        tiles[#tiles+1]={name=floor,position={x,y}}
    end end
    s.set_tiles(tiles,true,true,true)
    local sample_force=game.create_force("range-samples")
    sample_force.set_cease_fire("player",true)
    game.forces.player.set_cease_fire(sample_force,true)
    storage.lanes={}
    storage.floor_index=1
    for i,f in ipairs(families) do
        local x=x_of(i)
        for _,name in ipairs({"range-power-pole","range-power-supply"}) do
            assert(s.create_entity{name=name,position={x+3,baseline+2},force="player"})
        end
        storage.lanes[i]={phase="ready",targets={},hits={},shots=0}
        place_turret(i)
        restore(i)
    end
    game.forces.player.chart(s,{{-110,-50},{110,42}})
end

script.on_init(function()
    make_range()
    storage.started=game.tick
end)

script.on_event(defines.events.on_player_created,function(event)
    local p=game.get_player(event.player_index)
    view(p,nil)
    p.game_view_settings.show_surface_list=false
    p.game_view_settings.show_minimap=false
    p.game_view_settings.show_side_menu=false
    board(p)
    update_panels()
    helpers.write_file("night-range-ready.json",helpers.table_to_json({tick=event.tick,lanes=6,night=surface().daytime,
        shockwave="B",surface=p.surface.name,controls=p.gui.top.plasma_range.valid,
        fire_all_ready=p.gui.top.plasma_range.controls.all.enabled,asset_pack=script.active_mods["helios-plasma-effects"]}),false)
    if script.level.level_name=="night-range-review" and not storage.witness then
        storage.witness={start=event.tick,player=p.index}
    end
end)

script.on_event(defines.events.on_gui_selection_state_changed,function(event)
    local el=event.element
    if el.valid and el.name=="range_layout" and el.parent and el.parent.name=="floor_row"
        and el.parent.parent.name=="plasma_range" then
        set_layout(el.selected_index)
        update_panels()
        return
    end
    if el.valid and el.name=="range_floor" and el.parent and el.parent.name=="floor_row"
        and el.parent.parent.name=="plasma_range" then
        if not set_floor(el.selected_index) then update_panels() end
        return
    end
    if el.valid and el.name=="lane" and el.parent and el.parent.name=="controls" then
        view(game.get_player(event.player_index),el.selected_index)
        update_panels()
    end
end)

script.on_event(defines.events.on_gui_click,function(event)
    local el=event.element
    if not (el.valid and el.parent and el.parent.name=="controls" and el.parent.parent.name=="plasma_range") then return end
    local p=game.get_player(event.player_index)
    local i=el.parent.lane.selected_index
    if el.name=="fire" then fire(i,event.tick)
    elseif el.name=="all" then fire_all(event.tick)
    elseif el.name=="range_close_view" then view(p,i)
    elseif el.name=="range_impact_view" then view(p,i,true)
    elseif el.name=="overview" then view(p,nil)
    elseif el.name=="range_reset" then
        for j,l in ipairs(storage.lanes) do if l.phase=="ready" then restore(j) end end
    end
    update_panels()
end)

script.on_event(defines.events.on_script_trigger_effect,function(event)
    if event.surface_index~=surface().index then return end
    if script.test_arg=="range-acceptance" or script.test_arg=="scale-acceptance" then
        local key=event.effect_id:match("^esir%-plasma%-fx%-(.+)%-ground$")
        if key then
            storage.light_centers=storage.light_centers or {}
            local center=event.target_position or event.target_entity.position
            local lane=math.floor(center.x/34+4)
            storage.light_centers[lane]=center
        end
    end
    local index=hit_lane[event.effect_id]
    if index then
        local target=event.target_entity
        if not target or not target.valid then return end
        local lane=storage.lanes[math.floor(target.position.x/34+4)]
        if not lane then return end
        if target==lane.mark then return end
        if capture_mode then playback.on_script_trigger_effect(event) end
        for j,e in ipairs(lane.targets) do
            if target==e then
                lane.hits[j]=(lane.hits[j] or 0)+1
                if j<=2 and e.valid and e.commandable then
                    e.commandable.set_command{type=defines.command.go_to_location,
                        destination={e.position.x,e.position.y-2.4},distraction=defines.distraction.none,radius=.1}
                end
            end
        end
    elseif impact_lane[event.effect_id] then
        local lane=storage.lanes[impact_lane[event.effect_id]]
        lane.impact=event.tick
        lane.phase="cooling"
        lane.shots=lane.shots+1
        if not capture_mode then return end
        local pos=event.target_position or origin(impact_lane[event.effect_id])
        lane.ground=ground.start(surface(),families[impact_lane[event.effect_id]].key,{x=pos.x,y=pos.y},event.tick,lane.shots)
        storage.ground_active=(storage.ground_active or 0)+1
    end
end)

local function capture(player,name,position,zoom,gui,size)
    game.take_screenshot{player=player,surface=surface(),position=position,zoom=zoom,resolution=size or {1600,900},
        show_gui=gui==true,show_entity_info=false,hide_clouds=true,hide_fog=true,force_render=true,
        path="range-review/"..name..".png"}
end

local function capture_glass(player,phase)
    for i,f in ipairs(families) do
        capture(player,"handoff/"..f.key.."-"..phase,origin(i),1,false,{960,960})
    end
end

local function witness(tick)
    local w=storage.witness
    if not w or w.done then return end
    local p=game.get_player(w.player)
    local age=tick-w.start
    if age==20 then capture(p,"overview",{0,-5},.23,true);capture_glass(p,"ground") end
    if age==72 then
        if not fire_all(tick) then w.done=true;return end
        update_panels()
    end
    local lane=storage.lanes[1]
    if not lane.impact then
        if age>=72 and not w.flight and surface().count_entities_filtered{name="range-captive-sun-shot"}>0 then
            local shot=surface().find_entities_filtered{name="range-captive-sun-shot",limit=1}[1]
            if shot.position.y<baseline-20 then
                capture(p,"projectile",{x_of(1),2},.66,false)
                w.centers={}
                for i,f in ipairs(families) do
                    local projectile=surface().find_entities_filtered{name="range-"..f.key.."-shot",limit=1}[1]
                    if projectile then
                        local center={projectile.position.x,projectile.position.y-.45}
                        w.centers[i]=center
                        capture(p,"trails/"..f.key.."-flight",center,1.7,false,{600,600})
                    end
                end
                w.flight=true
            end
        end
        return
    end
    local t=tick-lane.impact
    if t==2 and w.centers then
        for i,f in ipairs(families) do
            if w.centers[i] then capture(p,"trails/"..f.key.."-after",w.centers[i],1.7,false,{600,600}) end
        end
    end
    if t==26 then capture(p,"six-impacts",{0,-12},.23,false) end
    if t==64 then capture(p,"target-hits",origin(1),.85,false) end
    if t==285 then capture(p,"glowing-scar",origin(1),.85,false) end
    if t>=479 and t<=483 then capture_glass(p,"tick-"..t) end
    if t==492 or t==522 then
        for i,f in ipairs(families) do
            surface().create_trivial_smoke{name="ei-plasma-"..f.key.."-wake"..(t==492 and "-color-only" or ""),
                position={x_of(i),9}}
        end
    end
    if t==496 or t==526 then
        for i,f in ipairs(families) do
            capture(p,"trails/"..f.key..(t==496 and "-color-only" or "-with-glow"),{x_of(i),9},2,false,{224,224})
        end
    end
    if t==510 then
        capture(p,"settled-scar",origin(1),.85,false)
    end
    if t==550 then
        for i=1,6 do restore(i) end
        update_panels()
        helpers.write_file("night-range-open.json",helpers.table_to_json({tick=tick,night=surface().daytime,flight=w.flight,
            fire_all_ready=p.gui.top.plasma_range.controls.all.enabled,
            trail_centers=w.centers,asset_pack=script.active_mods["helios-plasma-effects"],
            shots={storage.lanes[1].shots,storage.lanes[2].shots,storage.lanes[3].shots,
                   storage.lanes[4].shots,storage.lanes[5].shots,storage.lanes[6].shots}}),false)
        w.done=true
    end
end

local function check_range(tick)
    local t=tick-storage.started
    local s=surface()
    if t==2 then assert(fire(1,tick));assert(not fire(1,tick));assert(not fire_all(tick)) end
    local first=storage.lanes[1]
    if t<600 and s.count_entities_filtered{name="range-captive-sun-shot"}>0 then storage.flight_seen=true end
    if t==640 then
        assert(storage.flight_seen and first.shots==1 and first.phase=="ready","individual shot "..serpent.line({storage.flight_seen,first.shots,first.phase}))
        for i=2,6 do assert(storage.lanes[i].shots==0,"cross-lane fire") end
        assert(fire_all(tick))
    end
    if t<640 then return end
    for i,l in ipairs(storage.lanes) do
        if l.impact then
            local elapsed=tick-l.impact
            local scar="ei-plasma-"..families[i].key.."-scar"
            if not capture_mode and elapsed==64 then
                local key=families[i].key
                local center=assert(storage.light_centers[i],"missing ground contact in lane "..i)
                local flashes=s.count_entities_filtered{name="range-witness-"..key,position=center,radius=.8}
                assert(flashes==l.shots,"expected one native terrain light per impact in lane "..i)
                l.public_ground=true
            end
            if elapsed>=479 and elapsed<=483 then
                local hot=s.count_entities_filtered{name=scar.."-cooling",position=origin(i),radius=1}
                local cold=s.count_entities_filtered{name=scar.."-cold",position=origin(i),radius=1}
                assert(hot+cold==1 and (elapsed~=479 or hot==1) and (elapsed~=483 or cold==1),"scar handoff "..i.." at "..elapsed)
            end
        end
    end
    if t==1320 then
        local receipt={pack=script.active_mods["helios-plasma-effects"],night=s.daytime,
            frozen=s.freeze_daytime,flight=storage.flight_seen,lanes={}}
        assert(s.freeze_daytime and s.darkness>.5)
        for i,l in ipairs(storage.lanes) do
            assert(l.phase=="ready" and l.shots==(i==1 and 2 or 1),"shots "..i)
            assert(#l.hits==4,"targets "..i.." "..serpent.line(l.hits))
            for j=1,4 do
                assert(l.hits[j]==1 and l.targets[j].health<l.targets[j].max_health,"damage "..i.."/"..j)
            end
            local scar="ei-plasma-"..families[i].key.."-scar-cold"
            assert(s.count_entities_filtered{name=scar,position=origin(i),radius=1}==1)
            assert(l.impact==first.impact and (l.public_ground or (l.last_ground and l.last_ground.births==1152)),"soil volley "..i)
            receipt.lanes[i]={family=families[i].key,shots=l.shots,hits=l.hits,impact_tick=l.impact,
                public_ground=l.public_ground,births=l.last_ground and l.last_ground.births,cold=true}
            restore(i)
            assert(s.count_entities_filtered{name=scar,position=origin(i),radius=1}==0,"reset")
            assert(l.targets[1].health==l.targets[1].max_health,"heal")
        end
        helpers.write_file("plasma-range-test.json",helpers.table_to_json(receipt),false)
        script.finish_test(true)
    end
end

local function check_sizes(tick)
    local elapsed=tick-storage.started-2
    if elapsed<0 then return end
    local family=math.floor(elapsed/550)+1
    local age=elapsed%550
    local s=surface()
    if age==0 then
        if family>#families then
            set_layout(1)
            assert(storage.layout==1)
            helpers.write_file("plasma-size-test.json",helpers.table_to_json(storage.size_results),false)
            script.finish_test(true)
            return
        end
        storage.size_results=storage.size_results or {}
        set_layout(family+1)
        assert(storage.layout==family+1 and fire_all(tick))
        set_layout(1)
        assert(storage.layout==family+1,"busy layout changed")
    end
    for i,lane in ipairs(storage.lanes) do
        if lane.impact then
            local since=tick-lane.impact
            local fx=effects(i)
            if since==64 then
                local variant=fx.ground:match("^esir%-plasma%-fx%-(.+)%-ground$")
                local center=assert(storage.light_centers[i])
                assert(s.count_entities_filtered{name="range-witness-"..variant,position=center,radius=.8}==1)
                lane.size_light=true
            elseif since>=479 and since<=483 then
                local hot=s.count_entities_filtered{name=fx.scar.."-cooling",position=origin(i),radius=1}
                local cold=s.count_entities_filtered{name=fx.scar.."-cold",position=origin(i),radius=1}
                assert(hot+cold==1 and (since~=479 or hot==1) and (since~=483 or cold==1),"scar handoff "..fx.scar.." at "..since)
            end
        end
        if age==545 then
            assert(lane.shots==1 and lane.phase=="ready" and lane.size_light)
            for n=1,4 do assert(lane.hits[n]==1 and lane.targets[n].health<lane.targets[n].max_health) end
            local row=display_rows()[i]
            table.insert(storage.size_results,{family=row.key,lane=i,scale=row.scale,flight_scale=row.flight_scale})
            lane.size_light=nil
        end
    end
end

script.on_event(defines.events.on_tick,function(event)
    local tick=event.tick
    if (storage.ground_active or 0)>0 then
        local s=surface()
        for _,lane in ipairs(storage.lanes) do
            if lane.ground and not ground.update(s,lane.ground,tick) then
                lane.last_ground={counts=lane.ground.counts,births=lane.ground.births}
                lane.ground=nil
                storage.ground_active=storage.ground_active-1
            end
        end
    end
    if tick%6==0 then
        local changed=false
        for i,l in ipairs(storage.lanes) do
            if l.phase=="cooling" then
                if l.mark and l.mark.valid then l.mark.destroy() end
                if tick-l.impact>=483 then l.phase="ready";changed=true end
            elseif l.phase=="firing" and tick-l.armed>420 then
                if l.mark and l.mark.valid then l.mark.destroy() end
                l.phase="ready";changed=true
                game.print("Lane "..i.." timed out while aiming.")
            end
        end
        if changed or tick%60==0 then update_panels() end
    end
    if script.test_arg=="range-acceptance" then check_range(tick) end
    if script.test_arg=="scale-acceptance" then check_sizes(tick) end
    if storage.witness and not storage.witness.done then witness(tick) end
end)
