local B=require("baseline")
local E=require("expected")
local checks,jobs={},{}
local function check(name,ok)
 checks[#checks+1]={name=name,passed=not not ok};assert(ok,name)
end
local function near(a,b)return math.abs(a-b)<1e-9 end
local function contains(values,value)
 for _,v in ipairs(values or {}) do if v==value then return true end end
 return false
end
local function products(recipe)
 local result={}
 for _,p in ipairs(recipe.results or {}) do assert(not result[p.name]);result[p.name]=p end
 return result
end
local function mean(p)
 local shared=p.shared_probability
 return ((p.amount or ((p.amount_min+p.amount_max)/2))+(p.extra_count_fraction or 0))*(p.independent_probability or 1)*(shared and (shared.max-shared.min) or 1)
end
local function same(a,b)
 return a and b and a.type==b.type
  and near(a.amount or a.amount_min or 0,b.amount or b.amount_min or 0)
  and near(a.amount or a.amount_max or 0,b.amount or b.amount_max or 0)
  and near(a.extra_count_fraction or 0,b.extra_count_fraction or 0)
  and near(a.independent_probability or 1,b.independent_probability or 1)
  and near(a.shared_probability and a.shared_probability.min or 0,b.shared_probability and b.shared_probability.min or 0)
  and near(a.shared_probability and a.shared_probability.max or 1,b.shared_probability and b.shared_probability.max or 1)
  and (a.ignored_by_productivity or 0)==(b.ignored_by_productivity or 0)
end
local function expect(recipe,expected)
 local actual,n=products(recipe),0
 for name,value in pairs(expected) do n=n+1;check(recipe.name.."-yield-"..name,actual[name] and near(mean(actual[name]),value)) end
 check(recipe.name.."-product-count",#recipe.results==n)
end
local function secondary_expected(expected,slug)
 for i,find in ipairs(E.secondary[slug] or {}) do expected["ei-"..find]=i==1 and .2 or .1 end
end
local function check_secondary(recipe,slug)
 local actual=products(recipe)
 for i,find in ipairs(E.secondary[slug] or {}) do
  local p=assert(actual["ei-"..find])
  check(recipe.name.."-independent-"..find,p.type=="item" and p.amount==1 and p.independent_probability==(i==1 and .2 or .1)
   and not p.shared_probability and not p.amount_min and not p.amount_max and not p.extra_count_fraction)
 end
end
local F=1.33
local outer={
 {"seized-drive-unit",{"gear-cassette","winding-pack","structural-cage"}},
 {"burnt-storm-regulator",{"power-cradle","winding-pack","structural-cage"}},
 {"crushed-control-cabinet",{"logic-rack","winding-pack","structural-cage"}},
 {"buckled-traverse-carriage",{"gear-cassette","lattice-cartridge","structural-cage"}},
 {"stalled-pneumatic-controller",{"pressure-sequencer","gear-cassette","winding-pack"}},
}
local credits={
 ["gear-cassette"]={7*F/18,7*F/18,7*F/18},["winding-pack"]={0,F/5,0},
 ["power-cradle"]={2*F,9*F/4,0},["logic-rack"]={11*F/6,23*F/3,0},
 ["structural-cage"]={21*F/31,12*F/31,12*F/31},["lattice-cartridge"]={0,5*F,F/2},
 ["pressure-sequencer"]={11,5,3},["iron-scrap"]={1,0,0},["steel-scrap"]={0,0,1},
}
local inner={
 ["gear-cassette"]={["ei-iron-mechanical-parts"]=140*F/180,["ei-copper-mechanical-parts"]=140*F/180,["ei-steel-mechanical-parts"]=140*F/180},
 ["winding-pack"]={["copper-cable"]=40*F/300,["ei-insulated-wire"]=40*F/300},
 ["power-cradle"]={battery=F,["ei-electron-tube"]=F/2},
 ["logic-rack"]={["electronic-circuit"]=80*F/60,["advanced-circuit"]=F,["ei-electronic-parts"]=15*F/60,["ei-module-part"]=40*F/60},
 ["structural-cage"]={["ei-iron-beam"]=80*F/310,["ei-copper-beam"]=60*F/310,["ei-steel-beam"]=40*F/310,["ei-iron-scrap"]=50*F/310,["ei-steel-scrap"]=40*F/310,concrete=100*F/310},
 ["lattice-cartridge"]={["low-density-structure"]=F/4},["pressure-sequencer"]={["rp-steam-soul"]=1,["rp-steam-calculator"]=1},
}
local outer_set={}
for _,row in ipairs(outer) do
 local expected,vector={},{0,0,0};outer_set[row[1]]=true
 for _,child in ipairs(row[2]) do expected["ei-"..child]=1;for i=1,3 do vector[i]=vector[i]+credits[child][i] end end
 credits[row[1]]=vector;inner[row[1]]=expected
 if row[1]=="seized-drive-unit" then expected["ei-damaged-magnet-core"]=.015 end
 secondary_expected(expected,row[1])
end
for slug,expected in pairs(inner) do
 local item="ei-"..slug;check(item.."-exists",data.raw.item[item]~=nil)
 for _,manual in ipairs({false,true}) do
  local r=assert(data.raw.recipe[item..(manual and "-dismantling" or "-recycling")]);expect(r,expected)
  check_secondary(r,slug)
  check(r.name.."-input",#r.ingredients==1 and r.ingredients[1].name==item and r.ingredients[1].amount==1)
  check(r.name.."-category",#r.categories==1 and r.categories[1]==(manual and "ei-salvage-handcraft" or "recycling"))
  check(r.name.."-policies",r.auto_recycle==false and r.allow_productivity==false and r.allow_decomposition==false)
  check(r.name.."-quality",r.allow_quality==not manual)
  check(r.name.."-unlock-display",r.hide_from_bonus_gui==manual)
  check(r.name.."-duration",near(r.energy_required,(outer_set[slug] and .5 or .25)*(manual and 4 or 1)))
  check(r.name.."-research-gated",r.enabled==false)
 end
end
local metals={"iron-plate","copper-plate","steel-plate"}
for i,metal in ipairs({"iron","copper","steel"}) do
 for _,form in ipairs({{"beam",2},{"mechanical-parts",.5}}) do local v={0,0,0};v[i]=form[2];credits[metal.."-"..form[1]]=v end
end
local count=0
for slug,vector in pairs(credits) do
 local item="ei-"..slug;local r=assert(data.raw.recipe["ei-reclaim-"..slug])
 local rate=outer_set[slug] and .5 or (inner[slug] and .66 or .75)
 local expected,sum={},0
 for i,v in ipairs(vector) do sum=sum+v;if v>0 then expected[metals[i]]=v*rate end end
 if outer_set[slug] then expected["ei-slag"]=1 end
 expect(r,expected)
 check(r.name.."-input",#r.ingredients==1 and r.ingredients[1].name==item and r.ingredients[1].amount==1)
 check(r.name.."-duration",near(r.energy_required,math.max(1,sum)))
 check(r.name.."-category",#r.categories==1 and r.categories[1]=="ei-reclamation")
 check(r.name.."-policies",r.allow_quality==false and r.allow_productivity==false and r.auto_recycle==false and r.can_set_quality==true)
 check(r.name.."-portable",not r.surface_conditions or #r.surface_conditions==0)
 jobs[#jobs+1]={input=item,recipe=r.name,expected=expected};count=count+1
end
check("twenty-reclaim-inputs",count==20)
count=0
for _,r in pairs(data.raw.recipe) do if contains(r.categories,"ei-reclamation") then count=count+1 end end
check("no-extra-reclamation-recipes",count==20)
for _,metal in ipairs({"iron","steel"}) do
 local r=assert(data.raw.recipe["ei-"..metal.."-scrap-melting"])
 check(r.name.."-shared-category",#r.categories==1 and r.categories[1]=="ei-arc-furnace")
 check(r.name.."-output",#r.results==1 and r.results[1].type=="fluid" and r.results[1].name=="ei-molten-"..metal and r.results[1].amount==10 and r.results[1].temperature==900)
 check(r.name.."-no-bonuses",r.allow_productivity==false and r.allow_quality==false)
end
local machine=assert(data.raw.furnace["ei-reclamation-furnace"])
check("reclaimer-category",#machine.crafting_categories==1 and machine.crafting_categories[1]=="ei-reclamation")
check("reclaimer-slots",machine.source_inventory_size==1 and machine.result_inventory_size==4 and machine.module_slots==2)
check("reclaimer-module-policy",contains(machine.allowed_effects,"speed") and not contains(machine.allowed_effects,"quality") and not contains(machine.allowed_effects,"productivity"))
check("reclaimer-no-fluids",not machine.fluid_boxes or #machine.fluid_boxes==0)
local craft=data.raw.recipe["ei-reclamation-furnace"]
check("fulgora-manufacturing",craft.surface_conditions[1].property=="magnetic-field" and craft.surface_conditions[1].min==99)
local special={["ei-scrap-asteroid-chunk"]=true,["ei-worm-torn-relay-core"]=true}
local mode=settings.startup["ei-scrap-recycling-mode"].value
for name,weights in pairs(E.sources) do
 local r,before=data.raw.recipe[name],B[name];local now,old=products(r),products(before)
 -- The historical oracle stays intact; direct asteroid neodymium was retired in both modes.
 local retired=old["ei-crushed-neodym"] and 1 or 0
 old["ei-crushed-neodym"]=nil
 check(name.."-no-direct-neodymium",not now["ei-crushed-neodym"])
 if mode=="original" then
  check(name.."-original-product-count",#r.results==#before.results-retired)
  for item,p in pairs(old) do check(name.."-original-"..item,same(now[item],p)) end
 else
  local wanted,upper={},0
  for item,p in pairs(old) do if special[item] then wanted[item]=true;check(name.."-retains-"..item,same(now[item],p)) end end
  for i,w in ipairs(weights) do if w>0 then
   local item="ei-"..E.pool[i];local p=assert(now[item]);wanted[item]=true
   check(name.."-pool-"..item,near(mean(p),w/100) and p.amount==1 and (p.extra_count_fraction or 0)==0 and (p.independent_probability or 1)==1)
   check(name.."-contiguous-"..item,p.shared_probability and near(p.shared_probability.min,upper) and near(p.shared_probability.max,upper+w/100))
   check(name.."-productive-"..item,(p.ignored_by_productivity or 0)==0)
   upper=upper+w/100
  end end
  check(name.."-exclusive-total",near(upper,1))
  for item in pairs(now) do check(name.."-allowed-"..item,wanted[item]) end
  for _,item in ipairs({"ice","stone","ei-slag","holmium-ore","solid-fuel"}) do check(name.."-no-direct-"..item,not now[item]) end
 end
 check(name.."-duration-preserved",near(r.energy_required,before.energy_required))
end
local function unlocked_by(name,technology)
 local count,owner=0,nil
 for tech,t in pairs(data.raw.technology) do for _,e in ipairs(t.effects or {}) do
  if e.type=="unlock-recipe" and e.recipe==name then count=count+1;owner=tech end
 end end
 return count==1 and owner==technology
end
local utility_outer={}
for _,row in ipairs(E.outer) do
 utility_outer[row[1]]=true
 for _,manual in ipairs({false,true}) do
  local name="ei-"..row[1]..(manual and "-dismantling" or "-recycling")
  local r=assert(data.raw.recipe[name]);local expected={["ei-"..row[2]]=1}
  if row[1]=="fractured-field-assembly" then expected["ei-damaged-magnet-core"]=.15 end
  secondary_expected(expected,row[1])
  expect(r,expected)
  check_secondary(r,row[1])
  check(name.."-input",#r.ingredients==1 and r.ingredients[1].name=="ei-"..row[1] and r.ingredients[1].amount==1)
  check(name.."-policy",not r.allow_productivity and r.auto_recycle==false and r.allow_decomposition==false and r.allow_quality==not manual)
  check(name.."-route",#r.categories==1 and r.categories[1]==(manual and "ei-salvage-handcraft" or "recycling"))
  check(name.."-duration",near(r.energy_required,manual and 2 or .5))
  check(name.."-unlock",r.enabled==false and unlocked_by(name,"recycling"))
  check(name.."-unlock-display",r.hide_from_bonus_gui==manual)
 end
end
for _,slug in ipairs(E.items) do
 local item=assert(data.raw.item["ei-"..slug])
 check(slug.."-nonfuel",not item.fuel_value and not item.fuel_category)
 check(slug.."-no-auto-recycle",item.auto_recycle==false)
 check(slug.."-icon",item.icon_size==128 and item.icon_mipmaps==3)
 check(slug.."-stack",item.stack_size==(utility_outer[slug] and 50 or (slug=="fused-refractory-rubble" and 200 or 100)))
 if not utility_outer[slug] and slug~="fouled-steel-mesh" then check(slug.."-no-shortcut",not data.raw.recipe["ei-"..slug.."-recycling"]) end
end
check("thirty-six-salvage-items",#E.items+14==36)
check("forty-one-salvage-items",#E.items+14+#E.holmium.items==41)
for _,slug in ipairs(E.pool) do
 if slug~="fused-refractory-rubble" then
  local machine=products(assert(data.raw.recipe["ei-"..slug.."-recycling"]))
  local manual=products(assert(data.raw.recipe["ei-"..slug.."-dismantling"]))
  for name,p in pairs(machine) do check(slug.."-hand-parity-"..name,same(p,manual[name])) end
 end
end
local utility_jobs={}
local find_set={};for _,slug in ipairs(E.finds) do find_set["ei-"..slug]=true end
local machines={["ei-crushing"]="ei-crusher",["ei-purifier"]="ei-purifier",chemistry="chemical-plant",["advanced-crafting"]="assembling-machine-2",crafting="assembling-machine-2",["ei-arc-furnace"]="ei-arc-furnace",recycling="recycler"}
for _,row in ipairs(E.recipes) do
 local name="ei-"..row[1];local r=assert(data.raw.recipe[name]);local expected,has_solid={},false
 local job={recipe=name,machine=machines[row[2]],seconds=row[3],ingredients={},results={},technology=row[7] or "recycling"}
 for _,p in ipairs(row[5]) do
  expected[p[1]]=p[2];has_solid=has_solid or p[3]~="fluid"
  job.results[#job.results+1]={name=p[1],amount=p[2],type=p[3] or "item"}
  if p[4] then check(name.."-temperature-"..p[1],products(r)[p[1]].temperature==p[4]) end
 end
 if row[1]=="fused-refractory-rubble-sorting" then
  secondary_expected(expected,"fused-refractory-rubble");check_secondary(r,"fused-refractory-rubble")
  job.results[#job.results+1]={name="ei-scored-glass-scrap",amount=.2,type="item"}
  job.results[#job.results+1]={name="ei-cracked-ceramic-spacers",amount=.1,type="item"}
 end
 expect(r,expected)
 check(name.."-ingredient-count",#r.ingredients==#row[4])
 for i,p in ipairs(row[4]) do
  local actual=r.ingredients[i]
  check(name.."-ingredient-"..i,actual.name==p[1] and actual.amount==p[2] and actual.type==(p[3] or "item"))
  job.ingredients[#job.ingredients+1]={name=p[1],amount=p[2],type=p[3] or "item"}
 end
 check(name.."-policy",r.auto_recycle==false and r.allow_decomposition==false and r.allow_productivity==(row[6] or false))
 check(name.."-quality",r.allow_quality==(has_solid and row[8]~=false))
 check(name.."-route",contains(r.categories,row[2]) and #r.categories==(row[8]==false and 2 or 1))
 if row[8]==false then check(name.."-electronics",contains(r.categories,"ei-electronics") and r.can_set_quality) end
 check(name.."-duration",near(r.energy_required,row[3]))
 check(name.."-unlock",r.enabled==false and unlocked_by(name,job.technology))
 local machine=data.raw["assembling-machine"][job.machine] or data.raw.furnace[job.machine]
 check(name.."-machine",machine and contains(machine.crafting_categories,row[2]))
 if row[2]=="ei-arc-furnace" then
  local plasma=data.raw["assembling-machine"]["ei-plasma-heater"] or data.raw.furnace["ei-plasma-heater"]
  check(name.."-plasma-machine",plasma and contains(plasma.crafting_categories,row[2]))
 end
 for _,p in ipairs(r.results) do
  if find_set[r.ingredients[1].name] then
   if row[1]=="fouled-steel-mesh-recycling" then
    check(name.."-single-roll",p.amount==1 and p.independent_probability==.5 and not p.shared_probability and not p.extra_count_fraction and not p.amount_min and not p.amount_max)
   else
    check(name.."-guaranteed-"..p.name,not p.independent_probability and not p.shared_probability and not p.extra_count_fraction and not p.amount_min and not p.amount_max)
   end
   check(name.."-forward-only-"..p.name,not find_set[p.name] and not contains(E.pool,p.name:gsub("^ei%-","")))
  end
  check(name.."-productivity-residue-"..p.name,(p.ignored_by_productivity or 0)==((row[1]=="waterlogged-mineral-felt-water" and p.name=="ei-fused-refractory-rubble") and 1 or 0))
  if p.type=="item" then check(name.."-fraction",p.amount and p.amount==math.floor(p.amount) and not p.amount_min and not p.amount_max) end
 end
 job.quality=has_solid;utility_jobs[#utility_jobs+1]=job
end
-- Compose authored chains, including felt residue and existing ice/oil endpoints.
local function yield_of(recipe,item)
 return mean(assert(products(assert(data.raw.recipe["ei-"..recipe]))[item]))
end
local function ratio(recipe,input,output)
 local r=assert(data.raw.recipe[recipe]);local amount
 for _,p in ipairs(r.ingredients) do if p.name==input then amount=p.amount end end
 return mean(assert(products(r)[output]))/assert(amount)
end
if mode=="complex" then
 for source,wanted in pairs(E.totals) do
  local pool=products(data.raw.recipe[source])
  local function arrivals(slug)return pool["ei-"..slug] and mean(pool["ei-"..slug])*1000 or 0 end
  local field=arrivals("fractured-field-assembly")
  local felt=arrivals("ruptured-insulation-pack")
  local rubble=arrivals("fused-refractory-rubble")+felt/10*yield_of("waterlogged-mineral-felt-water","ei-fused-refractory-rubble")
  local reserve=arrivals("sealed-reserve-fuel-cartridge")
  local values={
   concentrate=field/2*yield_of("magnetic-fines-washing","ei-holmium-concentrate"),
   water=arrivals("sealed-coolant-cassette")*yield_of("saturated-ceramic-wick-water","water")+felt/10*yield_of("waterlogged-mineral-felt-water","water")+arrivals("damaged-cold-store-cartridge")/2*yield_of("frozen-core-crushing","ice")*ratio("ice-melting","ice","water"),
   stone=rubble/5*yield_of("fused-refractory-rubble-sorting","stone"),
   slag=rubble/5*yield_of("fused-refractory-rubble-sorting","ei-slag"),
   fuel=arrivals("clogged-fuel-filter-drum")*yield_of("pitch-soaked-filter-cake-extraction","ei-residual-oil")*ratio("ei-solid-fuel-residual-oil","ei-residual-oil","solid-fuel")+reserve/5*yield_of("stabilized-fuel-cake-compaction","solid-fuel"),
   cores=arrivals("seized-drive-unit")*.015+field*.15,
   honeycomb_iron=arrivals("damaged-cold-store-cartridge")/2*yield_of("frozen-core-crushing","ei-iron-scrap"),
  }
  values.net_water=values.water-field-reserve
  for key,target in pairs(wanted) do check(source.."-composed-"..key,near(values[key],target)) end
  local finds={}
  for _,slug in ipairs(E.pool) do
   local batches=slug=="fused-refractory-rubble" and rubble/5 or arrivals(slug)
   local recipe=slug=="fused-refractory-rubble" and "ei-fused-refractory-rubble-sorting" or "ei-"..slug.."-recycling"
   for _,find in ipairs(E.secondary[slug]) do
    finds[find]=(finds[find] or 0)+batches*mean(products(data.raw.recipe[recipe])["ei-"..find])
   end
  end
  local endpoints={
   finds["fused-contact-strips"]*ratio("ei-fused-contact-strips-melting","ei-fused-contact-strips","ei-molten-copper")*ratio("ei-cast-copper-ingot","ei-molten-copper","copper-plate"),
   finds["scored-glass-scrap"]*ratio("ei-scored-glass-scrap-melting","ei-scored-glass-scrap","ei-molten-glass")*ratio("ei-cast-glass","ei-molten-glass","ei-glass"),
   finds["cracked-ceramic-spacers"]*ratio("ei-cracked-ceramic-spacers-washing","ei-cracked-ceramic-spacers","ei-ceramic"),
   finds["carbonized-sealant"]*ratio("ei-carbonized-sealant-recovery","ei-carbonized-sealant","plastic-bar"),
   finds["spent-carbon-media"]*ratio("ei-spent-carbon-media-washing","ei-spent-carbon-media","carbon"),
   finds["fouled-steel-mesh"]*ratio("ei-fouled-steel-mesh-recycling","ei-fouled-steel-mesh","ei-steel-scrap"),
   finds["cracked-ceramic-spacers"]+finds["carbonized-sealant"]+finds["spent-carbon-media"],
  }
  for i,target in ipairs(E.secondary_totals[source]) do check(source.."-secondary-composed-"..i,near(endpoints[i],target)) end
 end
end
-- Holmium has fluid-first recipes, steam bounds and excluded reusable products.
for _,slug in ipairs(E.holmium.items) do
 local item=assert(data.raw.item["ei-"..slug])
 check(slug.."-item-policy",item.auto_recycle==false and not item.fuel_value)
 check(slug.."-no-reverse",not data.raw.recipe["ei-"..slug.."-recycling"])
 check(slug.."-no-reclamation",not data.raw.recipe["ei-reclaim-"..slug])
end
for _,slug in ipairs(E.holmium.fluids) do check(slug.."-fluid",data.raw.fluid["ei-"..slug]~=nil) end
for _,row in ipairs(E.holmium.recipes) do
 local r=assert(data.raw.recipe[row.name]);local expected={}
 local job={recipe=row.name,machine=machines[row.category],seconds=row.seconds,technology=row.technology or "holmium-processing",ingredients={},results={},quality=false}
 check(row.name.."-policy",r.enabled==false and r.auto_recycle==false and r.allow_decomposition==false and r.allow_quality==false and r.allow_productivity==(row.productivity or false))
 check(row.name.."-category",#r.categories==1 and r.categories[1]==row.category)
 check(row.name.."-time",near(r.energy_required,row.seconds))
 check(row.name.."-unlock",unlocked_by(row.name,job.technology))
 check(row.name.."-input-count",#r.ingredients==#row.ingredients)
 local input_fluids,output_fluids=0,0
 for i,p in ipairs(row.ingredients) do
  local a=r.ingredients[i];local kind=p[3] or "item"
  check(row.name.."-input-"..i,a.name==p[1] and a.type==kind and near(a.amount,p[2]) and a.minimum_temperature==p.temperature)
  if kind=="fluid" then input_fluids=input_fluids+1 end
  job.ingredients[#job.ingredients+1]={name=p[1],amount=p[2],type=kind,temperature=p.temperature}
 end
 local actual=products(r)
 for _,p in ipairs(row.results) do
  local a=assert(actual[p[1]]);local kind=p[3] or "item"
  expected[p[1]]=p[2]*(p.probability or 1)
  check(row.name.."-output-"..p[1],a.type==kind and a.amount==p[2] and a.independent_probability==p.probability and not a.shared_probability and not a.extra_count_fraction and not a.amount_min and not a.amount_max and (a.ignored_by_productivity or 0)==(p.ignored or 0))
  if kind=="fluid" then output_fluids=output_fluids+1 end
  job.results[#job.results+1]={name=p[1],amount=expected[p[1]],type=kind}
 end
 expect(r,expected)
 local machine=assert(data.raw["assembling-machine"][job.machine] or data.raw.furnace[job.machine])
 check(row.name.."-machine",contains(machine.crafting_categories,row.category))
 local inputs,outputs=0,0
 for _,box in ipairs(machine.fluid_boxes or {}) do
  if box.production_type=="input" then inputs=inputs+1 elseif box.production_type=="output" then outputs=outputs+1 end
 end
 check(row.name.."-fluid-capacity",input_fluids<=inputs and output_fluids<=outputs)
 utility_jobs[#utility_jobs+1]=job
end
local thermal=data.raw.recipe["ei-holmium-thermal-conditioning"]
for _,name in ipairs({"ei-arc-furnace","ei-plasma-heater"}) do
 local furnace=assert(data.raw.furnace[name])
 check(name.."-holmium-conditioning",contains(furnace.crafting_categories,thermal.categories[1]) and furnace.source_inventory_size>=1 and furnace.result_inventory_size>=1)
end
local technology=data.raw.technology["holmium-processing"]
if settings.startup["ei-no-triggers"].value then
 check("holmium-science-research",technology.research_trigger==nil and technology.unit~=nil)
else
 local trigger=technology.research_trigger
 check("holmium-concentrate-trigger",trigger and trigger.type=="craft-item" and trigger.item=="ei-holmium-concentrate" and trigger.count==1 and technology.unit==nil)
end
local concentration=ratio("ei-holmium-flotation","ei-holmium-conditioned-pulp","ei-holmium-concentrate")*10
local raw=ratio("ei-holmium-leaching","ei-holmium-concentrate","ei-holmium-crude-liquor")
local hot=ratio("ei-holmium-conditioned-leaching","ei-holmium-conditioned-concentrate","ei-holmium-crude-liquor")
local basic=ratio("holmium-solution","ei-holmium-crude-liquor","holmium-solution")
local filtered=ratio("ei-holmium-filtration","ei-holmium-crude-liquor","holmium-solution")
for index,value in ipairs({raw*basic,raw*filtered,hot*basic,hot*filtered}) do
 check("holmium-concentrate-yield-"..index,near(value,({62.5,75,78.125,93.75})[index]))
 check("holmium-ore-yield-"..index,near(value*concentration,({50,60,62.5,75})[index]))
end
check("holmium-cartridge-conservation",mean(products(data.raw.recipe["ei-holmium-filtration"])["ei-holmium-fouled-cartridge"])==1 and mean(products(data.raw.recipe["ei-holmium-filter-regeneration"])["ei-holmium-filter-cartridge"])==1)
table.sort(jobs,function(a,b)return a.input<b.input end)
data:extend{{type="mod-data",name="esir-qc-scrap-recycling",data={checks=checks,jobs=jobs,utility_jobs=utility_jobs,mode=mode}}}
