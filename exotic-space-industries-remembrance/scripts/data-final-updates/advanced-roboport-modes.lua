-- blueprint: .codex/esir/blueprints/robot-progression.md#contract
local catalog = require("lib/advanced-roboport-modes")
local freight = data.raw.roboport[catalog.item]
-- Snapshot the finished canonical art, sounds, death and circuit connector before modifying Freight.
local donor = table.deepcopy(freight)
local offsets = table.deepcopy(donor.charging_offsets)
for _, point in ipairs({{-4,-2},{4,-2},{-4,0},{4,0},{-3.5,1.75},{3.5,1.75},
    {-2.75,3.4},{2.75,3.4},{-3.5,-3.4},{3.5,-3.4},{-0.65,-3.55},{0.65,-3.55}}) do
    offsets[#offsets+1] = point
end

local default = catalog.list[1].name
data.raw.item[catalog.item].place_result = default
data:extend({{type = "custom-input", name = catalog.input, key_sequence = "", consuming = "none"}})
local function add_indicator(layers, plate, light, repeats)
    -- The donor doors redraw the entire roof. The glyph must follow that art in each pass.
    for _, image in ipairs({plate, light}) do
        local layer = {filename = image, size = 64, scale = 0.7, shift = {1.95,-2.82},
            draw_as_glow = image == light}
        if repeats then layer.frame_count = 1; layer.repeat_count = repeats end
        layers[#layers+1] = layer
    end
end
for _, role in ipairs(catalog.list) do
    local port = role.name == freight.name and freight or table.deepcopy(donor)
    local path = ei_graphics_6_path .. "graphics/advanced-roboport/" .. role.key .. ".png"
    data:extend({{type = "sprite", name = role.sprite, filename = path, size = 64, flags = {"gui-icon"}}})
    port.name = role.name
    port.localised_name = {"ei-port.entity", {"item-name." .. catalog.item}, {"ei-port." .. role.key}}
    port.localised_description = {"ei-port.tip-" .. role.key}
    port.placeable_by = {item = catalog.item, count = 1}
    if role.name ~= default then port.factoriopedia_alternative = default end
    port.logistics_radius = role.logistics
    port.logistics_connection_distance = role.logistics
    port.construction_radius = role.construction
    port.charging_energy = role.charge .. "MW"
    port.energy_usage = role.idle .. "MW"
    port.energy_source.input_flow_limit = role.input .. "MW"
    port.charging_station_count = 0 -- Actual pad coordinates own the station count.
    port.charging_offsets = {}
    for i = 1, role.pads do port.charging_offsets[i] = offsets[i] end
    local light = ei_graphics_6_path .. "graphics/advanced-roboport/" .. role.key .. "-light.png"
    add_indicator(port.base.layers, path, light)
    add_indicator(port.base_patch.layers, path, light)
    for _, field in ipairs({"door_animation_up","door_animation_down"}) do
        local door = port[field]
        port[field] = {layers = {door}}
        add_indicator(port[field].layers, path, light, door.frame_count)
    end
    if port ~= freight then data:extend({port}) end
end
