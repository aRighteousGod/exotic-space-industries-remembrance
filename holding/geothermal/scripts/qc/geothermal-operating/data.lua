-- Last private dependency: retain final weather/protection values without
-- altering the planet, rod, or production prototype.
local rod=assert(data.raw["lightning-attractor"]["lightning-rod"])
local lightning=assert(data.raw.planet.fulgora.lightning_properties)
data:extend{{type="mod-data",name="geothermal-operating-qc",data_type="geothermal-operating-qc",data={
    rod={range_elongation=rod.range_elongation,efficiency=rod.efficiency,
        collision_box=table.deepcopy(rod.collision_box),energy_source=table.deepcopy(rod.energy_source)},
    fulgora=table.deepcopy(lightning)}}}
