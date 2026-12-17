-- Runs after ESIR final fixes in the disposable graphical review profile.
for role, states in pairs{
    logistic = {"idle", "in_motion", "idle_with_cargo", "in_motion_with_cargo"},
    construction = {"idle", "in_motion", "working"},
} do
    local name = "rp-steam-" .. role .. "-bot"
    local bot = assert(data.raw[role .. "-robot"][name], name)
    assert(bot.draw_cargo and bot.min_to_charge == 0.35, name .. " cargo/charge settings")
    assert(bot.dying_explosion and bot.damaged_trigger_effect, name .. " death/hit presentation")
    local stem = "__exotic-space-industries-remembrance-graphics-6__/graphics/entities/steam-bots/steam-" .. role .. "-bot"
    for i, field in ipairs(states) do
        local working = field == "working"
        local sheet = stem .. (working and "-working" or "")
        for _, shadow in ipairs{false, true} do
            local sprite = assert(bot[(shadow and "shadow_" or "") .. field])
            assert(sprite.filename == sheet .. (shadow and "_shadow.png" or ".png"))
            assert(sprite.width == 96 and sprite.height == 96 and sprite.scale == 0.5)
            assert(sprite.direction_count == 16 and sprite.line_length == (working and 4 or 16))
            assert(sprite.frame_count == (working and 4 or 1) and sprite.y == (working and 0 or (i-1)*96))
            assert((sprite.draw_as_shadow == true) == shadow)
        end
    end
    log("steam-bot-review " .. name .. " " .. #states .. " states and matching shadows; death=" .. serpent.line(bot.dying_explosion))
end
