-- One native craft per draw; the independent oracle defines main membership.
local E=require("expected")
local pool={}
local N=16
local specs={{"scrap-recycling","recycler"},{"ei-scrap-asteroid-crushing","crusher"},{"ei-advanced-scrap-asteroid-crushing","crusher"}}
local specials={["ei-scrap-asteroid-chunk"]=true,["ei-worm-torn-relay-core"]=true}
local function signature(inventory)
 local rows={};for _,p in ipairs(inventory.get_contents()) do rows[#rows+1]=p.name..":"..p.quality..":"..p.count end
 table.sort(rows);return table.concat(rows,"|")
end
local function collect(job,tick,check)
 local collected=0
 local function take(name,count,quality)
  check(job.id.."-normal-"..name,quality=="normal")
  if job.main[name] then job.draw_main=job.draw_main+count;job.draw_name=name
  else
   check(job.id.."-special-"..name,job.asteroid and specials[name])
   job.draw_specials[name]=(job.draw_specials[name] or 0)+count
  end
  local inserted=job.chest.insert{name=name,count=count,quality=quality}
  check(job.id.."-retain-"..name,inserted==count,"inserted="..inserted..", requested="..count..", contents="..signature(job.chest.get_inventory(defines.inventory.chest)))
  collected=collected+count
 end
 local output=job.entity.get_output_inventory()
 for _,p in ipairs(output.get_contents()) do take(p.name,p.count,p.quality) end
 output.clear()
 for _,item in ipairs(job.entity.surface.find_entities_filtered{type="item-entity",position=job.entity.position,radius=6}) do
  local stack=item.stack
  if stack.valid_for_read then take(stack.name,stack.count,stack.quality.name) end
  item.destroy()
 end
 if collected>0 then job.last_output=tick end
end
local function seed(job,tick,check)
 check(job.id.."-empty-before-"..(job.crafts+1),job.entity.get_inventory(defines.inventory.crafter_input).is_empty() and job.entity.get_output_inventory().is_empty())
 check(job.id.."-no-productivity-"..(job.crafts+1),math.abs(job.entity.productivity_bonus)<1e-9)
 job.draw_main=0;job.draw_name=nil;job.draw_specials={};job.finished_tick=nil;job.last_output=tick;job.selected=false
 local input=job.entity.get_inventory(defines.inventory.crafter_input)
 for _,p in ipairs(job.ingredients) do check(job.id.."-seed-"..p.name,input.insert{name=p.name,count=p.amount,quality="normal"}==p.amount) end
 job.deadline=tick+job.craft_ticks+300;job.entity.energy=1e9
end
function pool.start(tick,check)
 if settings.startup["ei-scrap-recycling-mode"].value~="complex" then return {skipped=true,complete=true} end
 local surface=game.create_surface("scrap-pool-qc",{width=96,height=64});surface.set_property("gravity",0)
 surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
 for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
 local tiles={};for x=-35,35 do for y=-20,20 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
 local force=game.create_force("scrap-pool-qc")
 for _,name in ipairs({"recycling","planet-discovery-fulgora","advanced-asteroid-processing"}) do assert(force.technologies[name]).researched=true end
 local state={surface=surface,force=force,jobs={}}
 for index,spec in ipairs(specs) do
  local name,machine=spec[1],spec[2];local recipe=assert(prototypes.recipe[name])
  check(name.."-pool-unlocked",assert(force.recipes[name]).enabled)
  local entity=assert(surface.create_entity{name=machine,position={-20+(index-1)*20,0},direction=defines.direction.north,force=force})
  local chest=assert(surface.create_entity{name="ei-2x2-container",position={-20+(index-1)*20,12},force=force})
  if entity.type=="assembling-machine" then entity.set_recipe(name,"normal") end
  local job={id="pool-"..name,recipe=name,entity=entity,unit=entity.unit_number,chest=chest,chest_unit=chest.unit_number,
   main={},ingredients={},asteroid=index>1,crafts=0,draws={},craft_ticks=math.ceil(recipe.energy*60/math.max(entity.crafting_speed,.01))}
  for i,weight in ipairs(assert(E.sources[name])) do if weight>0 then job.main["ei-"..E.pool[i]]=true end end
  -- Returned asteroid chunks stack one per slot; count their worst-case storage too.
  local required_slots=0
  for item in pairs(job.main) do required_slots=required_slots+math.ceil(N/prototypes.item[item].stack_size) end
  if job.asteroid then for item in pairs(specials) do required_slots=required_slots+math.ceil(N/prototypes.item[item].stack_size) end end
  check(name.."-retention-capacity",#chest.get_inventory(defines.inventory.chest)>=required_slots,required_slots)
  for _,p in ipairs(recipe.ingredients) do
   check(name.."-solid-input-"..p.name,p.type=="item");job.ingredients[#job.ingredients+1]={name=p.name,amount=p.amount}
  end
  state.jobs[#state.jobs+1]=job;seed(job,tick,check)
 end
 return state
end
function pool.poll(state,tick,check)
 if state.skipped then return true end
 local finished=true
 for _,job in ipairs(state.jobs) do
  if not job.done then
   local entity=job.entity
   if not entity.valid then check(job.id.."-entity-valid",false) end
   entity.energy=1e9;collect(job,tick,check)
   local recipe,quality=entity.get_recipe()
   if recipe then
    if recipe.name~=job.recipe then check(job.id.."-recipe",false,recipe.name) end
    if not quality or quality.name~="normal" then check(job.id.."-quality",false) end
    job.selected=true
   end
   if entity.products_finished>job.crafts+1 then check(job.id.."-single-craft",false,entity.products_finished) end
   if entity.products_finished==job.crafts+1 then
    job.finished_tick=job.finished_tick or tick
    if tick-math.max(job.finished_tick,job.last_output)>=30 then
     local draw=job.crafts+1
     check(job.id.."-selection-"..draw,job.selected)
     check(job.id.."-input-consumed-"..draw,entity.get_inventory(defines.inventory.crafter_input).is_empty())
     check(job.id.."-exactly-one-main-"..draw,job.draw_main==1,job.draw_main)
     for name,count in pairs(job.draw_specials) do check(job.id.."-one-special-"..draw.."-"..name,count==1,count) end
     job.draws[draw]={main=job.draw_name,specials=job.draw_specials};job.crafts=draw
     if draw==N then entity.disabled_by_script=true;job.signature=signature(job.chest.get_inventory(defines.inventory.chest));job.done=true
     else seed(job,tick,check) end
    end
   end
   if not job.done and tick>job.deadline then check(job.id.."-deadline",false,"status="..entity.status..", products="..entity.products_finished..", main="..job.draw_main) end
  end
  if not job.done then finished=false end
 end
 if finished then state.complete=true end
 return finished
end
function pool.reload(state,check)
 check("pool-saved-fixture",state and state.complete)
 if state.skipped then check("pool-original-still-skipped",settings.startup["ei-scrap-recycling-mode"].value=="original");return end
 for _,job in ipairs(state.jobs) do
  check(job.id.."-entity-retained",job.entity.valid and job.entity.unit_number==job.unit)
  check(job.id.."-chest-retained",job.chest.valid and job.chest.unit_number==job.chest_unit)
  check(job.id.."-draws-retained",job.crafts==N and #job.draws==N and job.entity.products_finished==N)
  check(job.id.."-results-retained",signature(job.chest.get_inventory(defines.inventory.chest))==job.signature)
 end
end
return pool
