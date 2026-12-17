--==============================================================================
-- ESIR FILE MAP
-- owns: magazine flight presentation presets
-- loaded_by: settings.lua, scripts/data-final-updates/bullet-visuals.lua
-- cadence: settings/data stage only; no runtime state
--==============================================================================
-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract
local ei_lib = require("lib/lib")

---@class BulletVisualPreset
---@field enabled boolean
---@field residue boolean
---@field frequency number
---@field duration integer
---@field body_scale number Body size relative to the original faceted design.
---@field effect_scale number Tracer and particle size relative to the original faceted design.
local config = {setting_name="ei-bullet-visual-fidelity", default_fidelity="standard",
    allowed_values={"off", "lean", "standard"},
    body_scale_setting_name="ei-bullet-body-scale", effect_scale_setting_name="ei-bullet-effect-scale",
    default_body_scale=0.5, default_effect_scale=0.5, minimum_scale=0.125, maximum_scale=2}
local presets = {
    off={enabled=false, residue=false, frequency=0, duration=12},
    lean={enabled=true, residue=false, frequency=0, duration=12},
    standard={enabled=true, residue=true, frequency=0.125, duration=12},
}

---@param name string|nil
---@return BulletVisualPreset
function config.resolve(name)
    local setting = settings and settings.startup and settings.startup[config.setting_name]
    name = name or (setting and setting.value) or config.default_fidelity
    if not presets[name] then name = config.default_fidelity end
    local preset = ei_lib.copy_preset(name, presets[name], config.setting_name)
    local startup = settings and settings.startup
    local body = startup and startup[config.body_scale_setting_name]
    local effect = startup and startup[config.effect_scale_setting_name]
    preset.body_scale = ei_lib.clamp_number(body and body.value,
        config.minimum_scale, config.maximum_scale, config.default_body_scale)
    preset.effect_scale = ei_lib.clamp_number(effect and effect.value,
        config.minimum_scale, config.maximum_scale, config.default_effect_scale)
    return preset
end

---@return data.StringSettingPrototype
function config.startup_setting_definition()
    return {type="string-setting", name=config.setting_name, setting_type="startup",
        default_value=config.default_fidelity, allowed_values=ei_lib.copy_array(config.allowed_values), order="b5q-c"}
end

---@return table
function config.body_scale_startup_setting_definition()
    return {type="double-setting", name=config.body_scale_setting_name, setting_type="startup",
        default_value=config.default_body_scale, minimum_value=config.minimum_scale,
        maximum_value=config.maximum_scale, order="b5q-d"}
end

---@return table
function config.effect_scale_startup_setting_definition()
    return {type="double-setting", name=config.effect_scale_setting_name, setting_type="startup",
        default_value=config.default_effect_scale, minimum_value=config.minimum_scale,
        maximum_value=config.maximum_scale, order="b5q-e"}
end

return config
