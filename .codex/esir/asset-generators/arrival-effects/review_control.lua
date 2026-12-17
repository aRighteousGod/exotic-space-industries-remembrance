-- Disposable graphical fixture; the production main mod owns all arrival updates.
local config=require("review-config")
local names={"witness-engine","palimpsest","black-suture"}
local duration=config.duration or 288
local capture_frames=config.capture_frames or duration
local contexts={
    {name="grass-day",tile="grass-1",daytime=0},
    {name="sand-day",tile="sand-1",daytime=0},
    {name="factory-day",tile="refined-concrete",daytime=0,clutter=true},
    {name="factory-night",tile="refined-concrete",daytime=.5,clutter=true},
}
if config.walkout then
    contexts[#contexts+1]={name="factory-walkout",tile="refined-concrete",daytime=0,clutter=true,walkout=true}
end
if config.focus then
    contexts[#contexts+1]={name="factory-night-walkout",tile="refined-concrete",daytime=.5,clutter=true,walkout=true}
end
local phases={[0]=true,[18]=true,[35]=true,[36]=true,[60]=true,[89]=true,[90]=true,
    [132]=true,[167]=true,[168]=true,[198]=true,[227]=true,[228]=true,[254]=true,[255]=true,[256]=true,[270]=true,[287]=true,[288]=true}
local clock_frames={[0]=true,[1]=true,[2]=true,[35]=true,[36]=true,[89]=true,[90]=true,[120]=true,
    [143]=true,[144]=true,[145]=true,[167]=true,[168]=true,[227]=true,[228]=true,[254]=true,[255]=true,[256]=true,[287]=true}
if duration>288 then
    for _,n in ipairs{192,241,252,288,304,duration-1} do
        phases[n]=true
        clock_frames[n]=true
    end
    phases[duration]=true
end
local function call(name,...) return remote.call("esir-arrival-review",name,...) end
local function initialize()
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true)
        remote.call("freeplay","set_disable_crashsite",true)
    end
end
script.on_init(initialize)
script.on_configuration_changed(initialize)

local function prepare(root,tick)
    local context=contexts[root.context]
    call("clear")
    local surface=game.create_surface("arrival-review-"..root.context.."-"..tick,{width=128,height=96,seed=17961,
        autoplace_controls={},autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
    surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
    surface.destroy_decoratives{area={{-40,-30},{40,30}}}
    local tiles={};for x=-40,40 do for y=-30,30 do tiles[#tiles+1]={name=context.tile,position={x,y}} end end
    surface.set_tiles(tiles);surface.daytime=context.daytime;surface.freeze_daytime=true
    if context.clutter then
        local extent=config.spacing==24 and 35 or 19
        for x=-extent,extent,2 do
            surface.create_entity{name="pipe",position={x,3},force="player"}
            surface.create_entity{name="transport-belt",position={x,-4},force="player",direction=defines.direction.east}
        end
        local machines=config.spacing==24 and {-28,-16,-4,8,20,32} or {-16,-4,8,16}
        for _,x in ipairs(machines) do surface.create_entity{name="assembling-machine-2",position={x,-6},force="player"} end
        if config.focus then
            -- Cross the shoal with the assembler roof, keeping the walkout lane open.
            assert(surface.create_entity{name="assembling-machine-2",
                position={(config.focus-2)*config.spacing+2.5,-2.5},force="player",create_build_effect_smoke=false})
        end
    end
    for _,player in pairs(game.connected_players) do
        player.teleport(config.benchmark and {0,0} or {0,10},surface)
        player.opened=nil
        if config.benchmark then player.zoom=1 end
    end
    game.forces.player.chart(surface,{{-40,-30},{40,30}})
    root.surface=surface;root.started=tick;root.maximum_handles=0
    root.rows=call("start",surface,config.benchmark and 16 or 3,tick,config.spacing)
    if not config.benchmark then
        rendering.draw_animation{animation="esir-arrival-clock-0",surface=surface,target={-30,15},
            animation_speed=1,animation_offset=(-tick-1)%255,time_to_live=255,render_layer="air-object"}
    end
    root.contexts[#root.contexts+1]={name=context.name,started=tick,rows=root.rows}
end

script.on_event(defines.events.on_tick,function(event)
    local tick=event.tick
    local root=storage.arrival_review
    if not root then
        root={context=1,contexts={},captures={},frames=0,complete=false};storage.arrival_review=root
        game.tick_paused=false
    end
    if root.complete then return end
    if not root.started then prepare(root,tick) end
    local elapsed=tick-root.started
    local walking=contexts[root.context].walkout
    -- Walking exposes the fixed origin while the cameras stay on the effects.
    if walking and (elapsed==110 or elapsed==126 or elapsed==167) then
        local actors=call("walkout",elapsed==110 and "start" or elapsed==126 and "stop" or "measure")
        local context=root.contexts[root.context]
        context.walkout=context.walkout or {}
        context.walkout[#context.walkout+1]={elapsed=elapsed,actors=actors}
        if elapsed==167 then
            for _,actor in ipairs(actors) do
                assert(actor.displacement>3 and actor.displacement<6 and actor.fixed_handles>0)
            end
        end
    end
    if not config.benchmark then
        if elapsed==255 then
            rendering.draw_animation{animation="esir-arrival-clock-1",surface=root.surface,target={-30,15},
                animation_speed=1,animation_offset=(-tick-1)%(duration-255),time_to_live=duration-255,render_layer="air-object"}
        end
        if clock_frames[elapsed] and not walking then
            game.take_screenshot{surface=root.surface,position={-30,15},resolution={96,96},zoom=4,daytime=0,
                path=string.format("arrival-review/clock/%d/%03d.png",root.context,elapsed),show_gui=false,hide_clouds=true,hide_fog=true,force_render=true}
        end
    end
    local snapshot=call("snapshot",tick)
    if config.walkout and root.context==3 and elapsed<duration then
        local context=root.contexts[root.context]
        context.segment_checks=context.segment_checks or {}
        for _,row in ipairs(call("segment_checks",tick)) do
            context.segment_checks[#context.segment_checks+1]=row
        end
    end
    root.maximum_handles=math.max(root.maximum_handles,snapshot.handles)
    assert(snapshot.handles<=(config.benchmark and 80 or 15),"Unbounded owned native handles")
    if config.benchmark and elapsed==132 and not root.saved_peak then
        root.saved_peak=true
        helpers.write_file("arrival-review/peak.json",helpers.table_to_json{tick=tick,elapsed=elapsed,
            arrivals=16,snapshot=snapshot,context=contexts[root.context].name},false)
        game.auto_save("arrival-peak")
    end
    if not config.benchmark and phases[elapsed] then
        for i,row in ipairs(root.rows) do
            for _,zoom in ipairs{1,2} do
                local path=string.format("arrival-review/%s/%s/z%d-%03d.png",contexts[root.context].name,names[i],zoom,elapsed)
                game.take_screenshot{surface=root.surface,position={row.position.x,row.position.y},resolution={640*zoom,640*zoom},zoom=zoom,
                    path=path,show_gui=false,show_entity_info=false,hide_clouds=true,hide_fog=true,force_render=true}
                root.captures[#root.captures+1]={path=path,tick=tick,elapsed=elapsed,variant=i,zoom=zoom,snapshot=snapshot}
            end
        end
    end
    if config.focus and root.context>=3 and elapsed<capture_frames then
        local names_by_context={"animation","night","walkout","night-walkout"}
        if root.context==3 then root.frames=root.frames+1 end
        game.take_screenshot{surface=root.surface,position=root.rows[config.focus].position,resolution={640,640},zoom=1,
            path=string.format("arrival-review/%s/%04d.png",names_by_context[root.context-2],elapsed+1),
            show_gui=false,show_entity_info=false,hide_clouds=true,hide_fog=true,force_render=true}
    elseif not config.focus and not config.benchmark and (root.context==3 or walking) and elapsed<capture_frames then
        if not walking then root.frames=root.frames+1 end
        game.take_screenshot{surface=root.surface,position={0,0},resolution={config.shot_width or 1536,config.shot_height or 512},zoom=1,
            path=string.format("arrival-review/%s/%04d.png",walking and "walkout" or "animation",elapsed+1),show_gui=false,hide_clouds=true,hide_fog=true,force_render=true}
        if not walking then
            for _,view in ipairs(config.details or {}) do
                game.take_screenshot{surface=root.surface,position=root.rows[view.index].position,
                    resolution={view.size,view.size},zoom=2,show_gui=false,hide_clouds=true,hide_fog=true,force_render=true,
                    path=string.format("arrival-review/detail/%s/%04d.png",names[view.index],elapsed+1)}
            end
        end
    end
    if elapsed==duration then
        assert(#snapshot.records==0 and snapshot.handles==0,"Arrival did not clean up on its final tick")
        root.contexts[#root.contexts].maximum_handles=root.maximum_handles
    end
    if elapsed>=duration+22 then
        if config.benchmark then root.context=root.context%4+1;root.started=nil
        elseif root.context<#contexts then root.context=root.context+1;root.started=nil
        else
            root.complete=true
            helpers.write_file("arrival-review/report.json",helpers.table_to_json{
                complete=true,contexts=root.contexts,captures=root.captures,frames=root.frames,
                engine=script.active_mods.base,rendered=true,network_clients_tested=0,
                note="Private branch selection and synthetic native characters; production animation/cue owner unchanged."},false)
            log("ARRIVAL_REVIEW_COMPLETE")
        end
    end
end)
