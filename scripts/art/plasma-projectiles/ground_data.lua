-- Range-only emitters use the base game's particle art and bounded lifetimes.
local art=require("__helios-plasma-effects__.ground")
for key,spec in pairs(art) do
    data:extend({{type="sprite",name="range-ground-"..key,flags={"light"},size=spec.size,
        filename="__helios-plasma-effects__/"..key.."/"..key.."-ground.png"}})
end
local plate=table.deepcopy(data.raw.tile["lab-dark-1"])
plate.name="range-metal-plate"
plate.localised_name={"","Metal test plate"}
plate.map_color={r=.25,g=.29,b=.32}
data:extend({plate})

if require("range_capture_mode") then
    require("__helios-plasma-effects__.lib.particles")("range-ground-")
end
