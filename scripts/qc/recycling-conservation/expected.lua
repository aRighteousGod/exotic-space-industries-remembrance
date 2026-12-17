-- Independent expected units per single recycled item. Fluids have no reverse yield.
return {
    reverses = {
        ["ei-insulated-wire"] = {["copper-cable"]=0.5, ["plastic-bar"]=0.25},
        ["ei-electronic-parts"] = {["ei-cpu"]=1/12, ["advanced-circuit"]=1/3, battery=0.25, ["ei-insulated-wire"]=1/6},
        ["ei-magnet"] = {["ei-neodym-ingot"]=0.75, ["ei-gold-ingot"]=0.5, ["ei-insulated-wire"]=6.25, ["ei-high-energy-crystal"]=0.25},
        ["ei-ceramic"] = {["ei-sand"]=0.375},
        ["electronic-circuit"] = {["ei-semiconductor"]=1/80, ["copper-cable"]=0.25, ["iron-plate"]=0.125},
        ["advanced-circuit"] = {["ei-semiconductor"]=1/16, ["ei-insulated-wire"]=0.5, ["electronic-circuit"]=0.375},
        ["ei-rocket-parts"] = {["ei-rocket-control-unit"]=0.25, ["low-density-structure"]=0.5,
            ["ei-steel-mechanical-parts"]=1.25, ["ei-insulated-wire"]=0.5, ["ei-copper-beam"]=0.25, ["rocket-fuel"]=5},
        ["battery"] = {["ei-crushed-iron"]=1, ["ei-crushed-copper"]=1, ["ei-ceramic"]=0.25},
        ["concrete"] = {["stone-brick"]=0.25, ["ei-slag"]=0.5},
        ["processing-unit"] = {["ei-electronic-parts"]=0.105, ["ei-advanced-semiconductor"]=0.06,
            ["ei-simulation-data"]=0.01, ["ei-crushed-gold"]=0.08},
        ["ei-iron-beam"] = {["iron-plate"]=0.5},
        ["rocket-fuel"] = {["solid-fuel"]=2.5},
    },
    -- Route, primary item, tightest shared ingredient, shipped cap, mathematical break-even.
    routes = {
        {"ei-bio-insulated-wire","ei-insulated-wire","copper-cable",3,1},
        {"ei-bio-electronic-parts","ei-electronic-parts","battery",3,0.6},
        {"ei-bio-magnet","ei-magnet","ei-insulated-wire",3,0.6},
        {"ei-ceramic-water","ei-ceramic","ei-sand",3,3},
        {"ei-green-circuit-waver","electronic-circuit","iron-plate",3,3},
        {"ei-red-circuit-waver","advanced-circuit","ei-insulated-wire",3,3},
        {"ei-rocket-parts-odd-plating","ei-rocket-parts","ei-rocket-control-unit",3,0},
        {"ei-rocket-parts-odd-plating-advanced","ei-rocket-parts","ei-rocket-control-unit",3,0},
        {"iron-stick","ei-iron-beam","iron-plate",3,0},
    }
}
