-- Private base-only calibration of native animation offsets at shifted origins.
local probes={0,311,622,933}
local samples={[0]=true,[1]=true,[2]=true,[18]=true,[120]=true,[143]=true,[144]=true,[145]=true,[254]=true,[255]=true,[256]=true,[287]=true}
script.on_init(function()
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true) end
end)
script.on_event(defines.events.on_tick,function(e)
    local q=storage.clock_probe
    if not q then
        q={origin=e.tick,rows={},observations={}};storage.clock_probe=q
        game.surfaces[1].daytime=0;game.surfaces[1].freeze_daytime=true
    end
    local t=e.tick-q.origin
    for context,start in ipairs(probes) do
        local elapsed=t-start
        if elapsed==0 then
            local choices={global=-e.tick,global_minus1=-e.tick-1,global_mod=(-e.tick-1)%144,
                zero=0,local_minus1=-1,local_mod=143}
            q.rows={}
            local names={"global","global_minus1","global_mod","zero","local_minus1","local_mod"}
            for i,name in ipairs(names) do
                local position={i*4,0}
                local handle=rendering.draw_animation{animation="esir-arrival-clock-0",target=position,surface=1,
                    animation_offset=choices[name],animation_speed=1,time_to_live=288,render_layer="air-object"}
                q.rows[#q.rows+1]={name=name,handle=handle,position=position,offset=choices[name]}
            end
        end
        if elapsed>=0 and elapsed<288 and samples[elapsed] then
            for _,row in ipairs(q.rows) do
                local path=string.format("clock-probe/%d/%s/%03d.png",context,row.name,elapsed)
                game.take_screenshot{surface=1,position=row.position,resolution={96,96},zoom=4,daytime=0,
                    path=path,show_gui=false,force_render=true,hide_clouds=true,hide_fog=true}
                q.observations[#q.observations+1]={path=path,tick=e.tick,origin=q.origin+start,elapsed=elapsed,
                    scheme=row.name,offset=row.handle.animation_offset}
            end
        end
    end
    if t==1222 then
        helpers.write_file("clock-probe/report.json",helpers.table_to_json{complete=true,observations=q.observations},false)
        game.tick_paused=true
    end
end)
