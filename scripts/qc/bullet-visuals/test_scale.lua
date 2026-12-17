dofile("scripts/qc/salvo-searcher.lua")
-- Offline configuration/data-stage check; this is not native engine acceptance.
-- Run from the repository root with .tools/lua-5.4.8/lua54.exe.
package.path = "exotic-space-industries-remembrance/?.lua;" .. package.path
ei_graphics_6_path = "__exotic-space-industries-remembrance-graphics-6__/"
mods = {["exotic-space-industries-remembrance"] = true}
local config = require("lib/bullet-visual-config")
local families = require("lib/bullet-visual-assets")

local function copy(value)
    if type(value) ~= "table" then return value end
    local result = {}
    for key, child in pairs(value) do result[key] = copy(child) end
    return result
end
table.deepcopy = copy
local function equal(a, b)
    if type(a) ~= type(b) then return false end
    if type(a) ~= "table" then return a == b end
    for key, value in pairs(a) do if not equal(value, b[key]) then return false end end
    for key in pairs(b) do if a[key] == nil then return false end end
    return true
end
local original_assets = copy(families)
for _, kind in ipairs{"body", "effect"} do
    local definition = config[kind .. "_scale_startup_setting_definition"]()
    assert(definition.name == "ei-bullet-" .. kind .. "-scale" and definition.type == "double-setting")
    assert(definition.setting_type == "startup" and definition.default_value == 0.5)
    assert(definition.minimum_value == 0.125 and definition.maximum_value == 2)
end
assert(config.resolve().body_scale == 0.5 and config.resolve().effect_scale == 0.5)
settings = {startup = {[config.setting_name] = {value = "unknown"}}}
assert(config.resolve().visual_fidelity == "standard")
for _, kind in ipairs{"body", "effect"} do
    for _, case in ipairs{{"invalid", 0.5}, {0, 0.125}, {3, 2}} do
        settings.startup[config[kind .. "_scale_setting_name"]] = {value = case[1]}
        assert(config.resolve()[kind .. "_scale"] == case[2])
    end
end

local scenarios, layers = 0, 0
for _, mode in ipairs{"off", "lean", "standard"} do
    for _, body_scale in ipairs{0.25, 0.75, 1, 2} do
      for _, effect_scale in ipairs{0.25, 1, 2} do
        for _, delivery_type in ipairs{"projectile", "instant"} do
            settings.startup[config.setting_name] = {value = mode}
            settings.startup[config.body_scale_setting_name] = {value = body_scale}
            settings.startup[config.effect_scale_setting_name] = {value = effect_scale}
            data = {raw = {ammo = {}, projectile = {}, explosion = {}, ["trivial-smoke"] = {}}}
            function data:extend(prototypes)
                for _, prototype in ipairs(prototypes) do
                    self.raw[prototype.type][prototype.name] = prototype
                end
            end
            for _, family in ipairs(families) do
                local name = "ei-ballistic-divergence-" .. family.ammo .. "-1-1-1"
                data.raw.projectile[name] = {name = name, type = "projectile", acceleration = 0,
                    animation = {filename = "baseline.png"}, collision_box = {{-0.1, -0.5}, {0.1, 0.5}},
                    action = {type = "direct", action_delivery = {type = "instant",
                        target_effects = {{type = "damage", damage = {amount = 17, type = "physical"}}}}}}
                local delivery = delivery_type == "projectile"
                    and {type = "projectile", projectile = name, starting_speed = 1, max_range = 40}
                    or {type = "instant", target_effects = {{type = "damage", damage = {amount = 17, type = "physical"}}}}
                data.raw.ammo[family.ammo] = {ammo_type = {action = {type = "direct", action_delivery = delivery}}}
            end
            local baseline = copy(data.raw)
            dofile("exotic-space-industries-remembrance/scripts/data-final-updates/bullet-visuals.lua")
            local function check_layers(actual, expected, kind, family)
                local count = #expected + (kind == "flight" and #family.body or 0)
                assert(#actual.layers == count)
                for index, asset in ipairs(expected) do
                    local layer = actual.layers[index]
                    assert(layer.filename == asset.filename and layer.scale == asset.scale * effect_scale)
                    assert(layer.width == asset.width and layer.height == asset.height)
                    assert(layer.frame_count == asset.frame_count and layer.draw_as_glow == asset.draw_as_glow)
                    if kind ~= "residue" then
                        assert(layer.flags[1] == "no-crop" and layer.rotate_shift == true)
                    end
                    if kind == "flight" and family.flight_body_anchor then
                        assert(layer.shift[1] == 0)
                        assert(layer.shift[2] == family.flight_body_anchor * (body_scale-effect_scale))
                    else
                        assert(layer.shift == nil)
                    end
                    layers = layers + 1
                end
                if kind == "flight" then
                    for index, asset in ipairs(family.body) do
                        local layer = actual.layers[#expected+index]
                        assert(layer.filename == asset.filename and layer.scale == asset.scale * body_scale)
                        assert(layer.width == asset.width and layer.height == asset.height)
                        assert(layer.frame_count == asset.frame_count and layer.draw_as_glow == asset.draw_as_glow)
                        assert(layer.frame_count * (layer.repeat_count or 1) == expected[1].frame_count,
                            family.key .. " body and flight layers must cover the same number of ticks")
                        assert(layer.flags[1] == "no-crop" and layer.rotate_shift and layer.shift == nil)
                        layers = layers + 1
                    end
                end
            end
            for _, family in ipairs(families) do
                local name = "ei-ballistic-divergence-" .. family.ammo .. "-1-1-1"
                local projectile = data.raw.projectile[name]
                local old = baseline.projectile[name]
                assert(equal(projectile.action, old.action) and equal(projectile.collision_box, old.collision_box))
                assert(projectile.acceleration == old.acceleration)
                if mode == "off" then
                    assert(equal(projectile, old))
                    assert(equal(data.raw.ammo[family.ammo], baseline.ammo[family.ammo]))
                else
                    local variants = projectile.animation.layers and {projectile.animation} or projectile.animation
                    assert(#variants == (family.flight[1].frame_count == 48 and 3 or 1), family.key)
                    for index, variant in ipairs(variants) do
                        check_layers(variant, family.flight, "flight", family)
                        for _, layer in ipairs(variant.layers) do
                            if index == 1 then
                                assert(layer.frame_sequence == nil)
                            else
                                assert(#layer.frame_sequence == layer.frame_count)
                                for tick = 0, family.flight[1].frame_count - 1 do
                                    local cell = layer.frame_sequence[tick % layer.frame_count + 1]
                                    assert(cell == (tick + 2*(index-1)) % layer.frame_count + 1, family.key)
                                end
                            end
                        end
                    end
                    assert((projectile.smoke ~= nil) == (mode == "standard" and family.residue ~= nil))
                    if projectile.smoke then assert(projectile.smoke[1].frequency == 0.125) end
                end
                check_layers(data.raw.explosion["ei-bullet-tracer-" .. family.key].animations, family.tracer, "tracer", family)
                if family.residue then
                    local residue = data.raw["trivial-smoke"]["ei-bullet-residue-" .. family.key]
                    check_layers(residue.animation, family.residue, "residue", family)
                    assert(residue.duration == 12 and residue.start_scale == 1 and residue.end_scale == 1)
                end
            end
            assert(equal(families, original_assets), "Scaling mutated the shared asset catalogue")
            scenarios = scenarios + 1
        end
      end
    end
end
print(string.format("PASS: %d setting/delivery scenarios, %d sprite layers, %d families; offline Lua only", scenarios, layers, #families))
