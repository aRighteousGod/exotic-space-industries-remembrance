-- Private test rigs exercise the engine's combined bonus and normal crafting inventories.
local expected = require("expected")
local rig = table.deepcopy(data.raw["assembling-machine"]["ei-advanced-chem-plant"])
rig.name = "esir-qc-conservation-plant"
rig.minable, rig.next_upgrade, rig.fixed_recipe = nil, nil, nil
rig.crafting_categories = {"crafting", "ei-electronics", "ei-bio-reactor", "ei-advanced-chem-plant",
    "crafting-with-fluid", "ei-electronics-with-fluid", "chemistry", "metallurgy"}
rig.energy_source = {type="void"}
rig.crafting_speed = 20
rig.effect_receiver = {base_effect={productivity=0.5}}
rig.module_slots = 4
local beacon = table.deepcopy(data.raw.beacon["ei-alien-beacon"])
beacon.name = "esir-qc-conservation-beacon"
beacon.energy_source = {type="void"}
beacon.minable, beacon.next_upgrade = nil, nil
data:extend{rig,beacon}
for _, route in ipairs(expected.routes) do
    assert(data.raw.recipe[route[1]].allow_productivity, route[1].." disallows productivity")
end
