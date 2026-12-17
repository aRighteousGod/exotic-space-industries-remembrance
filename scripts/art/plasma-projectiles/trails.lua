-- Emit each NeXus accent in world space. The rotating filament and the orb
-- share the projectile's centre; remaining smoke poses outlive its impact.
return function(key, root, flight)
    local length = flight.layers[1].frame_count
    local function filament(light)
        return {
            filename=root..key.."-filament"..(light and "-glow" or "")..".png",
            width=light and 28 or 56,height=light and 320 or 640,line_length=12,frame_count=24,direction_count=1,
            repeat_count=length/24,animation_speed=1,scale=light and 1 or .5,draw_as_light=light,
        }
    end
    local function accent(light)
        return {
            filename=root..key.."-accent"..(light and "-glow" or "")..".png",
            width=144,height=144,line_length=8,frame_count=24,animation_speed=1,scale=.5,
            draw_as_glow=light,blend_mode=light and "additive" or "normal",
        }
    end
    local name="ei-plasma-"..key.."-wake"
    local prototype={type="trivial-smoke",name=name,duration=24,cyclic=false,
        color={1,1,1,1},affected_by_wind=false,movement_slow_down_factor=0,
        start_scale=1,end_scale=1,show_when_smoke_off=true,render_layer="air-object",
        glow_fade_away_duration=8,
        animation=accent(false),glow_animation=accent(true)}
    return {animation={layers={filament(false),filament(true),flight.layers[1],flight.layers[2]}},
        smoke={{name=name,frequency=.48,position={0,.70},deviation={.06,.06}}},
        prototype=prototype}
end
