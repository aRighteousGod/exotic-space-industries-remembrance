local keys=require("keys")
local probe="helios-event-witness"
local mode=require("mode")
local optics=mode:sub(1,6)=="optics"
local candidate=require("candidate")
local origin,surfaces
local function floor(s,mixed,phase)
    local types={"dirt-7","refined-concrete","sand-1","water","stone-path","lab-dark-1"}
    local tiles={}
    for y=-32,32 do for x=-48,48 do
        local n=(math.floor(x/3)+math.floor(y/4)+phase)%#types+1
        tiles[#tiles+1]={name=mixed and types[n] or "dirt-7",position={x,y}}
    end end
    s.set_tiles(tiles,false,false,false)
end
local function shoot(s,overlap,engine)
    for i,k in ipairs(keys) do
        local center=overlap and {-.375,1.625} or {((i-1)%3-1)*30,(math.floor((i-1)/3)-.5)*30}
        if mode=="optics-fractional" then
            center[1],center[2]=center[1]+.375,center[2]-.625
            s.create_entity{name="study-"..k,position=center,snap_to_grid=false}
        else
            s.create_entity{name=(engine and "engine-study-" or "study-")..k,position=center}
        end
    end
end
local function new_surface(i)
    local s=game.create_surface("HELIOS study "..i,{seed=314159,width=160,height=128,default_enable_all_autoplace_controls=false,
        autoplace_settings={entity={treat_missing_as_default=false,settings={}},decorative={treat_missing_as_default=false,settings={}}}})
    s.request_to_generate_chunks({0,0},3);s.force_generate_chunk_requests()
    floor(s,i==2,0);s.daytime=.5;s.freeze_daytime=true
    return s
end
script.on_init(function() if optics then new_surface(1) end end)
script.on_event(defines.events.on_tick,function(e)
    local p=game.get_player(1)
    if optics and not p then return end
    if not origin then
        origin=e.tick+12
        surfaces={}
        for i=1,optics and 1 or 2 do
            surfaces[i]=game.surfaces["HELIOS study "..i] or new_surface(i)
        end
        if optics then p.set_controller{type=defines.controllers.spectator};p.teleport({0,0},surfaces[1])
        else remote.call(probe,"trace") end
    end
    local age=e.tick-origin
    local full=optics and age>=180
    local frame=full and age-180 or age
    if age==0 or optics and age==180 then
        if optics then remote.call(probe,"light_only",not full) end
        shoot(surfaces[1],false,mode=="optics-engine")
        if not optics then shoot(surfaces[2],true) end
    elseif not optics and age==9 then shoot(surfaces[2],true,true)
    elseif mode=="terrain-edit" and age==46 then floor(surfaces[2],true,1) end
    if optics and (not full and frame>=-1 and frame<=138 or full and frame>=0 and frame<=136 and frame%4==0) then
        local phase=full and "full" or "light"
        game.take_screenshot{player=p,surface=surfaces[1],position={0,0},resolution={900,600},zoom=.3125,
            show_gui=false,show_entity_info=false,anti_alias=false,hide_clouds=true,hide_fog=true,force_render=true,
            path=("study/%s/%03d.png"):format(phase,frame+1)}
        game.set_wait_for_screenshots_to_finish()
    end
    if not optics and age>=0 then
        local s=remote.call(probe,"state")
        if candidate then assert(not s.ticking,"unexpected on_tick subscription") end
        if age==115 then storage.peak=s end
        if age==149 then
            remote.call(probe,"flush")
            helpers.write_file("study/done.json",helpers.table_to_json({peak=storage.peak,idle=s}),false)
            script.finish_test(true)
        end
    elseif optics and age==319 then helpers.write_file("study/done.json","{}",false) end
end)
