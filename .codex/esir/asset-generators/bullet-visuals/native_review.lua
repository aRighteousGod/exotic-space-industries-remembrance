-- Private graphical review only: actual turret fire, eight bearings, day/night.
local support=require("support")
local families=require("bullet-families")
local checks={}
local function check(name,passed,detail)
    checks[#checks+1]={name=name,passed=not not passed,detail=detail and tostring(detail)}
    assert(passed,name)
end
local function setup(tick)
    local surface=game.create_surface("bullet-visual-review",{width=256,height=256,autoplace_controls={},autoplace_settings={entity={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({0,0},4);surface.force_generate_chunk_requests()
    for _,e in pairs(surface.find_entities()) do e.destroy() end
    local tiles={};for x=-60,60 do for y=-66,66 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles);surface.freeze_daytime=true
    local s={surface=surface,start=tick,lanes={},captures={}}
    for i,f in ipairs(families) do
        local x=((i-1)%3-1)*32;local y=(math.floor((i-1)/3)-1.5)*32
        local target=surface.create_entity{name="esir-bullet-qc-target",position={x+10,y},force="enemy"}
        local gun=surface.create_entity{name="gun-turret",position={x,y},force="player"}
        gun.shooting_target=target
        gun.get_inventory(defines.inventory.turret_ammo).insert{name=f.ammo,count=100}
        local label=f.key
        if support.config.parameters.alignment then label=label.." height "..((i-1)%3-1).." correct "..tostring(i>6) end
        rendering.draw_text{text=label,surface=surface,target={x,y-13},alignment="center",color={1,1,1},scale=0.9}
        s.lanes[i]={x=x,y=y,target=target,gun=gun,key=f.key,ammo=f.ammo}
    end
    local player=game.get_player(1)
    if player then player.set_controller{type=defines.controllers.spectator};player.teleport({0,0},surface);player.zoom=.4 end
    storage.bullet_review=s
    return s
end
local function poll(tick)
    local s=storage.bullet_review or setup(tick)
    if support.phase()~="candidate" then
        check("review-checkpoint-persisted",s.complete)
        check("all-bearings-day-night-captured",#s.captures==#families*16*8+16)
        return {complete=true,checks=checks,metrics={captures=#s.captures}}
    end
    -- Headless candidate establishes scene validity. Only the explicit graphical
    -- checkpoint performs screenshots; the host must verify the files afterward.
    if not support.config.checkpoint then
        check("native-review-scene",#s.lanes==#families)
        return {complete=true,checks=checks}
    end
    local elapsed=tick-s.start
    local phase=math.floor(elapsed/60)
    if phase>=16 then
        if elapsed<1020 then return {complete=false} end -- allow queued PNG writes
        s.complete=true
        helpers.write_file("bullet-review-manifest.json",helpers.table_to_json{run_id=support.config.run_id,
            input_hash=support.config.input_hash,engine_version=script.active_mods.base,
            fidelity=support.config.parameters.fidelity,ballistic=support.config.parameters.ballistic,
            frames=s.captures},false)
        check("capture-requests-complete",#s.captures==#families*16*8+16)
        return {complete=true,checks=checks,metrics={captures=#s.captures}}
    end
    local step=elapsed%60;local angle=(phase%8)*math.pi/4
    local day=phase<8;local time=day and 0 or 0.5
    s.surface.daytime=time
    if step==20 then
        s.surface.destroy_decoratives{}
        for _,e in pairs(s.surface.find_entities_filtered{type={"tree","simple-entity","resource","cliff","plant"}}) do e.destroy() end
    end
    if step==0 then for _,lane in ipairs(s.lanes) do
        lane.target.teleport({lane.x+10*math.cos(angle),lane.y+10*math.sin(angle)})
        lane.gun.shooting_target=lane.target
        lane.gun.get_inventory(defines.inventory.turret_ammo).insert{name=lane.ammo,count=100}
    end end
    if step>=40 and step<=54 and step%2==0 then
        for _,lane in ipairs(s.lanes) do
            local name=string.format("bullet-review/%s-%s-%02d-%02d.png",lane.key,day and "day" or "night",phase%8,(step-40)/2)
            game.take_screenshot{surface=s.surface,position={lane.x+5*math.cos(angle),lane.y+5*math.sin(angle)},
                resolution={640,480},zoom=1,daytime=time,show_gui=false,show_entity_info=false,
                hide_clouds=true,hide_fog=true,force_render=true,path=name}
            s.captures[#s.captures+1]={path=name,family=lane.key,bearing=phase%8,day=day,frame=(step-40)/2,tick=tick,zoom=1}
        end
    elseif step==56 then
        local name=string.format("bullet-review/overview-%02d.png",phase)
        game.take_screenshot{surface=s.surface,position={0,0},resolution={1600,1600},zoom=.35,daytime=time,
            show_gui=false,show_entity_info=false,hide_clouds=true,hide_fog=true,force_render=true,path=name}
        s.captures[#s.captures+1]={path=name,overview=true,bearing=phase%8,day=day,tick=tick,zoom=.35}
    end
    return {complete=false}
end
return {poll=poll}
