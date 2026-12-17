-- Private full-motion review: all eight ground bearings, four scenes per camera.
-- Native turret targeting, delivery and clearing remain authoritative; fixture
-- supply/healing keeps the comparison repeatable without production state.
local config=require("__esir-qc-native-tests__.fixture-config")
local scenes,frames,checks={},{},{}
local sample,next_tick,start_tick,complete=0,nil,nil,false
local firing=false
local headings={"N","NE","E","SE","S","SW","W","NW"}
local facings={"north","north_east","east","south_east","south","south_west","west","north_west"}
local balance=require("lib/geothermal-config")
local impact_ticks={}
local effect_counts={ground=0,cosmetic=0,initial=0,sustained=0}
local visual_errors={}

local function lip(scene)
    local body=scene.body
    local p=body.position
    local angle=body.orientation*math.pi*2
    local yaw=math.floor((math.atan2(math.sin(angle)/math.sqrt(2),math.cos(angle))%(2*math.pi))*64/(2*math.pi)+.5)%64*math.pi*2/64
    local center=config.parameters.muzzle.center[facings[scene.heading+1]]
    local length=config.parameters.muzzle.length
    return {x=p.x+center[1]+math.sin(yaw)*length,y=p.y+center[2]-math.cos(yaw)*length/math.sqrt(2)}
end

---@param event EventData.on_script_trigger_effect
local function observe(event)
    local visual_created=event.effect_id=="esir-qc-purge-visual-created"
    local visual_landed=event.effect_id=="esir-qc-purge-visual-landed"
    if (visual_created or visual_landed) and not complete then
        local stream=ei_lib.get_valid_entity(event.source_entity)
        local position=visual_landed and event.target_position or stream and stream.position
        if not position then visual_errors[#visual_errors+1]="missing position";return end
        local best,error
        for _,scene in ipairs(scenes) do
            local source=lip(scene);local p,t=scene.body.position,scene.target.position
            local dx,dy=t.x-p.x,t.y-p.y;local distance=math.sqrt(dx*dx+dy*dy)
            -- LuaSurface-created streams initially expose their snapped entity
            -- position, not source or midpoint. Use it only to identify a scene.
            -- The actual landing callback is the authoritative endpoint witness.
            local x=visual_landed and t.x-dx/distance*.75 or source.x
            local y=visual_landed and t.y-dy/distance*.75 or source.y
            local delta=math.sqrt((x-position.x)^2+(y-position.y)^2)
            if not error or delta<error then best,error=scene,delta end
        end
        if not best or error>(visual_landed and 1/32 or 1) then
            visual_errors[#visual_errors+1]={tick=event.tick,error=error,landing=visual_landed};return end
        if visual_landed then
            best.visual_impacts=(best.visual_impacts or 0)+1
            best.visual_max_error=math.max(best.visual_max_error or 0,error)
        else
            best.visual_count=(best.visual_count or 0)+1
            best.last_visual=event.tick
        end
        return
    end
    local role=event.effect_id==balance.ground_impact_effect and "ground"
        or event.effect_id=="esir-qc-purge-continuity-initial" and "initial"
        or event.effect_id=="esir-qc-purge-continuity-sustained" and "sustained"
    if not role or complete then return end
    effect_counts[role]=effect_counts[role]+1
    local kind=role=="ground" and "ground" or "cosmetic"
    if kind=="cosmetic" then effect_counts.cosmetic=effect_counts.cosmetic+1 end
    local row=impact_ticks[event.tick] or {ground=0,cosmetic=0}
    row[kind]=row[kind]+1;impact_ticks[event.tick]=row
end

local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail}
end

---@param tick MapTick
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not start_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        player.game_view_settings.show_entity_info=false
        local surface=game.create_surface("geothermal-purge-directions",{width=384,height=384,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,64},7);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for group=0,1 do
            local tiles={}
            for x=-42,42 do for y=group*128-42,group*128+42 do
                -- A native neutral floor keeps the directional motion legible
                -- and the full eight-bearing review compact. Grass appearance
                -- remains covered by the separately retained orientation probe.
                tiles[#tiles+1]={name="lab-dark-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            for cell=0,3 do
                local heading=cell*2+group
                local yaw=heading*math.pi/4
                local midpoint={x=(cell%2==0 and -1 or 1)*800/(64*.65),
                    y=group*128+(cell<2 and -1 or 1)*800/(64*.65)}
                local body=assert(surface.create_entity{name="ei-geothermal-purge-turret",force=player.force,
                    position={midpoint.x-math.sin(yaw)*5,midpoint.y+math.cos(yaw)*5},direction=heading*2})
                local p=body.position
                local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                    position={p.x+math.sin(yaw)*10,p.y-math.cos(yaw)*10},snap_to_grid=false})
                scenes[#scenes+1]={group=group,heading=heading,body=body,target=target,damage=0}
                rendering.draw_text{text="Target "..headings[heading+1],surface=surface,
                    target={midpoint.x-15,midpoint.y-17},color={1,1,1},scale=1.7,
                    alignment="left",scale_with_zoom=true}
            end
        end
        player.force.chart(surface,{{-64,-64},{64,192}})
        start_tick=tick;next_tick=tick+60;return
    end
    for _,scene in ipairs(scenes) do
        assert(ei_lib.entity_check(scene.body) and ei_lib.entity_check(scene.target),"Lost directional review entity")
        local damage=math.max(0,scene.target.max_health-scene.target.health)
        if damage>0 then
            -- These are first damage-observation ticks, potentially one tick
            -- after arrival; do not relabel them as creation-event timestamps.
            scene.last_damage=tick
            if sample<120 then scene.first_impact=scene.first_impact or tick
            elseif sample>=168 then scene.restart_impact=scene.restart_impact or tick end
        end
        scene.damage=scene.damage+damage;scene.target.health=scene.target.max_health
        if firing then scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100} end
    end
    if tick<next_tick then return end
    if sample==0 or sample==168 then firing=true end
    if sample==120 or sample==216 then firing=false end
    local phase=sample<48 and "startup" or sample<120 and "sustained" or sample<168 and "starvation-tail"
        or sample<216 and "restart" or "final-tail"
    for _,scene in ipairs(scenes) do
        local body=scene.body
        if firing then body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        else for index=1,body.fluids_count do body.remove_fluid(index,10000) end end
        local label="heading-"..scene.heading
        if sample==119 then
            check(label.."-sustained",scene.first_impact and tick-scene.first_impact>=180
                and scene.last_damage and tick-scene.last_damage<=6 and body.shooting_target==scene.target,
                {first_impact=scene.first_impact,last_damage=scene.last_damage,tick=tick})
            if prototypes.mod_data["foam-library-profile-"..body.name] then
                check(label.."-visual-sustained",scene.last_visual and tick-scene.last_visual<=4,
                    {last_visual=scene.last_visual,count=scene.visual_count})
            end
        elseif sample==167 or sample==263 then
            check(label.."-quiet-tail-"..sample,scene.last_damage and tick-scene.last_damage>=30,
                {last_damage=scene.last_damage,tick=tick})
            check(label.."-empty-buffer-"..sample,body.get_fluid_count("ei-geothermal-sterilant")==0)
            if prototypes.mod_data["foam-library-profile-"..body.name] then
                check(label.."-visual-tail-cleared-"..sample,scene.last_visual and tick-scene.last_visual>=30,
                    {last_visual=scene.last_visual,tick=tick})
            end
        elseif sample==215 then
            check(label.."-restart",scene.first_impact and scene.restart_impact and scene.restart_impact>scene.first_impact
                and body.shooting_target==scene.target,{restart=scene.restart_impact,tick=tick})
            if prototypes.mod_data["foam-library-profile-"..body.name] then
                check(label.."-visual-restart",scene.last_visual and tick-scene.last_visual<=4,
                    {last_visual=scene.last_visual,count=scene.visual_count})
            end
        end
    end
    for group=0,1 do
        local kind=group==0 and "foam-directions-cardinal" or "foam-directions-diagonal"
        local path=string.format("geothermal-visual/%s-%03d.png",kind,sample)
        game.take_screenshot{player=player,surface=scenes[1].body.surface,position={0,group*128},
            resolution={1600,1600},zoom=.65,path=path,show_gui=false,show_entity_info=false,
            daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
        local observations={}
        for _,scene in ipairs(scenes) do if scene.group==group then
            observations[#observations+1]={heading=scene.heading,source=scene.body.position,target=scene.target.position,
                first_impact=scene.first_impact,restart_impact=scene.restart_impact,last_damage=scene.last_damage,
                damage=scene.damage,fluid=scene.body.get_fluid_count("ei-geothermal-sterilant"),
                visual_count=scene.visual_count,last_visual=scene.last_visual,
                visual_impacts=scene.visual_impacts,visual_max_error=scene.visual_max_error}
        end end
        frames[#frames+1]={path=path,kind=kind,sample=sample,tick=tick,phase=phase,scenes=observations,
            resolution={1600,1600},zoom=.65,camera={0,group*128},tile="lab-dark-1",
            impact_timing="first damage-observation tick; may follow creation by one tick"}
    end
    if sample==24 or sample==96 or sample==192 then
        for _,scene in ipairs(scenes) do
            local nozzle=lip(scene)
            local path=string.format("geothermal-visual/nozzle-%s-%03d.png",headings[scene.heading+1],sample)
            game.take_screenshot{player=player,surface=scene.body.surface,position=nozzle,
                resolution={800,640},zoom=3,path=path,show_gui=false,show_entity_info=false,
                daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
            frames[#frames+1]={path=path,kind="nozzle-detail",heading=scene.heading,sample=sample,
                phase=phase,tick=tick,camera=nozzle,resolution={800,640},zoom=3}
        end
    end
    if sample==263 then
        local mismatches={}
        for tick,row in pairs(impact_ticks) do
            if row.ground~=row.cosmetic then mismatches[#mismatches+1]={tick=tick,ground=row.ground,cosmetic=row.cosmetic} end
        end
        check("every-landed-particle-has-one-cosmetic-burst",effect_counts.ground>0
            and effect_counts.ground==effect_counts.cosmetic,effect_counts)
        check("no-ticks-with-missing-impact-bursts",#mismatches==0,mismatches)
        check("visual-pullback-native-landings-have-no-position-errors",#visual_errors==0,visual_errors)
        for _,scene in ipairs(scenes) do
            if prototypes.mod_data["foam-library-profile-"..scene.body.name] then
                check("heading-"..scene.heading.."-native-visual-landings",(scene.visual_impacts or 0)>100,
                    {count=scene.visual_impacts,max_error=scene.visual_max_error})
            end
        end
        local passed=#frames==552
        for _,row in ipairs(checks) do passed=passed and row.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,effect_counts=effect_counts,
            scope="Eight-bearing native motion review: startup, sustained fire, starvation, restart, clearing; requires actual playback review"},false)
        complete=true;return
    end
    next_tick=tick+((sample<48 or sample>=168 and sample<216) and 2 or 3)
    sample=sample+1
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
