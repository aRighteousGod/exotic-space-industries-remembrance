-- Staged runtime receiver for the existing on_script_trigger_effect dispatcher.
-- The engine owns all four lifetimes. The two spark layers use the impact position.
local M = {}
local families = {"captive-sun", "eclipse-engine", "shear-star", "fractured-helios", "cobalt-undertow", "viridian-thorn"}
local hits = {}
for _, family in ipairs(families) do
    hits["ei-plasma-" .. family .. "-hit"] = true
end

---@param event EventData.on_script_trigger_effect
function M.on_script_trigger_effect(event)
    if not hits[event.effect_id] then return end
    local entity = event.target_entity
    local position = event.target_position
    local host, scale = position, 1
    if entity and entity.valid then
        local box = entity.bounding_box
        local w = box.right_bottom.x - box.left_top.x
        local h = box.right_bottom.y - box.left_top.y
        scale = math.max(0.8, math.min(2.2, math.max(w, h) * 0.88))
        local centre = entity.position
        local offset = {(box.left_top.x + box.right_bottom.x) / 2 - centre.x,
                        (box.left_top.y + box.right_bottom.y) / 2 - centre.y - math.min(0.65, 0.24 * h)}
        host = {entity = entity, offset = offset}
        position = {x = centre.x + offset[1], y = centre.y + offset[2]}
    end
    if not position then return end
    for _, role in ipairs({"surface", "sparks"}) do
        local target = role == "surface" and host or position
        local name = event.effect_id .. "-" .. role
        local options = {
            animation = name, animation_frame = 0, surface = event.surface_index, target = target,
            x_scale = scale, y_scale = scale, time_to_live = 96, render_layer = "explosion",
        }
        rendering.draw_animation(options)
        options.animation = name .. "-glow"
        options.light_mode = "light"
        rendering.draw_animation(options)
    end
end

return M
