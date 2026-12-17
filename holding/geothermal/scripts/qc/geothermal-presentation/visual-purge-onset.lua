-- Private first-link diagnostic. The shared runner owns events and completion.
-- Retain actual native launch positions and the measured lip independently.
local config=require("__esir-qc-native-tests__.fixture-config")
local nozzle=config.parameters.foam_nozzle_probe
local endpoint=config.parameters.foam_endpoint_probe
local methods=config.parameters.foam_endpoint_methods
local variant_count=(nozzle or endpoint) and 5 or 2
local scenes,frames,checks,launches={},{},{},{}
local impact_effect=require("lib/geothermal-config").ground_impact_effect
local start_tick,first_debit,done
local capture_index=1
local ages=endpoint and {24,32,40,48,64,96} or {0,1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,24,48,96}
local contexts={{direction=4,name="east"},nozzle and {direction=2,name="north_east"} or {direction=6,name="south_east"}}

local function observe(event)
    if methods and event.effect_id=="esir-qc-purge-endpoint-visual" and event.target_position then
        for _,scene in ipairs(scenes) do
            local t,p=scene.visual_target,event.target_position
            if t and (t[1]-p.x)^2+(t[2]-p.y)^2<1 then
                scene.visual_impacts=(scene.visual_impacts or 0)+1
                scene.max_visual_error=math.max(scene.max_visual_error or 0,math.sqrt((t[1]-p.x)^2+(t[2]-p.y)^2))
            end
        end
    end
    if endpoint and event.effect_id==impact_effect and event.target_position then
        for _,scene in ipairs(scenes) do
            local t,p=scene.target.position,event.target_position
            if (t.x-p.x)^2+(t.y-p.y)^2<1 then
                scene.impacts=(scene.impacts or 0)+1
                scene.max_impact_error=math.max(scene.max_impact_error or 0,math.sqrt((t.x-p.x)^2+(t.y-p.y)^2))
            end
        end
    end
    local entity=ei_lib.get_valid_entity(event.source_entity)
    if event.effect_id~="esir-qc-purge-onset-launch" then return end
    if entity and not launches[entity.unit_number] then
        assert(event.source_position,"Onset launch effect omitted its native source position")
        launches[entity.unit_number]={tick=event.tick,position=event.source_position}
    end
end

local function step(tick)
    local player=game.players[1]
    if not player or done then return end
    if not start_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-onset",{width=160,height=variant_count==5 and 320 or 160,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},4)
        surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for context,settings in ipairs(contexts) do for variant=1,variant_count do
            local position={(context-1.5)*64,(variant-(variant_count+1)/2)*(variant_count==5 and 48 or 64)}
            local tiles={}
            for x=position[1]-24,position[1]+24 do for y=position[2]-24,position[2]+24 do
                tiles[#tiles+1]={name=endpoint and "lab-dark-1" or "grass-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-onset-"..variant,
                position=position,direction=settings.direction,force="player",create_build_effect_smoke=false})
            local p,angle=body.position,settings.direction*math.pi/8
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+math.sin(angle)*9,p.y-math.cos(angle)*9},snap_to_grid=false})
            local tau=2*math.pi
            local yaw=math.floor((math.atan2(math.sin(angle)/math.sqrt(2),math.cos(angle))%tau)*64/tau+.5)%64*tau/64
            local center=config.parameters.muzzle.center[settings.name]
            local length=config.parameters.muzzle.length
            scenes[#scenes+1]={body=body,target=target,context=context,variant=variant,last_fluid=0,
                lip={p.x+center[1]+math.sin(yaw)*length,p.y+center[2]-math.cos(yaw)*length/math.sqrt(2)}}
            if endpoint then
                local t=target.position
                local near={t.x-math.sin(angle)*.75,t.y+math.cos(angle)*.75}
                for _,guide in ipairs({{position={t.x,t.y},color={1,0,1,1}},
                        {position=near,color={0,1,1,1}}}) do
                    local g=guide.position
                    rendering.draw_line{surface=surface,color=guide.color,width=1,
                        from={g[1]-.15,g[2]},to={g[1]+.15,g[2]},draw_on_ground=false}
                    rendering.draw_line{surface=surface,color=guide.color,width=1,
                        from={g[1],g[2]-.15},to={g[1],g[2]+.15},draw_on_ground=false}
                end
                scenes[#scenes].near=near
            end
        end end
        player.force.chart(surface,{{-80,-80},{80,80}})
        start_tick=tick
        return
    end
    for _,scene in ipairs(scenes) do
        assert(ei_lib.entity_check(scene.body) and ei_lib.entity_check(scene.target),"Onset fixture lost an entity")
        scene.target.health=scene.target.max_health
        local current=scene.body.get_fluid_count("ei-geothermal-sterilant")
        if current<scene.last_fluid then
            scene.first_debit=scene.first_debit or tick
            first_debit=first_debit or tick
            -- Private placement witness only. The isolated fixture measures real
            -- native fluid consumption before replenishing it. Network inflow
            -- prevents using this observation as a production firing controller.
            if methods and scene.variant>=4 then
                local launch=assert(launches[scene.body.unit_number],"Debit preceded native muzzle witness")
                local p,t=scene.body.position,scene.target.position
                local dx,dy=t.x-p.x,t.y-p.y
                local distance=math.sqrt(dx*dx+dy*dy)
                local offset=scene.variant==4 and .75 or 1.5
                scene.visual_target={t.x-dx/distance*offset,t.y-dy/distance*offset}
                assert(scene.body.surface.create_entity{name=scene.body.name.."-stream-visual",
                    position=launch.position,source_position=launch.position,
                    target_position=scene.visual_target,force=scene.body.force})
                scene.visual_launches=(scene.visual_launches or 0)+1
            end
        end
        scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        scene.last_fluid=scene.body.get_fluid_count("ei-geothermal-sterilant")
    end
    assert(first_debit or tick-start_tick<600,"Onset fixture did not begin firing")
    if not first_debit or tick-first_debit<ages[capture_index] then return end
    for _,scene in ipairs(scenes) do
        local launch=launches[scene.body.unit_number]
        if launch and not scene.guide then
            local p=launch.position
            scene.guide=rendering.draw_line{color={1,0,1,1},width=1,
                from={p.x-.12,p.y},to={p.x+.12,p.y},surface=scene.body.surface}
            rendering.draw_line{color={1,0,1,1},width=1,
                from={p.x,p.y-.12},to={p.x,p.y+.12},surface=scene.body.surface}
        end
        local p,t=scene.body.position,scene.target.position
        local path=string.format("geothermal-visual/onset-%d-%d-%03d.png",scene.context,scene.variant,ages[capture_index])
        game.take_screenshot{player=player,surface=scene.body.surface,position=endpoint and t or nozzle and scene.lip or {(p.x+t.x)/2,(p.y+t.y)/2},
            resolution={800,640},zoom=endpoint and 2.5 or nozzle and 3 or 1.25,path=path,show_gui=false,show_entity_info=false,
            daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
        frames[#frames+1]={path=path,kind="onset",context=scene.context,variant=scene.variant,
            tick=tick,debit_age=tick-first_debit,requested_debit_age=ages[capture_index],
            launch_age=launch and tick-launch.tick,first_debit_tick=scene.first_debit,launch=launch,lip=scene.lip,
            target={t.x,t.y},near_guide=scene.near,impacts=scene.impacts,max_impact_error=scene.max_impact_error,
            visual_target=scene.visual_target,visual_launches=scene.visual_launches,visual_impacts=scene.visual_impacts}
        checks[#checks+1]={name=path.."-matched-age",
            passed=scene.first_debit==first_debit and launch~=nil and tick-first_debit==ages[capture_index]}
    end
    capture_index=capture_index+1
    if capture_index<=#ages then return end
    for _,scene in ipairs(scenes) do
        local launch=launches[scene.body.unit_number]
        local p=launch and launch.position
        checks[#checks+1]={name="context-"..scene.context.."-variant-"..scene.variant.."-source-at-lip",
            passed=p~=nil and (p.x-scene.lip[1])^2+(p.y-scene.lip[2])^2<=(1/32)^2,
            actual=p,expected=scene.lip}
        if endpoint then
            checks[#checks+1]={name="context-"..scene.context.."-variant-"..scene.variant.."-native-target-unchanged",
                passed=(scene.impacts or 0)>0 and scene.max_impact_error<=1/32,
                impacts=scene.impacts,max_impact_error=scene.max_impact_error}
        end
        if methods and scene.variant>=4 then
            checks[#checks+1]={name="context-"..scene.context.."-variant-"..scene.variant.."-cosmetic-offset",
                passed=(scene.visual_launches or 0)>=20 and (scene.visual_impacts or 0)>4 and scene.max_visual_error<=1/32,
                target=scene.visual_target,launches=scene.visual_launches,impacts=scene.visual_impacts,
                max_error=scene.max_visual_error}
        end
    end
    local passed=#frames==#contexts*variant_count*#ages
    for _,check in ipairs(checks) do passed=passed and check.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
        input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
        scope=methods and "Private placement witness: native fade duration2, duration2/end-alpha0, measured-fluid-debit cosmetic stream offsets0.75/1.5; E/SE; magenta gameplay target and cyan0.75tile nearer; production firing controller NOT implemented"
            or endpoint and "Native target fade comparison; baseline versus end-alpha0 at thresholds0.9/0.75/0.5/0.25; E/SE; magenta true target and cyan0.75tile toward turret; gameplay endpoints unchanged"
            or nozzle and "Complete spray versus particle-start-scale0.05/0 and spine-scale0.5/0.375 factors; east/NE aperture crops; native source compared to measured lip"
            or "Authored packet-free spine and same-size UV witness; debit-observation ages0..15/24/48/96; actual launch ages recorded separately; magenta native source cross"},false)
    done=true
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
