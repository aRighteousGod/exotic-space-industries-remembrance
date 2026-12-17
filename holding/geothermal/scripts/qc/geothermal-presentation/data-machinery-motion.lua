-- Appended after the unchanged shipping motion functions and private path root.
-- This fixture retains gameplay prototypes and their authored demonstration.
local matched
for _,asset in ipairs(require("machinery-candidate")) do
    if asset.name==selected.name then
        assert(not matched and asset.kind==selected.kind and asset.mode==selected.mode)
        apply_motion(asset)
        matched=asset
    end
end
assert(matched,"Missing selected machinery catalogue row")
local name="ei-geothermal-"..selected.name
local body=assert(data.raw[selected.kind][name])
local simulation=assert(body.factoriopedia_simulation)
assert(type(simulation.init)=="string" and type(simulation.update)=="string")
local owner=selected.mode=="worker" and assert(data.raw["assembling-machine"][name.."-worker"]) or body
if selected.mode=="worker" or selected.mode=="native" or selected.mode=="ambient" then
    local visual=assert(owner.graphics_set.working_visualisations[1])
    assert(visual.always_draw and visual.constant_speed==(selected.mode=="ambient"))
    for _,direction in ipairs{"north","east","south","west"} do
        assert(visual[direction.."_animation"].layers[1].frame_count==32)
    end
end
data:extend{{type="mod-data",name="esir-qc-machinery-motion",data={
    asset=selected,simulation=table.deepcopy(simulation),candidate_sha256=candidate_sha256}}}
log("ESIR_MACHINERY_DRAFT "..candidate_sha256.." asset="..selected.name.." frames=32")
