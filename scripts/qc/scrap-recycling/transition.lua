local support=require("support")
local E=require("expected")
local retained_items={}
for _,slug in ipairs(E.items) do retained_items[#retained_items+1]=slug end
for _,slug in ipairs(E.holmium.items) do retained_items[#retained_items+1]=slug end
local checks={}
local function check(name,ok)
 checks[#checks+1]={name=name,passed=not not ok};assert(ok,name)
end
local function startup()
 local values={};for name,setting in pairs(settings.startup) do values[name]=setting.value end;return values
end
local function equal(a,b)
 if type(a)~=type(b) then return false end
 if type(a)~="table" then return a==b end
 for key,value in pairs(a) do if not equal(value,b[key]) then return false end end
 for key in pairs(b) do if a[key]==nil then return false end end
 return true
end
local function signature(inventory)
 local rows={};for _,v in ipairs(inventory.get_contents()) do rows[#rows+1]=v.name..":"..v.quality..":"..v.count end
 table.sort(rows);return table.concat(rows,"|")
end
local function poll(tick)
 local state=storage.scrap_transition_qc
 if support.phase()=="candidate" then
  if not state then
   local force=game.create_force("scrap-transition-qc")
   for _,name in ipairs({"recycling","holmium-processing","ei-arc-furnace","ei-neodym-refining","ei-neodymium-magnet"}) do force.technologies[name].researched=true end
   if script.active_mods.quality then force.technologies["quality-module"].researched=true end
   local surface=game.create_surface("scrap-transition-qc",{width=64,height=64})
   surface.request_to_generate_chunks({0,0},1);surface.force_generate_chunk_requests()
   for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
   local tiles={};for x=-20,20 do for y=-20,20 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
   local chest=assert(surface.create_entity{name="ei-2x2-container",position={0,0},force=force})
   local retained={{"iron-plate",123},{"steel-plate",37},{"ei-gear-cassette",5},{"ei-iron-scrap",7}}
   for _,slug in ipairs(retained_items) do retained[#retained+1]={"ei-"..slug,3} end
   local required_slots=0
   for _,row in ipairs(retained) do
    local item=prototypes.item[row[1]]
    if item then required_slots=required_slots+math.ceil(row[2]/item.stack_size) end
   end
   check("retention-capacity",#chest.get_inventory(defines.inventory.chest)>=required_slots)
   check("seed-iron",chest.insert{name="iron-plate",count=123}==123)
   check("seed-steel",chest.insert{name="steel-plate",count=37}==37)
   local quality=script.active_mods.quality and "rare" or "normal"
   if prototypes.item["ei-gear-cassette"] then
    check("seed-cassette",chest.insert{name="ei-gear-cassette",count=5,quality=quality}==5)
    check("seed-metal",chest.insert{name="ei-iron-scrap",count=7,quality=quality}==7)
   end
   local recycler=assert(surface.create_entity{name="recycler",position={8,0},force=force});recycler.disabled_by_script=true
   for _,slug in ipairs(retained_items) do if prototypes.item["ei-"..slug] then check("seed-utility-"..slug,chest.insert{name="ei-"..slug,count=3,quality=quality}==3) end end
   check("seed-recycler",recycler.get_inventory(defines.inventory.crafter_input).insert{name="scrap",count=9}==9)
   local reclaimer
   if prototypes.entity["ei-reclamation-furnace"] then
    reclaimer=assert(surface.create_entity{name="ei-reclamation-furnace",position={-8,0},force=force});reclaimer.disabled_by_script=true
    check("seed-reclaimer",reclaimer.get_inventory(defines.inventory.crafter_input).insert{name="ei-gear-cassette",count=3,quality=quality}==3)
   end
   state={force=force,unresearched=game.create_force("scrap-unresearched-qc"),chest=chest,recycler=recycler,reclaimer=reclaimer,start=tick,startup=startup()}
   storage.scrap_transition_qc=state;return {complete=false}
  end
  if tick-state.start<120 then return {complete=false} end
  state.research={};for name,tech in pairs(state.force.technologies) do state.research[name]=tech.researched end
  state.chest_signature=signature(state.chest.get_inventory(defines.inventory.chest))
  state.recycler_signature=signature(state.recycler.get_inventory(defines.inventory.crafter_input));state.recycler_unit=state.recycler.unit_number
  if state.reclaimer then state.reclaimer_unit=state.reclaimer.unit_number;state.reclaimer_signature=signature(state.reclaimer.get_inventory(defines.inventory.crafter_input)) end
  state.ready=true
  check("before-research",state.research.recycling and state.research["holmium-processing"] and state.research["ei-arc-furnace"])
  local source=support.config.parameters.source_mode
  if support.config.parameters.pre_utility then
   check("pre-utility-old-salvage",prototypes.item["ei-gear-cassette"]~=nil)
   check("pre-utility-no-new-items",prototypes.item["ei-magnetic-fines"]==nil)
  end
  if source==nil then
   check("legacy-no-item",prototypes.item["ei-seized-drive-unit"]==nil)
   check("legacy-no-machine",prototypes.entity["ei-reclamation-furnace"]==nil)
   check("legacy-no-recipe",prototypes.recipe["ei-reclaim-gear-cassette"]==nil)
  end
  check("before-mode",source==nil and settings.startup["ei-scrap-recycling-mode"]==nil or source~=nil and settings.startup["ei-scrap-recycling-mode"].value==source)
  return {complete=true,checks=checks}
 end
 check("saved-fixture",state and state.ready)
 local mode=settings.startup["ei-scrap-recycling-mode"].value
 check("target-mode",mode==support.config.parameters.target_mode)
 local now=startup()
 for name,value in pairs(state.startup) do if name~="ei-scrap-recycling-mode" then check("startup-"..name,equal(now[name],value)) end end
 for name,value in pairs(state.research) do check("research-"..name,state.force.technologies[name].researched==value) end
 check("old-inventory",signature(state.chest.get_inventory(defines.inventory.chest))==state.chest_signature)
 check("recycler-identity",state.recycler.valid and state.recycler.unit_number==state.recycler_unit)
 check("recycler-input",signature(state.recycler.get_inventory(defines.inventory.crafter_input))==state.recycler_signature)
 if state.reclaimer then
  check("reclaimer-identity",state.reclaimer.valid and state.reclaimer.unit_number==state.reclaimer_unit)
  check("salvage-input",signature(state.reclaimer.get_inventory(defines.inventory.crafter_input))==state.reclaimer_signature)
 end
 check("machine-unlocked-natively",state.force.recipes["ei-reclamation-furnace"].enabled)
 check("unresearched-machine-locked",not state.unresearched.recipes["ei-reclamation-furnace"].enabled)
 local count=0
 for name,recipe in pairs(state.force.recipes) do if name:match("^ei%-reclaim%-") then
  count=count+1;check("unlock-"..name,recipe.enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled)
 end end
 check("twenty-reclaim-unlocks",count==20)
 for _,slug in ipairs({"seized-drive-unit","burnt-storm-regulator","crushed-control-cabinet","buckled-traverse-carriage","stalled-pneumatic-controller","gear-cassette","winding-pack","power-cradle","logic-rack","structural-cage","lattice-cartridge","pressure-sequencer"}) do
  for _,suffix in ipairs({"-recycling","-dismantling"}) do local name="ei-"..slug..suffix;check("unlock-"..name,state.force.recipes[name].enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled) end
 end
 for _,metal in ipairs({"iron","steel"}) do local name="ei-"..metal.."-scrap-melting";check("unlock-"..name,state.force.recipes[name].enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled) end
 for _,row in ipairs(E.outer) do for _,suffix in ipairs({"-recycling","-dismantling"}) do
  local name="ei-"..row[1]..suffix;check("unlock-"..name,state.force.recipes[name].enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled)
 end end
 for _,row in ipairs(E.recipes) do
  local name="ei-"..row[1];check("unlock-"..name,state.force.recipes[name].enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled)
 end
 for _,row in ipairs(E.holmium.recipes) do
  local name=row.name;check("unlock-"..name,state.force.recipes[name].enabled);check("locked-"..name,not state.unresearched.recipes[name].enabled)
 end
 for _,name in ipairs({"scrap-recycling","ei-scrap-asteroid-crushing","ei-advanced-scrap-asteroid-crushing"}) do
  local salvage=false
  for _,p in ipairs(prototypes.recipe[name].products) do if p.name=="ei-stalled-pneumatic-controller" then salvage=true end end
  check("source-mode-"..name,salvage==(mode=="complex"))
 end
 return {complete=true,checks=checks}
end
return {poll=poll}
