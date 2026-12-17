local components = require("components")
local directory = "__exotic-space-industries-remembrance-graphics-4__/graphics/items/exotic-magazines/"

for _, name in ipairs(components.names) do
    local item = assert(data.raw.item[name], name)
    local recipe = assert(data.raw.recipe[name], name)
    assert(item.icon == directory .. name:sub(4) .. ".png" and not item.icons, name .. ": component icon")
    assert(item.icon_size == 128 and item.icon_mipmaps == 3, name .. ": icon dimensions")
    assert(recipe.main_product == name and not recipe.icon and not recipe.icons, name .. ": recipe icon inheritance")
end

local style = settings.startup["ei-bullet-lingering-style"].value
local graphics = "__salvo-projectile-effects__/graphics/bullet-lingering/"
local primary_frames = {compound=240, corrosive=240, cryo=216, oxyfluoride=96,
    morphium=144, hexafluoride=252, arc=48, neutron=144}
local free_lifetimes = {cryo={59,59,59}, corrosive={66,70,63,66}, oxyfluoride={48},
    hexafluoride={46,50,48,55}, neutron={35,37,33}, compound={23,27,23,18,29,28,19,27,31,20,24}}
for _, family in ipairs(components.payloads) do
    for _, role in ipairs({"primary", "accent"}) do
        local accent = role == "accent"
        local name = "ei-" .. family .. "-ammo-" .. (accent and "accent-" or "") .. "sticker"
        local sticker = assert(data.raw.sticker[name], name)
        local sprite = sticker.animation
        if family=="compound" and style~="original" and (not accent or style=="custom-standard") then
            assert(sticker.single_particle, name .. ": one plate per application")
        end
        local releases = free_lifetimes[family]
        if releases and style ~= "original" and not accent then
            assert(#sticker.update_effects == #releases, name .. ": world releases")
            if family=="compound" then
                assert(sprite.frame_count==sticker.duration_in_ticks and sprite.animation_speed==1,
                    name .. ": one visual frame per status tick")
            end
            for slot, lifetime in ipairs(releases) do
                local emission = sticker.update_effects[slot].effect
                local sheet = family .. "-release-" .. slot
                assert(emission.type == "create-trivial-smoke" and emission.smoke_name == "ei-" .. sheet)
                local smoke = assert(data.raw["trivial-smoke"][emission.smoke_name])
                local width=family=="compound" and 192 or 128
                assert(smoke.animation.width==width and smoke.animation.height==width and smoke.animation.scale==0.625,
                    name .. ": release frame and pixel scale")
                assert(smoke.duration == lifetime and smoke.animation.frame_count == lifetime
                    and smoke.animation.filename == graphics .. sheet .. ".png", name .. ": release sheet")
            end
        else
            assert(sticker.update_effects == nil, name .. ": unexpected release")
        end
        if style == "original" then
            assert(sprite.filename ~= graphics .. family .. "-" .. role .. ".png", name .. ": original art")
        elseif style == "custom-lean" and accent then
            assert(sprite.filename == "__core__/graphics/empty.png", name .. ": hidden accent")
        else
            assert(sprite.filename == graphics .. family .. "-" .. role .. ".png", name .. ": sticker sheet")
            assert(sprite.width == 128 and sprite.height == 128 and sprite.line_length == 12, name .. ": atlas layout")
            assert(sprite.frame_count == (accent and sticker.duration_in_ticks or primary_frames[family])
                and sprite.animation_speed == 1, name .. ": one frame per tick")
        end
    end
end
log("ESIR_EXOTIC_MAGAZINE_STICKERS_PASS style=" .. style)
