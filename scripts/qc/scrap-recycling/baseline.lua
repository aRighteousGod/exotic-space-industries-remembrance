-- Native 2.1.24 pre-feature capture, run 71bede6dc74746ffb6bb5d58f251ab4b.
-- Dump SHA256 517241effce6d680b27d43810e7fd47342860ddbcea90dbd8b2ba55cea861ecb.
-- This compact independent oracle preserves the effective historical aliasing.
local rows={
 {"ei-iron-mechanical-parts",.07},{"ei-copper-mechanical-parts",.07},{"ei-steel-mechanical-parts",.07},
 {"ei-iron-beam",.04},{"ei-copper-beam",.03},{"ei-steel-beam",.02},
 {"steel-plate",.02},{"iron-plate",.025},{"concrete",.05},{"ice",.06},{"battery",.04},
 {"stone",.025},{"ei-slag",.02},{"electronic-circuit",.04},{"advanced-circuit",.03},
 {"ei-electronic-parts",.03},{"copper-cable",.02},{"ei-electron-tube",.02},{"ei-insulated-wire",.02},
 {"low-density-structure",.01},{"holmium-ore",.01},{"rp-steam-soul",.005},{"rp-steam-calculator",.005},
 {"ei-module-part",.02},
}
local exclusions={
 ["scrap-recycling"]={},
 ["ei-scrap-asteroid-crushing"]={["ei-electronic-parts"]=true,["low-density-structure"]=true,["holmium-ore"]=true},
 ["ei-advanced-scrap-asteroid-crushing"]={stone=true,ice=true,["advanced-circuit"]=true},
}
local single={["ei-electronic-parts"]=true,["low-density-structure"]=true,["holmium-ore"]=true}
local baseline={}
for name, excluded in pairs(exclusions) do
 local r={name=name,energy_required=name=="scrap-recycling" and .2 or 2,results={}}
 for _,row in ipairs(rows) do
  if not excluded[row[1]] then r.results[#r.results+1]={type="item",name=row[1],amount_min=0,
   amount_max=name=="scrap-recycling" and single[row[1]] and 1 or 4,independent_probability=row[2]} end
 end
 if name~="scrap-recycling" then
  local advanced=name=="ei-advanced-scrap-asteroid-crushing"
  for _,row in ipairs({{"ei-crushed-neodym",advanced and .004 or .001},
   {"ei-scrap-asteroid-chunk",advanced and .05 or .2},{"ei-worm-torn-relay-core",advanced and .04 or .02}}) do
   r.results[#r.results+1]={type="item",name=row[1],amount=1,independent_probability=row[2]}
  end
 end
 baseline[name]=r
end
return baseline
