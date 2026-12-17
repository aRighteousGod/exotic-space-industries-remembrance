-- One continuous locked-off take of the west repair bank and delivery lane.
-- Coordinates, zoom and resolution are constant for every captured simulation tick.
local center = {x = -10, y = -2.5}
local zoom = 1.5
local size = {920, 480}
local frame_total = 144
local area = {{-18.75, -7.5}, {-1.25, 2.5}}

script.on_nth_tick(5, function(event)
    local yard = storage.flight_yard
    if not yard or not yard.ready or yard.fixed_media_complete then return end
    local take = yard.fixed_take or {frame=0, loaded=0, builders=0, ticks={}}
    yard.fixed_take = take
    local loaded = false
    for _,bot in pairs(yard.surface.find_entities_filtered{area=area,name="rp-steam-logistic-bot"}) do
        if not bot.get_inventory(defines.inventory.robot_cargo).is_empty() then loaded = true; break end
    end
    local builder = yard.surface.count_entities_filtered{area=area,name="rp-steam-construction-bot",limit=1} > 0
    if take.frame == 0 and not (loaded and builder) then return end
    take.frame = take.frame + 1
    take.ticks[take.frame] = event.tick
    if loaded then take.loaded = take.loaded + 1 end
    if builder then take.builders = take.builders + 1 end
    game.take_screenshot{surface=yard.surface,position=center,zoom=zoom,resolution=size,
        path=string.format("steam-bot-fixed/%03d.png",take.frame),show_gui=false,show_entity_info=false}
    if take.frame == frame_total then
        yard.fixed_media_complete = true
        helpers.write_file("steam-bot-fixed.json",helpers.table_to_json{
            frames=take.frame,loaded_frames=take.loaded,builder_frames=take.builders,ticks=take.ticks,
            camera={x=center.x,y=center.y,zoom=zoom,width=size[1],height=size[2]}},false)
        yard.fixed_take = nil
        game.auto_save("steam-bot-flight-yard")
    end
end)
