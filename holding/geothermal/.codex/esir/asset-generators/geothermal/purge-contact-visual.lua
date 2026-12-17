-- Private SE/NW endpoint registration witness. The production controller fires.
-- Mark true gameplay center (magenta), desired contact (cyan), engine anchor (yellow).
local config=require("__esir-qc-native-tests__.fixture-config")
local reanchor=config.parameters.foam_contact_reanchor
local scenes,frames,checks={},{},{}
local ages={120,144,168}
local contexts={{direction=6,name="SE"},{direction=14,name="NW"}}
local initialized,complete,start_tick
local function mark(surface,p,color)
    rendering.draw_line{surface=surface,color=color,width=1,from={p.x-.12,p.y},to={p.x+.12,p.y},draw_on_ground=false}
    rendering.draw_line{surface=surface,color=color,width=1,from={p.x,p.y-.12},to={p.x,p.y+.12},draw_on_ground=false}
end
local function observe(event)
    if event.effect_id=="esir-qc-purge-contact-start" then
        for _,scene in ipairs(scenes) do if scene.body==event.source_entity and not scene.launch then
            scene.launch={tick=event.tick,position=event.source_position}
        end end
    elseif event.effect_id=="esir-qc-purge-contact-landed" then
        local p=event.target_position
        for _,scene in ipairs(scenes) do
            local a=scene.anchor
            local error=math.sqrt((p.x-a.x)^2+(p.y-a.y)^2)
            if error<1 then scene.landings=scene.landings+1;scene.max_error=math.max(scene.max_error,error) end
        end
    end
end
local function capture(scene,tick,age,reference)
    local p=scene.target.position
    local path=string.format("geothermal-visual/contact-%s-%d-%03d.png",scene.heading,scene.variant,age)
    game.take_screenshot{player=game.players[1],surface=scene.body.surface,position=p,resolution={800,640},
        zoom=2.5,path=path,show_gui=false,show_entity_info=false,daytime=0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    frames[#frames+1]={path=path,kind="contact",heading=scene.heading,variant=scene.variant,tick=tick,age=age,
        source=scene.body.position,target=p,contact=scene.contact,anchor=scene.anchor,launch=scene.launch,
        damage=scene.damage,landings=scene.landings,max_error=scene.max_error,reference=reference or false,
        camera=p,resolution={800,640},zoom=2.5}
end
local function step(tick)
    local player=game.players[1]
    if not player or complete then return end
    if not initialized then
        player.set_controller{type=defines.controllers.god};player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-contact",{width=256,height=384,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},7);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        surface.destroy_decoratives{}
        for context,settings in ipairs(contexts) do for variant=1,5 do
            local position={x=(context-1.5)*80,y=(variant-3)*60}
            local tiles={}
            for x=position.x-22,position.x+22 do for y=position.y-22,position.y+22 do
                tiles[#tiles+1]={name="lab-dark-1",position={x,y}}
            end end
            surface.set_tiles(tiles)
            local body=assert(surface.create_entity{name="esir-qc-purge-contact-"..variant,
                position=position,direction=settings.direction,force="player"})
            local angle=settings.direction*math.pi/8
            local p=body.position
            local target=assert(surface.create_entity{name="ei-mantle-bloom-root",force="enemy",
                position={p.x+math.sin(angle)*10,p.y-math.cos(angle)*10},snap_to_grid=false})
            local t=target.position;local dx,dy=t.x-p.x,t.y-p.y;local distance=math.sqrt(dx*dx+dy*dy)
            local pullback=.75+(not reanchor and (variant==4 and .375 or variant==5 and .75 or 0) or 0)
            local scene={body=body,target=target,variant=variant,heading=settings.name,capture=1,damage=0,landings=0,max_error=0,
                contact={x=t.x-dx/distance*.75,y=t.y-dy/distance*.75},
                anchor={x=t.x-dx/distance*pullback,y=t.y-dy/distance*pullback}}
            scenes[#scenes+1]=scene
            mark(surface,t,{1,0,1,1});mark(surface,scene.contact,{0,1,1,1})
            if not reanchor and variant>=4 then mark(surface,scene.anchor,{1,1,0,1}) end
            capture(scene,tick,0,true)
        end end
        player.force.chart(surface,{{-128,-192},{128,192}})
        initialized=true;start_tick=tick;return
    end
    local finished=0
    for _,scene in ipairs(scenes) do
        assert(scene.body.valid and scene.target.valid)
        scene.damage=scene.damage+math.max(0,scene.target.max_health-scene.target.health)
        scene.target.health=scene.target.max_health
        scene.body.insert_fluid{name="ei-geothermal-sterilant",amount=100}
        if scene.launch and scene.capture<=#ages and tick-scene.launch.tick>=ages[scene.capture] then
            local age=ages[scene.capture];capture(scene,tick,age)
            checks[#checks+1]={name=scene.heading.."-"..scene.variant.."-age-"..age,passed=tick-scene.launch.tick==age}
            scene.capture=scene.capture+1
        end
        if scene.capture>#ages then finished=finished+1 end
    end
    assert(tick-start_tick<800,"Contact witness did not finish")
    if finished~=#scenes then return end
    for _,scene in ipairs(scenes) do
        checks[#checks+1]={name=scene.heading.."-"..scene.variant.."-native-damage",passed=scene.damage>0,detail=scene.damage}
        checks[#checks+1]={name=scene.heading.."-"..scene.variant.."-landings",passed=scene.landings>30 and scene.max_error<1/32,
            detail={count=scene.landings,error=scene.max_error,expected=scene.anchor}}
    end
    local passed=#frames==40
    for _,check in ipairs(checks) do passed=passed and check.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
        input_hash=config.input_hash,engine=script.active_mods.base,frames=frames,checks=checks,
        scope="Private contact registration and layer isolation; static comparison only"},false)
    complete=true
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
