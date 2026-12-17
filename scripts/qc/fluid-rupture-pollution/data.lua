local checks = {}
local function check(name, passed)
    checks[#checks + 1] = {name=name, passed=not not passed}
    assert(passed, name)
end
local source = assert(data.raw["simple-entity"]["ei-fluid-rupture-pollution"])
check("identity-icon", source.icon == "__exotic-space-industries-remembrance-graphics-6__/graphics/gui/alerts/fluid-rupture.png" and source.icon_size == 128)
check("identity-name", source.localised_name[1] == "entity-name.ei-fluid-rupture-pollution")
check("identity-hidden", source.hidden and source.hidden_in_factoriopedia and source.selectable_in_game == false)
check("identity-no-collision", next(source.collision_mask.layers) == nil)
check("identity-no-death-or-scene", not source.dying_explosion and not source.dying_trigger_effect and not source.factoriopedia_simulation)
for _, family in ipairs{"oil", "gas", "exotic", "lava"} do
    local fire = data.raw.fire["ei-"..family.."-fire-flame"]
    check(family.."-native-fire-emissions", fire.emissions_per_second.pollution == data.raw.fire["fire-flame"].emissions_per_second.pollution)
    check(family.."-platform-fire-emissions", data.raw.fire["ei-"..family.."-platform-fire-flame"].emissions_per_second == nil)
end
data:extend{{type="mod-data", name="esir-qc-fluid-rupture-pollution", data={checks=checks}}}
-- Real native surfaces with deterministic pollutant policy, independent of other planets.
for _, pollutant in ipairs{"pollution", "spores", "none"} do
    local planet = table.deepcopy(data.raw.planet.nauvis)
    planet.name = "ei-rupture-qc-"..pollutant
    planet.pollutant_type = pollutant ~= "none" and pollutant or nil
    planet.map_gen_settings = {width=512, height=128, water="none", autoplace_controls={},
        autoplace_settings={entity={treat_missing_as_default=false}, decorative={treat_missing_as_default=false}}}
    data:extend{planet}
end
