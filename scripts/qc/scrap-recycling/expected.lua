-- Independent approved utility contract. Do not derive this oracle from shipping config.
local E={}
E.pool={"seized-drive-unit","burnt-storm-regulator","crushed-control-cabinet","buckled-traverse-carriage","stalled-pneumatic-controller","fractured-field-assembly","sealed-coolant-cassette","ruptured-insulation-pack","damaged-cold-store-cartridge","clogged-fuel-filter-drum","sealed-reserve-fuel-cartridge","fused-refractory-rubble"}
E.sources={
 ["scrap-recycling"]={15,8,6,2,1,1,12,10,8,8,4,25},
 ["ei-scrap-asteroid-crushing"]={465/23,248/23,0,0,1,0,12,10,8,9,4,25},
 ["ei-advanced-scrap-asteroid-crushing"]={0,15.5,11.625,3.875,1,4,9,10,8,8,4,25},
}
E.outer={
 {"fractured-field-assembly","ceramic-field-segments"},{"sealed-coolant-cassette","saturated-ceramic-wick"},
 {"ruptured-insulation-pack","waterlogged-mineral-felt"},{"damaged-cold-store-cartridge","frozen-core"},
 {"clogged-fuel-filter-drum","pitch-soaked-filter-cake"},{"sealed-reserve-fuel-cartridge","degraded-fuel-charge"},
}
E.items={"fractured-field-assembly","ceramic-field-segments","magnetic-fines","sealed-coolant-cassette","saturated-ceramic-wick","ruptured-insulation-pack","waterlogged-mineral-felt","damaged-cold-store-cartridge","frozen-core","clogged-fuel-filter-drum","pitch-soaked-filter-cake","sealed-reserve-fuel-cartridge","degraded-fuel-charge","stabilized-fuel-cake","fused-refractory-rubble","damaged-magnet-core"}
E.finds={"fused-contact-strips","scored-glass-scrap","cracked-ceramic-spacers","carbonized-sealant","spent-carbon-media","fouled-steel-mesh"}
for _,slug in ipairs(E.finds) do E.items[#E.items+1]=slug end
-- First find is an independent 20% roll, second an independent 10% roll.
E.secondary={
 ["seized-drive-unit"]={"spent-carbon-media","fused-contact-strips"},
 ["burnt-storm-regulator"]={"cracked-ceramic-spacers","fused-contact-strips"},
 ["crushed-control-cabinet"]={"scored-glass-scrap","fused-contact-strips"},
 ["buckled-traverse-carriage"]={"fouled-steel-mesh","carbonized-sealant"},
 ["stalled-pneumatic-controller"]={"carbonized-sealant","spent-carbon-media"},
 ["fractured-field-assembly"]={"cracked-ceramic-spacers","fused-contact-strips"},
 ["sealed-coolant-cassette"]={"fused-contact-strips","carbonized-sealant"},
 ["ruptured-insulation-pack"]={"cracked-ceramic-spacers","fouled-steel-mesh"},
 ["damaged-cold-store-cartridge"]={"scored-glass-scrap","carbonized-sealant"},
 ["clogged-fuel-filter-drum"]={"fouled-steel-mesh","spent-carbon-media"},
 ["sealed-reserve-fuel-cartridge"]={"carbonized-sealant","fouled-steel-mesh"},
 ["fused-refractory-rubble"]={"scored-glass-scrap","cracked-ceramic-spacers"},
}
-- slug, category, seconds, ingredients, results, productive, technology, quality upgrades
E.recipes={
 {"ceramic-field-segments-crushing","ei-crushing",1,{{"ei-ceramic-field-segments",1}},{{"ei-magnetic-fines",1}}},
 {"magnetic-fines-washing","ei-purifier",2,{{"ei-magnetic-fines",2},{"water",2,"fluid"}},{{"ei-holmium-concentrate",1.33},{"ei-dirty-water",2,"fluid"}}},
 {"saturated-ceramic-wick-water","chemistry",1,{{"ei-saturated-ceramic-wick",1}},{{"water",12,"fluid"}},true},
 {"waterlogged-mineral-felt-water","chemistry",10,{{"ei-waterlogged-mineral-felt",10}},{{"water",95.2,"fluid"},{"ei-fused-refractory-rubble",1}},true},
 {"frozen-core-crushing","ei-crushing",1,{{"ei-frozen-core",2}},{{"ice",1},{"ei-iron-scrap",.25}}},
 {"pitch-soaked-filter-cake-extraction","chemistry",2,{{"ei-pitch-soaked-filter-cake",1}},{{"ei-residual-oil",4.5,"fluid"}}},
 {"degraded-fuel-charge-stabilization","chemistry",5,{{"ei-degraded-fuel-charge",5},{"water",5,"fluid"}},{{"ei-stabilized-fuel-cake",5}}},
 {"stabilized-fuel-cake-compaction","advanced-crafting",5,{{"ei-stabilized-fuel-cake",5}},{{"solid-fuel",2.25}},true},
 {"fused-refractory-rubble-sorting","ei-crushing",1,{{"ei-fused-refractory-rubble",5}},{{"stone",133/104},{"ei-slag",133/130}}},
 {"damaged-magnet-core-crushing","ei-crushing",4,{{"ei-damaged-magnet-core",1}},{{"ei-crushed-neodym",3}},false,"ei-neodym-refining"},
 {"damaged-magnet-core-refurbishment","crafting",10,{{"ei-damaged-magnet-core",2},{"ei-gold-ingot",2},{"ei-insulated-wire",25},{"ei-high-energy-crystal",1}},{{"ei-magnet",1}},false,"ei-neodymium-magnet",false},
 {"fused-contact-strips-melting","ei-arc-furnace",.5,{{"ei-fused-contact-strips",2}},{{"ei-molten-copper",10,"fluid",900}}},
 {"scored-glass-scrap-melting","ei-arc-furnace",1,{{"ei-scored-glass-scrap",2}},{{"ei-molten-glass",5,"fluid"}}},
 {"cracked-ceramic-spacers-washing","ei-purifier",2,{{"ei-cracked-ceramic-spacers",2},{"water",2,"fluid"}},{{"ei-ceramic",1},{"ei-dirty-water",2,"fluid"}}},
 {"carbonized-sealant-recovery","chemistry",5,{{"ei-carbonized-sealant",5},{"water",5,"fluid"}},{{"plastic-bar",1},{"ei-dirty-water",5,"fluid"}}},
 {"spent-carbon-media-washing","ei-purifier",2,{{"ei-spent-carbon-media",2},{"water",2,"fluid"}},{{"carbon",1},{"ei-dirty-water",2,"fluid"}}},
 {"fouled-steel-mesh-recycling","recycling",.5,{{"ei-fouled-steel-mesh",1}},{{"ei-steel-scrap",.5}}},
}
E.secondary_totals={
 ["scrap-recycling"]={27,19.2,21.6,6.4,19.5,17,114.2},
 ["ei-scrap-asteroid-crushing"]={27.5,13.2,23.382608695652173,6,25.217391304347828,16,127.2},
 ["ei-advanced-scrap-asteroid-crushing"]={24.5625,24.825,32.1,6.175,4.5,18.875,104.075},
}
E.totals={
 ["scrap-recycling"]={concentrate=6.65,water=3192,stone=66.5,slag=53.2,fuel=30,cores=3.75,net_water=3142,honeycomb_iron=10},
 ["ei-scrap-asteroid-crushing"]={concentrate=0,water=3192,stone=66.5,slag=53.2,fuel=31.5,cores=3.032608695652174,net_water=3152,honeycomb_iron=10},
 ["ei-advanced-scrap-asteroid-crushing"]={concentrate=26.6,water=2832,stone=66.5,slag=53.2,fuel=30,cores=6,net_water=2752,honeycomb_iron=10},
}
-- Independent named records: probabilities, temperature bounds and excluded
-- returns belong to the contract, not the production recipe builder.
E.holmium={
 items={"holmium-crushed-ore","holmium-concentrate","holmium-conditioned-concentrate","holmium-filter-cartridge","holmium-fouled-cartridge"},
 fluids={"holmium-conditioned-pulp","holmium-crude-liquor"},
 recipes={
  {name="ei-holmium-ore-crushing",category="ei-crushing",seconds=1,technology="recycling",ingredients={{"holmium-ore",1}},results={{"ei-holmium-crushed-ore",1}}},
  {name="ei-holmium-pulp-conditioning",category="chemistry",seconds=2,technology="recycling",ingredients={{"ei-holmium-crushed-ore",1},{"water",10,"fluid"},{"ei-kerosene",1,"fluid"}},results={{"ei-holmium-conditioned-pulp",10,"fluid"}}},
  {name="ei-holmium-flotation",category="ei-purifier",seconds=3,technology="recycling",ingredients={{"ei-holmium-conditioned-pulp",10,"fluid"}},results={{"ei-holmium-concentrate",1,probability=.8},{"ei-sand",1},{"ei-dirty-water",10,"fluid"}}},
  {name="ei-holmium-thermal-conditioning",category="ei-arc-furnace",seconds=2,ingredients={{"ei-holmium-concentrate",1}},results={{"ei-holmium-conditioned-concentrate",1}}},
  {name="ei-holmium-leaching",category="chemistry",seconds=10,ingredients={{"ei-holmium-concentrate",4},{"sulfuric-acid",8,"fluid"},{"water",20,"fluid"}},results={{"ei-holmium-crude-liquor",300,"fluid"},{"ei-acidic-water",2,"fluid"},{"ei-crushed-slag",1}}},
  {name="ei-holmium-conditioned-leaching",category="chemistry",seconds=10,ingredients={{"ei-holmium-conditioned-concentrate",4},{"sulfuric-acid",8,"fluid"},{"water",20,"fluid"}},results={{"ei-holmium-crude-liquor",375,"fluid"},{"ei-acidic-water",2,"fluid"},{"ei-crushed-slag",1}}},
  {name="holmium-solution",category="ei-purifier",seconds=10,productivity=true,ingredients={{"ei-holmium-crude-liquor",120,"fluid"}},results={{"holmium-solution",100,"fluid"},{"ei-dirty-water",20,"fluid",ignored=20}}},
  {name="ei-holmium-filtration",category="ei-purifier",seconds=10,productivity=true,ingredients={{"ei-holmium-crude-liquor",120,"fluid"},{"ei-holmium-filter-cartridge",1}},results={{"holmium-solution",120,"fluid"},{"ei-holmium-fouled-cartridge",1,ignored=1}}},
  {name="ei-holmium-filter-manufacture",category="advanced-crafting",seconds=4,ingredients={{"ei-ceramic",2},{"ei-steel-mechanical-parts",1},{"carbon",2}},results={{"ei-holmium-filter-cartridge",1}}},
  {name="ei-holmium-filter-regeneration",category="ei-purifier",seconds=4,ingredients={{"ei-holmium-fouled-cartridge",1},{"carbon",1},{"steam",100,"fluid",temperature=165}},results={{"ei-holmium-filter-cartridge",1},{"ei-dirty-water",9,"fluid"}}},
 },
}
return E
