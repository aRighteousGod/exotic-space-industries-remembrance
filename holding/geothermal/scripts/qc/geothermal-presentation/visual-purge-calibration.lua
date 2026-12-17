-- Six private variants isolate the spine/particle alpha footprints and sprite
-- origins. Expected lip markers come from the measured model, not the variant.
local config=require("__esir-qc-native-tests__.fixture-config")
local composition=config.parameters.foam_composition_probe
local structure=config.parameters.foam_structure_probe
local detail=config.parameters.foam_detail_probe
local origin=config.parameters.muzzle_origin_probe
local labels={"baseline","spine-only","particle-only","spine-width-1","spine-width-2","spine-atlas-2x"}
local scenes,frames,checks={},{},{}
local observed_heads={}
local origin_events,origin_seen={},{}
local function observe(event)
    if not origin or #origin_events>=1024
        or (event.effect_id~="esir-qc-purge-launch" and event.effect_id~="esir-qc-purge-created") then return end
    local function entity(value)
        if not value or not value.valid then return nil end
        return {name=value.name,unit_number=value.unit_number,position=value.position,orientation=value.orientation}
    end
    local row={effect_id=event.effect_id,tick=event.tick,source_position=event.source_position,
        target_position=event.target_position,source=entity(event.source_entity),target=entity(event.target_entity),cause=entity(event.cause_entity)}
    local owner=row.cause or row.source or row.target
    local key=event.effect_id..":"..(owner and owner.unit_number or helpers.table_to_json(event.source_position or event.target_position or {}))
    if not origin_seen[key] then origin_events[#origin_events+1]=row;origin_seen[key]=true end
end
local index,next_tick,guide,done=1,nil,nil,false
local facings={"north","north_east","east","south_east","south","south_west","west","north_west"}
local function step(tick)
    local player=game.players[1]
    if not player or done then return end
    if not next_tick then
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-calibration",{width=320,height=origin and 768 or 256,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},origin and 12 or 6);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for variant=1,detail and 2 or 6 do for sample=0,origin and variant==6 and 63 or detail and 1 or 7 do
          local angle=sample*math.pi/4
          if origin and variant==6 then
              local yaw=sample*2*math.pi/64
              -- Invert native projection to visit every authored head once.
              angle=math.atan2(math.sin(yaw)*math.sqrt(2),math.cos(yaw))%(2*math.pi)
          end
          local facing=origin and variant==6 and math.floor(angle*8/(2*math.pi)+.5)%8 or sample
          for distance_index,distance in ipairs(detail and {6,12} or {9}) do
            local position=detail and {(facing-.5)*32,((variant-1)*2+distance_index-2.5)*32}
                or {(facing-3.5)*32,(variant-3.5)*32};local tiles={}
            if origin then
                position=variant==6 and {(sample%8-3.5)*32,math.floor(sample/8)*32}
                    or {(facing-3.5)*32,(variant-3.5)*32-160}
            end
            for x=position[1]-14,position[1]+14 do for y=position[2]-14,position[2]+14 do
                tiles[#tiles+1]={name="grass-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-calibration-"..variant..(origin and "-"..facing or ""),
                position=position,direction=facing*2,force="player"})
            local p=body.position
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+math.sin(angle)*distance,p.y-math.cos(angle)*distance},snap_to_grid=false})
            local center=config.parameters.muzzle.center[facings[facing+1]]
            local length=config.parameters.muzzle.length
            -- apply_projection selects a projected, quantized head sprite.
            -- The guide follows that visible pose, not the unprojected aim.
            local tau,count=2*math.pi,64
            local projected=math.atan2(math.sin(angle)/math.sqrt(2),math.cos(angle))%tau
            local frame=math.floor(projected*count/tau+.5)%count
            local yaw=frame*tau/count
            scenes[#scenes+1]={body=body,target=target,variant=variant,facing=facing,sample=sample,head_frame=frame,distance=distance,
                lip={p.x+center[1]+math.sin(yaw)*length,p.y+center[2]-math.cos(yaw)*length/math.sqrt(2)}}
          end
        end end
        player.force.chart(surface,{{-160,origin and -384 or -128},{160,origin and 384 or 128}})
        next_tick=tick+240;return
    end
    for _,scene in ipairs(scenes) do
        scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        scene.damage=(scene.damage or 0)+scene.target.max_health-scene.target.health
        scene.target.health=scene.target.max_health
    end
    if tick<next_tick then return end
    if guide then guide.destroy();guide=nil end
    local scene=scenes[math.floor((index-1)/2)+1]
    if not scene then
        local passed=#frames==(origin and 208 or detail and 16 or 96)
        if origin then
            local covered=true
            for frame=0,63 do covered=covered and observed_heads[frame]==true end
            checks[#checks+1]={name="origin-all64-observed-heads",passed=covered}
            local launches={}
            for _,event in ipairs(origin_events) do
                if event.effect_id=="esir-qc-purge-launch" and event.source then
                    launches[event.source.unit_number]=event
                end
            end
            for _,item in ipairs(scenes) do if item.variant==6 then
                local event=launches[item.body.unit_number]
                local position=event and event.source_position
                local dx=position and position.x-item.lip[1]
                local dy=position and position.y-item.lip[2]
                checks[#checks+1]={name="origin-native-source-head-"..item.sample,
                    passed=position~=nil and dx*dx+dy*dy<=(1/32)^2,
                    detail={expected=item.lip,actual=position,delta=position and {dx,dy},
                        allowed_tiles=1/32,event_orientation=event and event.source.orientation}}
            end end
        end
        for _,check in ipairs(checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,origin_events=origin_events,
            scope=origin and "Private raw/quantized table comparison; all64 authored head centers and common-height foam"
                or detail and "Small near/far spine plus converted detail versus spine only; captures are not phase synchronized"
                or structure and "Private stream structure and width comparison; transport unchanged"
                or composition and "Private spine/packet compositing comparison; behavior unchanged"
                or "Private sprite-origin isolation; projected model muzzle retained"},false)
        done=true;return
    end
    local debug=index%2==0;local body=scene.body;local p=body.position
    local orientation=body.orientation*2*math.pi
    local observed=math.floor((math.atan2(math.sin(orientation)/math.sqrt(2),math.cos(orientation))%(2*math.pi))
        *64/(2*math.pi)+.5)%64
    if origin and scene.variant==6 then
        observed_heads[observed]=true
        checks[#checks+1]={name="origin-head-"..scene.sample.."-observed-"..tostring(debug),
            passed=observed==scene.head_frame,expected=scene.head_frame,actual=observed}
    end
    if debug then guide=rendering.draw_circle{color={r=1,g=.05,b=.1,a=1},radius=1/32,width=1,
        target=scene.lip,surface=body.surface,draw_on_ground=false} end
    local path="geothermal-visual/calibration-"..scene.variant.."-"..scene.sample
        ..(detail and "-range-"..scene.distance or "")..(debug and "-guide" or "-clean")..".png"
    local target=scene.target.position
    local wide=(composition or structure or origin and scene.variant==5) and not debug
    local center=wide and {(p.x+target.x)/2,(p.y+target.y)/2} or {p.x,p.y-.5}
    game.take_screenshot{player=player,surface=body.surface,position=center,resolution={640,640},
        zoom=wide and 1 or 2,path=path,show_gui=false,show_entity_info=false,daytime=0,anti_alias=true,force_render=true,
        hide_clouds=true,hide_fog=true}
    checks[#checks+1]={name=path.."-firing",passed=body.shooting_target==scene.target and scene.damage>0}
    frames[#frames+1]={path=path,variant=scene.variant,facing=scene.facing,sample=scene.sample,head_frame=scene.head_frame,
        observed_head_frame=observed,lip=scene.lip,distance=scene.distance,body_position=p,unit_number=body.unit_number,
        orientation=body.orientation,tick=tick,damage=scene.damage,composition_probe=composition or false,
        structure_probe=structure or false,structure_variant=structure and labels[scene.variant] or nil,
        origin_variant=origin and ({"scalar","raw-full-table","quantized-full-table","raw-common-height",
            "registrar-authored","registrar-all64"})[scene.variant] or nil}
    index=index+1;next_tick=tick+1
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
