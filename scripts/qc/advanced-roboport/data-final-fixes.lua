local modes = require("__exotic-space-industries-remembrance__/lib/advanced-roboport-modes")
local original = data.raw.roboport[modes.item]
assert(data.raw.item[modes.item].place_result == modes.list[1].name)
for _, role in ipairs(modes.list) do
    local port = assert(data.raw.roboport[role.name])
    assert(port.logistics_radius == role.logistics and port.construction_radius == role.construction)
    assert(port.logistics_connection_distance == role.logistics and #port.charging_offsets == role.pads)
    assert(port.charging_energy == role.charge .. "MW" and port.energy_usage == role.idle .. "MW")
    assert(port.energy_source.input_flow_limit == role.input .. "MW")
    assert(port.minable.result == modes.item and port.placeable_by.item == modes.item)
    assert(serpent.line(port.dying_explosion) == serpent.line(original.dying_explosion))
    assert(port.robot_slots_count == 20 and port.material_slots_count == 20 and data.raw.sprite[role.sprite])
end
