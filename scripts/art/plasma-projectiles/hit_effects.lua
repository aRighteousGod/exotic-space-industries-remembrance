-- Staged data-stage factory. The caller supplies the family's graphics directory.
local M = {}

---@param family string
---@param root string
---@return table[]
function M.animations(family, root)
    local result = {}
    for _, role in ipairs({"surface", "surface-glow", "sparks", "sparks-glow"}) do
        result[#result + 1] = {
            type = "animation",
            name = "ei-plasma-" .. family .. "-hit-" .. role,
            filename = root .. family .. "-hit-" .. role .. ".png",
            width = 160, height = 160, line_length = 8, frame_count = 48,
            animation_speed = 0.5, scale = 0.5, priority = "high",
        }
    end
    return result
end

---Insert before splash damage so lethal hits also produce the impact-site sparks.
---@param area table The plasma projectile's existing nested area trigger.
---@param family string
function M.apply_to_area(area, family)
    assert(area.type == "area" and area.action_delivery.type == "instant")
    local effects = area.action_delivery.target_effects
    local id = "ei-plasma-" .. family .. "-hit"
    for _, effect in ipairs(effects) do
        if effect.type == "script" and effect.effect_id == id then return end
    end
    table.insert(effects, 1, {type = "script", effect_id = id, show_in_tooltip = false})
end

return M
