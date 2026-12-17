if not mods["rp_steam_roboports"] then return end

--====================================================================================================
--settings are also enforced in data_updates
local ei_lib = require("lib/lib")

ei_lib.set_age_packs("rp-steam-piston","steam-age")
ei_lib.set_age_packs("rp-steam-soul","steam-age")
ei_lib.set_age_packs("rp-steam-calculator","steam-age")
ei_lib.set_age_packs("rp-steam-roboports","steam-age")
ei_lib.set_age_packs("rp-steam-logistics-chests","steam-age")

ei_lib.set_prerequisites("rp-steam-soul",{"rp-steam-calculator","rp-steam-piston"})
ei_lib.set_prerequisites("rp-steam-calculator",{"ei-steam-assembler"})

ei_lib.recipe_add("rp-steam-roboport","ei-iron-beam",20)

ei_lib.raw.roboport["rp-steam-roboport"].surface_conditions = {
    {property = "pressure",    min = 10},
}
local steam_chest_upgrades = {
    ["rp-steam-logistic-chest-active-provider"] = "ei-2x2-container-pink",
    ["rp-steam-logistic-chest-passive-provider"] = "ei-2x2-container-red",
    ["rp-steam-logistic-chest-storage"] = "ei-2x2-container-yellow",
    ["rp-steam-logistic-chest-buffer"] = "ei-2x2-container-green",
    ["rp-steam-logistic-chest-requester"] = "ei-2x2-container-blue",
}

for steam_chest, esir_chest in pairs(steam_chest_upgrades) do
    local steam_entity = ei_lib.raw["logistic-container"][steam_chest]
    local esir_entity = ei_lib.raw["logistic-container"][esir_chest]

    if steam_entity and esir_entity then
        -- Upgrade planner pairs must share fast-replace group, collision box, and collision mask.
        steam_entity.next_upgrade = esir_chest
        steam_entity.fast_replaceable_group = "container"
        esir_entity.fast_replaceable_group = "container"
        steam_entity.collision_box = table.deepcopy(esir_entity.collision_box)
        steam_entity.collision_mask = esir_entity.collision_mask and table.deepcopy(esir_entity.collision_mask) or nil
    end
end

local steam_roboport = ei_lib.raw.roboport["rp-steam-roboport"]
local electric_roboport = ei_lib.raw.roboport["roboport"]

if steam_roboport and electric_roboport then
    -- Upgrade planner pairs must share fast-replace group, collision box, and collision mask.
    steam_roboport.next_upgrade = "roboport"
    steam_roboport.fast_replaceable_group = "roboport"
    electric_roboport.fast_replaceable_group = "roboport"
    steam_roboport.collision_box = table.deepcopy(electric_roboport.collision_box)
    steam_roboport.collision_mask = electric_roboport.collision_mask and table.deepcopy(electric_roboport.collision_mask) or nil
end

-- Atlas rows follow Factorio's clockwise headings. Flight has one frame per
-- heading; the working atlas stores four consecutive phases for each heading.
local util = require("util")
local steam_bot_art = ei_graphics_6_path .. "graphics/entities/steam-bots/"

---@param robot data.ConstructionRobotPrototype|data.LogisticRobotPrototype
---@param field string
---@param basename string
---@param row integer Zero-based flight row; the working atlas starts at zero.
---@param body_shift data.Vector
---@param shadow_shift data.Vector
local function set_steam_bot_pose(robot, field, basename, row, body_shift, shadow_shift)
    local working = field == "working"
    local body = {
        filename = steam_bot_art .. basename .. ".png",
        width = 96, height = 96, scale = 0.5, direction_count = 16,
        line_length = working and 4 or 16, frame_count = working and 4 or 1,
        y = row * 96, shift = body_shift,
        animation_speed = working and 0.3 or 1,
    }
    robot[field] = body
    local shadow = table.deepcopy(body)
    shadow.filename = steam_bot_art .. basename .. "_shadow.png"
    shadow.draw_as_shadow = true
    shadow.shift = shadow_shift
    robot["shadow_" .. field] = shadow
end

-- Steam bots seek charge at 35% to avoid expiring on the return flight.
local steam_logistic = ei_lib.raw["logistic-robot"]["rp-steam-logistic-bot"]
if steam_logistic then
    steam_logistic.min_to_charge = 0.35
    local body_shift, shadow_shift = util.by_pixel(0, -3), util.by_pixel(31.75, 19.75)
    for row, field in ipairs{"idle", "in_motion", "idle_with_cargo", "in_motion_with_cargo"} do
        set_steam_bot_pose(steam_logistic, field, "steam-logistic-bot", row - 1, body_shift, shadow_shift)
    end
end

local steam_construction = ei_lib.raw["construction-robot"]["rp-steam-construction-bot"]
if steam_construction then
    steam_construction.min_to_charge = 0.35
    local body_shift, shadow_shift = util.by_pixel(0, -4.5), util.by_pixel(33.5, 18.75)
    set_steam_bot_pose(steam_construction, "idle", "steam-construction-bot", 0, body_shift, shadow_shift)
    set_steam_bot_pose(steam_construction, "in_motion", "steam-construction-bot", 1, body_shift, shadow_shift)
    set_steam_bot_pose(steam_construction, "working", "steam-construction-bot-working", 0, body_shift, shadow_shift)
end
