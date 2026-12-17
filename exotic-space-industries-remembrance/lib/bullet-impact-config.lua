--==============================================================================
-- ESIR FILE MAP
-- owns: magazine impact presentation presets
-- loaded_by: settings.lua, lib/bullet-impact-effects.lua
-- cadence: settings/data stage only; no runtime state
--==============================================================================
-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract
local ei_lib = require("lib/lib")

---@class BulletImpactPreset
---@field enabled boolean
---@field tier string|nil
---@field scale number Size multiplier for custom impacts only.
local config = {setting_name="ei-bullet-impact-style", default_style="custom-standard",
    allowed_values={"original", "custom-lean", "custom-standard"},
    scale_setting_name="ei-bullet-impact-scale", default_scale=1, minimum_scale=0.25, maximum_scale=2}
local presets = {
    original={enabled=false},
    ["custom-lean"]={enabled=true, tier="lean"},
    ["custom-standard"]={enabled=true, tier="standard"},
}

---@param name string|nil
---@return BulletImpactPreset
function config.resolve(name)
    local startup = settings and settings.startup
    local setting = startup and startup[config.setting_name]
    name = name or (setting and setting.value) or config.default_style
    if not presets[name] then name = config.default_style end
    local preset = ei_lib.copy_preset(name, presets[name], config.setting_name)
    local scale = startup and startup[config.scale_setting_name]
    preset.scale = ei_lib.clamp_number(scale and scale.value,
        config.minimum_scale, config.maximum_scale, config.default_scale)
    return preset
end

---@return data.StringSettingPrototype
function config.startup_setting_definition()
    return {type="string-setting", name=config.setting_name, setting_type="startup",
        default_value=config.default_style, allowed_values=ei_lib.copy_array(config.allowed_values), order="b5q-f"}
end

---@return data.DoubleSettingPrototype
function config.scale_startup_setting_definition()
    return {type="double-setting", name=config.scale_setting_name, setting_type="startup",
        default_value=config.default_scale, minimum_value=config.minimum_scale,
        maximum_value=config.maximum_scale, order="b5q-g"}
end

return config
