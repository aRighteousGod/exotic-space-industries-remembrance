-- Private native utility acceptance; expected rows come from the independent oracle.
local utility={}
local WASH,REPAIR="ei-magnetic-fines-washing","ei-damaged-magnet-core-refurbishment"
local function near(a,b)return math.abs(a-b)<.0001 end
local function signature(job)
 local rows={}
 local output=job.chest and job.chest.get_inventory(defines.inventory.chest) or job.entity.get_output_inventory()
 for _,v in ipairs(output.get_contents()) do rows[#rows+1]=v.name..":"..v.quality..":"..v.count end
 table.sort(rows);return table.concat(rows,"|")
end
local function collect_recycler(job,check)
 if not job.chest then return end
 local function take(name,count,quality)
  check(job.id.."-retain-"..name,job.chest.insert{name=name,count=count,quality=quality}==count)
 end
 local output=job.entity.get_output_inventory()
 for _,p in ipairs(output.get_contents()) do take(p.name,p.count,p.quality) end
 output.clear()
 for _,item in ipairs(job.entity.surface.find_entities_filtered{type="item-entity",position=job.entity.position,radius=6}) do
  local stack=item.stack
  if stack.valid_for_read then take(stack.name,stack.count,stack.quality.name) end
  item.destroy()
 end
end
local function validate(job,check)
 local entity,row=job.entity,job.row
 local items,fluids,seen={},{},{}
 for _,p in ipairs(row.results) do if p.type=="fluid" then fluids[p.name]=p.amount else items[p.name]=p.amount end end
 check(job.id.."-one-craft",entity.products_finished==1)
 check(job.id.."-solid-input-consumed",entity.get_inventory(defines.inventory.crafter_input).is_empty())
 local output=job.chest and job.chest.get_inventory(defines.inventory.chest) or entity.get_output_inventory()
 for _,p in ipairs(output.get_contents()) do
  check(job.id.."-allowed-item-"..p.name,items[p.name]~=nil)
  check(job.id.."-quality-"..p.name,p.quality==job.quality);seen[p.name]=(seen[p.name] or 0)+p.count
 end
 for name,amount in pairs(items) do
  local actual=seen[name] or 0
  check(job.id.."-item-count-"..name,actual>=math.floor(amount+1e-9) and actual<=math.ceil(amount-1e-9),actual)
 end
 local actual_fluids=entity.get_fluid_contents()
 for name,amount in pairs(actual_fluids) do if amount>.0001 then check(job.id.."-allowed-fluid-"..name,fluids[name]~=nil) end end
 for name,amount in pairs(fluids) do check(job.id.."-fluid-count-"..name,near(actual_fluids[name] or 0,amount),actual_fluids[name] or 0) end
 for _,p in ipairs(row.ingredients) do if p.type=="fluid" and not fluids[p.name] then
  check(job.id.."-fluid-input-consumed-"..p.name,near(actual_fluids[p.name] or 0,0))
 end end
end
function utility.start(rows,tick,check)
 check("utility-twenty-seven-recipes",#rows==27)
 local surface=game.create_surface("scrap-utilities-qc",{width=128,height=96})
 surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
 for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
 local tiles={};for x=-55,55 do for y=-45,45 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
 surface.set_tiles(tiles)
 local force=game.create_force("scrap-utilities-qc")
 local technologies,wash={}
 for _,row in ipairs(rows) do
  check(row.recipe.."-utility-initially-locked",not assert(force.recipes[row.recipe]).enabled)
  technologies[row.technology]=true;if row.recipe==WASH then wash=row end
 end
 for name in pairs(technologies) do assert(force.technologies[name]).researched=true end
 if script.active_mods.quality then force.technologies["quality-module"].researched=true end
 local state={surface=surface,force=force,jobs={},start=tick}
 local function add(row,quality,owner,bootstrap)
  local index=#state.jobs
  local entity=assert(surface.create_entity{name=row.machine,force=owner,position={-40+(index%6)*16,-24+math.floor(index/6)*16}})
  local id="utility-"..row.recipe.."-"..quality..(bootstrap and "-bootstrap" or "")
  check(id.."-crafter",entity.type=="assembling-machine" or entity.type=="furnace")
  check(id.."-unlocked",owner.recipes[row.recipe].enabled)
  if entity.type=="assembling-machine" then
   entity.set_recipe(row.recipe,quality)
   local selected,selected_quality=entity.get_recipe()
   check(id.."-recipe-selected",selected and selected.name==row.recipe)
   check(id.."-recipe-quality",selected_quality and selected_quality.name==quality)
  end
  local input=entity.get_inventory(defines.inventory.crafter_input)
  for _,p in ipairs(row.ingredients) do
   if p.type=="fluid" then
    local inserted=entity.insert_fluid{name=p.name,amount=p.amount,temperature=p.temperature}
    check(id.."-seed-fluid-"..p.name,near(inserted,p.amount),inserted)
   else check(id.."-seed-item-"..p.name,input.insert{name=p.name,count=p.amount,quality=quality}==p.amount) end
  end
  entity.energy=1e9
  local job={id=id,entity=entity,unit=entity.unit_number,row=row,quality=quality,
   deadline=tick+math.ceil(row.seconds*60/math.max(entity.crafting_speed,.01))+300}
  if row.machine=="recycler" then
   job.chest=assert(surface.create_entity{name="steel-chest",force=owner,position={entity.position.x+5,entity.position.y+4}})
   job.chest_unit=job.chest.unit_number
  end
  state.jobs[#state.jobs+1]=job;return job
 end
 for _,row in ipairs(rows) do add(row,"normal",force,false) end
 if script.active_mods.quality then for _,row in ipairs(rows) do if row.recipe==WASH or row.recipe==REPAIR then
  check(row.recipe.."-rare-supported",row.quality==true);add(row,"rare",force,false)
 end end end
 -- Main reclaimer research must not conceal a circular first-concentrate prerequisite.
 local bootstrap=game.create_force("scrap-utility-bootstrap-qc")
 bootstrap.technologies.recycling.researched=true
 bootstrap.technologies["planet-discovery-fulgora"].researched=true
 check("utility-bootstrap-holmium-unresearched",not bootstrap.technologies["holmium-processing"].researched)
 state.bootstrap_force=bootstrap
 state.trigger_research=bootstrap.technologies["holmium-processing"].prototype.research_trigger~=nil
 if state.trigger_research then
  local trigger=bootstrap.technologies["holmium-processing"].prototype.research_trigger
  check("utility-bootstrap-concentrate-trigger",trigger.type=="craft-item" and trigger.item.name=="ei-holmium-concentrate")
 end
 state.bootstrap_deadline=add(assert(wash),"normal",bootstrap,true).deadline+120
 local productive=assert(surface.create_entity{name="chemical-plant",force=force,position={40,32}})
 productive.set_recipe("ei-waterlogged-mineral-felt-water")
 check("felt-productivity-module",productive.get_module_inventory().insert{name="productivity-module",count=1}==1)
 state.productivity={entity=productive,unit=productive.unit_number,deadline=tick+1800}
 return state
end
function utility.poll(state,tick,check)
 local finished=true
 for _,job in ipairs(state.jobs) do
  if not job.done then
   local entity=job.entity
   if not entity.valid then check(job.id.."-entity-valid",false) end
   entity.energy=1e9
   collect_recycler(job,check)
   if tick>job.deadline then check(job.id.."-deadline",false,"status="..entity.status..", products="..entity.products_finished) end
   if entity.products_finished>=1 then
    job.completed_tick=job.completed_tick or tick
    if tick-job.completed_tick>=2 then
     validate(job,check);job.signature=signature(job);job.fluids=entity.get_fluid_contents();job.done=true
    end
   end
  end
  if not job.done then finished=false end
 end
 if not state.trigger_research then
  if finished and not state.bootstrap_checked then
   check("utility-bootstrap-science-research-stays-locked",not state.bootstrap_force.technologies["holmium-processing"].researched)
   check("utility-bootstrap-science-research-available",state.bootstrap_force.technologies["holmium-processing"].enabled)
   check("utility-bootstrap-reclaimer-locked",not state.bootstrap_force.recipes["ei-reclamation-furnace"].enabled)
   state.bootstrap_checked=true
  end
 elseif not state.bootstrap_force.technologies["holmium-processing"].researched then
  finished=false
  if tick>state.bootstrap_deadline then check("utility-bootstrap-native-holmium-unlock",false) end
 elseif not state.bootstrap_checked then
  check("utility-bootstrap-native-holmium-unlock",true);state.bootstrap_checked=true
 end
 local p=state.productivity
 if not p.done then
  local entity=p.entity;entity.energy=1e9
  if not p.seeded then
   check("felt-native-productivity-bonus",entity.productivity_bonus>0 and entity.productivity_bonus<1)
   -- Seed a documented writable progress value, then cross one real bonus threshold.
   entity.bonus_progress=1-entity.productivity_bonus/2
   check("felt-productivity-input",entity.get_inventory(defines.inventory.crafter_input).insert{name="ei-waterlogged-mineral-felt",count=10}==10)
   p.seeded=true
  elseif near(entity.get_fluid_count("water"),190.4) and entity.get_output_inventory().get_item_count("ei-fused-refractory-rubble")==1 then
   check("felt-productivity-water-doubled",true)
   check("felt-productivity-rubble-not-doubled",true)
   check("felt-productivity-input-consumed",entity.get_inventory(defines.inventory.crafter_input).is_empty())
   p.crafts=entity.products_finished;p.done=true
  elseif tick>p.deadline then
   check("felt-productivity-deadline",false,"water="..entity.get_fluid_count("water")..", rubble="..entity.get_output_inventory().get_item_count("ei-fused-refractory-rubble"))
  end
  if not p.done then finished=false end
 end
 if finished then state.complete=true end
 return finished
end
function utility.reload(state,check)
 check("utility-saved-fixture",state and state.complete)
 for _,job in ipairs(state.jobs) do
  check(job.id.."-entity-retained",job.entity.valid and job.entity.unit_number==job.unit)
  check(job.id.."-unlock-retained",job.entity.force.recipes[job.row.recipe].enabled)
  if job.chest then check(job.id.."-collector-retained",job.chest.valid and job.chest.unit_number==job.chest_unit) end
  validate(job,check);check(job.id.."-items-retained",signature(job)==job.signature)
  local fluids=job.entity.get_fluid_contents()
  for name,amount in pairs(job.fluids) do check(job.id.."-saved-fluid-"..name,near(fluids[name] or 0,amount)) end
 end
 check("utility-bootstrap-research-retained",state.bootstrap_force.technologies["holmium-processing"].researched==state.trigger_research)
 local p=state.productivity
 check("felt-productivity-retained",p.done and p.entity.valid and p.entity.unit_number==p.unit and p.entity.products_finished==p.crafts)
 check("felt-productivity-outputs-retained",near(p.entity.get_fluid_count("water"),190.4) and p.entity.get_output_inventory().get_item_count("ei-fused-refractory-rubble")==1)
end
return utility
