local support=require("support")
local utility=require("utility-runtime")
local pool=require("pool-runtime")
local checks={}
local N=8
local function check(name,ok,detail)
 checks[#checks+1]={name=name,passed=not not ok,detail=detail and tostring(detail)};assert(ok,name..(detail and ": "..tostring(detail) or ""))
end
local function near(a,b)return math.abs(a-b)<.0001 end
local function signature(entity)
 local rows={}
 for _,v in ipairs(entity.get_output_inventory().get_contents()) do rows[#rows+1]=v.name..":"..v.quality..":"..v.count end
 table.sort(rows);return table.concat(rows,"|")
end
local function validate_output(job)
 local seen={}
 for _,v in ipairs(job.entity.get_output_inventory().get_contents()) do
  check(job.id.."-output-quality-"..v.name,v.quality==job.quality)
  check(job.id.."-allowed-output-"..v.name,job.expected[v.name]~=nil);seen[v.name]=(seen[v.name] or 0)+v.count
 end
 for name,value in pairs(job.expected) do
  local count=seen[name] or 0
  check(job.id.."-native-count-"..name,count>=math.floor(value+1e-9)*N and count<=math.ceil(value-1e-9)*N,count)
 end
end
local function poll(tick)
 local state=storage.scrap_recycling_qc
 if support.phase()=="reload" then
  check("saved-fixture",state and state.complete)
  for _,job in ipairs(state.jobs) do
   check(job.id.."-entity-retained",job.entity.valid and job.entity.unit_number==job.unit)
   check(job.id.."-products-retained",job.entity.products_finished==N)
   check(job.id.."-output-retained",signature(job.entity)==job.signature)
   check(job.id.."-unlock-retained",state.force.recipes[job.recipe].enabled)
  end
  for _,job in ipairs(state.melting) do check(job.id.."-melt-retained",job.entity.valid and job.entity.products_finished==1 and near(job.entity.get_fluid_count(job.fluid),10)) end
  utility.reload(state.utilities,check)
  pool.reload(state.pool,check)
  return {complete=true,checks=checks}
 end
 if not state then
  -- Private checkpoint server: advance the same simulation ticks without a
  -- wall-clock wait. This suite makes no performance or physical-input claim.
  if support.config.checkpoint then game.speed=32 end
  local data=prototypes.mod_data["esir-qc-scrap-recycling"].data
  for _,row in ipairs(data.checks) do checks[#checks+1]=row end
  check("actual-startup-mode",settings.startup["ei-scrap-recycling-mode"].value==support.config.parameters.scrap_mode)
  local force=game.create_force("scrap-recycling-qc")
  for _,row in ipairs(data.jobs) do check(row.recipe.."-locked-before-research",not force.recipes[row.recipe].enabled) end
  for _,name in ipairs({"recycling","holmium-processing","ei-arc-furnace"}) do force.technologies[name].researched=true end
  local qualities={"normal"}
  if script.active_mods.quality then force.technologies["quality-module"].researched=true;qualities[#qualities+1]="rare" end
  local surface=game.create_surface("scrap-recycling-qc",{width=160,height=120})
  surface.request_to_generate_chunks({0,0},3);surface.force_generate_chunk_requests()
  for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
  local tiles={}
  for x=-75,75 do for y=-50,50 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
  surface.set_tiles(tiles)
  state={force=force,start=tick,jobs={},melting={}};storage.scrap_recycling_qc=state
  state.utilities=utility.start(data.utility_jobs,tick,check)
  state.pool=pool.start(tick,check)
  local index=0
  for _,quality in ipairs(qualities) do for _,row in ipairs(data.jobs) do
   local entity=assert(surface.create_entity{name="ei-reclamation-furnace",force=force,position={-65+(index%10)*13,-30+math.floor(index/10)*13}})
   index=index+1
   local job={id=row.input.."-"..quality,entity=entity,unit=entity.unit_number,recipe=row.recipe,quality=quality,expected=row.expected}
   state.jobs[#state.jobs+1]=job
   check(job.id.."-unlocked",force.recipes[row.recipe].enabled)
   check(job.id.."-input-inserted",entity.get_inventory(defines.inventory.crafter_input).insert{name=row.input,count=N,quality=quality}==N)
   local modules=assert(entity.get_module_inventory())
   check(job.id.."-speed-module-accepted",modules.insert{name="speed-module",count=1}==1);modules.clear()
   check(job.id.."-productivity-module-rejected",modules.insert{name="productivity-module",count=1}==0)
   if script.active_mods.quality then check(job.id.."-quality-module-rejected",modules.insert{name="quality-module",count=1}==0) end
   entity.energy=1000000000
  end end
  for i,machine in ipairs({"ei-arc-furnace","ei-plasma-heater"}) do for j,metal in ipairs({"iron","steel"}) do
   local entity=assert(surface.create_entity{name=machine,position={-50+i*30,30+j*9},force=force})
   local item="ei-"..metal.."-scrap"
   check(machine.."-"..metal.."-input",entity.get_inventory(defines.inventory.crafter_input).insert{name=item,count=1}==1)
   state.melting[#state.melting+1]={id=machine.."-"..metal,entity=entity,recipe=item.."-melting",fluid="ei-molten-"..metal}
   entity.energy=1000000000
  end end
  return {complete=false}
 end
 local finished=true
 for _,job in ipairs(state.jobs) do
  local entity=job.entity;entity.energy=1000000000
  local recipe,quality=entity.get_recipe()
  if recipe and not job.selected then
   check(job.id.."-automatic-selection",recipe.name==job.recipe)
   check(job.id.."-selected-quality",quality and quality.name==job.quality);job.selected=true
  end
  if entity.products_finished<N then finished=false elseif not job.done then
   check(job.id.."-exact-craft-count",entity.products_finished==N);check(job.id.."-selection-observed",job.selected)
   validate_output(job);job.signature=signature(entity);job.done=true
  end
 end
 for _,job in ipairs(state.melting) do
  job.entity.energy=1000000000;local recipe=job.entity.get_recipe()
  if recipe and not job.selected then check(job.id.."-automatic-melting",recipe.name==job.recipe);job.selected=true end
  if job.entity.products_finished<1 then finished=false elseif not job.done then
   check(job.id.."-melting-count",job.entity.products_finished==1);check(job.id.."-melting-selected",job.selected)
   check(job.id.."-ten-molten",near(job.entity.get_fluid_count(job.fluid),10));job.done=true
  end
 end
 if not utility.poll(state.utilities,tick,check) then finished=false end
 if not pool.poll(state.pool,tick,check) then finished=false end
 if finished then state.complete=true;return {complete=true,checks=checks,metrics={reclaim_jobs=#state.jobs,melting_jobs=#state.melting,utility_jobs=#state.utilities.jobs,elapsed=tick-state.start}} end
 return {complete=false}
end
return {poll=poll}
