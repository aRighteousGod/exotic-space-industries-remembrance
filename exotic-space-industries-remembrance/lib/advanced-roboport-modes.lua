-- blueprint: .codex/esir/blueprints/robot-progression.md#contract
-- Shared by data and control. All distances are radii in tiles, power is MW.
---@class AdvancedPortMode
---@field key string
---@field name string
---@field logistics integer
---@field construction integer
---@field pads integer
---@field charge number
---@field idle number
---@field input number
---@field sprite string
---@field index integer

local item = "ei-advanced-port"
local function mode(key, logistics, construction, pads, charge, idle, input)
    return {key = key, name = key == "freight" and item or (item .. "-" .. key),
        logistics = logistics, construction = construction, pads = pads, charge = charge,
        idle = idle, input = input, sprite = "ei-port-indicator-" .. key}
end

---@type AdvancedPortMode[]
local list = {
    mode("district", 56, 115, 12, 12, 8, 300),
    mode("campus", 92, 100, 12, 12, 8, 300),
    mode("freight", 115, 115, 12, 12, 8, 300),
    mode("construction", 16, 160, 8, 12, 8, 300),
    mode("dispatch", 160, 16, 8, 12, 8, 300),
    mode("charging", 12, 32, 24, 12, 8, 300),
    mode("outpost", 24, 80, 4, 3, 0.8, 16),
}
local by_name = {}
for index, role in ipairs(list) do
    role.index = index
    by_name[role.name] = role
end
return {item = item, list = list, by_name = by_name, input = "ei-cycle-advanced-roboport"}
