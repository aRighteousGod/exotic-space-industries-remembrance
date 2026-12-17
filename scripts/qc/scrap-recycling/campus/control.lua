--==============================================================================
-- ESIR FILE MAP
-- owns: private Fulgora campus construction, physical-flow supervision and review
-- loaded_by: private esir-qc-native-tests control entrypoint
-- cadence: construction on init; stock gates every 30 ticks; reports every 600
-- storage_roots: campus
--==============================================================================
-- blueprint: .codex/esir/blueprints/fulgora-campus.md#contract
local plan=require("campus-layout")
local config=require("campus-config")
local colors={{1,.74,.28},{.3,.85,.95},{.35,.75,1},{.8,.8,.65},{.85,.45,1},{.45,1,.65},{1,.55,.25},{.95,.4,.55},{.65,.8,1}}
local status_names={};for name,value in pairs(defines.entity_status) do status_names[value]=name end
local bulk_streams={scrap=true,concrete=true,["ei-coke"]=true,["ei-sand"]=true,stone=true,["solid-fuel"]=true,
 ["ei-fused-refractory-rubble"]=true,["ei-structural-cage"]=true,["ei-winding-pack"]=true,
 ["ei-gear-cassette"]=true,["ei-copper-mechanical-parts"]=true,["ei-iron-mechanical-parts"]=true,["ei-steel-mechanical-parts"]=true}
local prime_chemistry={["ordinary-basic-leaching"]=true,["ordinary-filtered-leaching"]=true,
 ["conditioned-basic-leaching"]=true,["conditioned-filtered-leaching"]=true,["ei-hydrofluoric-acid"]=true}
local productive_utilities={sulfur=true,["sulfuric-acid"]=true,["ei-saturated-ceramic-wick-water"]=true,
 ["ei-waterlogged-mineral-felt-water"]=true,["ice-melting"]=true}
local function exhibit_area(x,y)
 return (x>2350 and x<2580 and y>2070 and y<2215) or (x>2650 and y>2080 and y<2215)
end

---@class CampusState
---@field entities table<integer,LuaEntity>
---@field phase string
---@field start_tick integer
---@field paused boolean
---@field backup boolean
---@field supplies LuaEntity[]
---@field cells table[]
---@field ready_since? integer
---@field review_districts? table<integer,integer>

---@return CampusState
local function state() return storage.campus end

local function report(tick)
 local s=state();if not s then return end
 local rows,stocks,production={},{},{}
 local statistics=game.forces.player.get_item_production_statistics(s.surface)
 for _,cell in ipairs(s.cells) do
  local e=s.entities[cell.entity]
  local row={id=cell.id,group=cell.group,recipe=cell.recipe,rate=cell.rate}
  if e and e.valid then
   row.status=e.status;row.status_name=status_names[e.status];row.energy=e.energy;row.network=e.electric_network_id
   local inventory=e.get_inventory(cell.recipe and defines.inventory.crafter_input or defines.inventory.fuel)
   row.items=inventory and inventory.get_contents()
   row.fluids=e.get_fluid_contents()
   row.fluid_storage={}
   for i=1,e.fluids_count do
    local p=e.get_fluid_box_prototype(i);local ids={};local connections={}
    if p then if p.object_name then ids[1]=p.index else for _,v in ipairs(p) do ids[#ids+1]=v.index end end end
    for _,v in ipairs(e.get_fluid_box_pipe_connections(i) or {}) do connections[#connections+1]={position=v.position,target_position=v.target_position,connected=v.target~=nil} end
    row.fluid_storage[#row.fluid_storage+1]={index=i,prototype_indexes=ids,filter=e.has_fluid_segment(i) and e.get_fluid_segment_filter(i) or nil,fluid=e.get_fluid(i),connections=connections}
   end
   if cell.recipe then
    row.finished=e.products_finished;row.speed=e.crafting_speed;row.effects=e.effects;row.actual_recipe=e.get_recipe() and e.get_recipe().name
    row.stability_finished=s.baseline[cell.id] and e.products_finished-s.baseline[cell.id] or nil
   end
   if cell.input_chest then row.stock=s.entities[cell.input_chest].get_inventory(defines.inventory.chest).get_contents() end
  else row.missing=true end
  rows[#rows+1]=row
 end
 for _,b in ipairs(plan.buffers) do
  local e=s.entities[b.entity]
  local amount=b.kind=="item" and e.get_inventory(defines.inventory.chest).get_item_count(b.name) or (e.get_fluid_contents()[b.name] or 0)
  stocks[#stocks+1]={name=b.name,net=b.net,kind=b.kind,amount=amount,target=b.target}
  if b.kind=="item" then production[b.name]={produced=statistics.get_input_count(b.name),consumed=statistics.get_output_count(b.name)} end
 end
 local problems={};local counts={};local sources={}
 for _,spec in ipairs(plan.entities) do
  if spec.name=="pump" or spec.name=="bulk-inserter" or spec.name=="beacon" or spec.name=="pipe-to-ground" or (spec.name=="pipe" and spec.id%50==0) or spec.role=="source-output" or spec.role=="oil-source" then
   local e=s.entities[spec.id];local name=status_names[e.status] or tostring(e.status)
   counts[name]=(counts[name] or 0)+1
   if name=="no_power" or name=="pipeline_overextended" then
    if #problems<250 then problems[#problems+1]={id=spec.id,name=spec.name,net=spec.net,role=spec.role,status=name,position=e.position,network=e.electric_network_id} end
   end
   if spec.net and spec.name~="beacon" and spec.name~="bulk-inserter" then
    for fluid in pairs(e.get_fluid_contents()) do
     if fluid~=string.match(spec.net,"^[^@]+") and #problems<250 then problems[#problems+1]={id=spec.id,expected=spec.net,actual=fluid,position=e.position,status="wrong_fluid"} end
    end
   end
  end
  if spec.infinity_source then
   local e=s.entities[spec.id];local near={}
   for _,a in ipairs(s.surface.find_entities_filtered{area={{e.position.x-4,e.position.y-4},{e.position.x+10,e.position.y+9}},type={"transport-belt","inserter"}}) do
    local row={name=a.name,position=a.position,direction=a.direction,status=status_names[a.status]}
    if a.type=="inserter" then row.pickup=a.pickup_position;row.drop=a.drop_position;row.held=a.held_stack.valid_for_read and {name=a.held_stack.name,count=a.held_stack.count} or nil
    else row.lanes={a.get_transport_line(1).get_contents(),a.get_transport_line(2).get_contents()} end
    near[#near+1]=row
   end
   sources[#sources+1]={name=spec.infinity_source,stock=e.get_inventory(defines.inventory.chest).get_contents(),near=near}
  end
 end
 s.transport_problems=#problems
 local ash={};for _,b in ipairs(s.boiler_ash or {}) do ash[#ash+1]={name=b.name,amount=b.stock.get_inventory(defines.inventory.chest).get_item_count(b.name),target=b.target} end
 local lightning_energy=0
 for _,e in ipairs(s.surface.find_entities_filtered{type="accumulator",area={{2650,2080},{2760,2215}}}) do lightning_energy=lightning_energy+e.energy end
 local steam_energy=0
 for _,pole in ipairs(s.surface.find_entities_filtered{type="electric-pole",area={{2350,2070},{2580,2215}}}) do
  if pole.electric_network_id==s.demo_load.electric_network_id then
   steam_energy=pole.electric_network_statistics.get_output_count("steam-engine");break
  end
 end
 helpers.write_file("campus/status.json",helpers.table_to_json{tick=tick,run_id=config.run_id,phase=s.phase,
  elapsed_minutes=(tick-s.start_tick)/3600,cells=rows,buffers=stocks,paused=s.paused,backup=s.backup,
  physical_transport=true,seeded_intermediates=0,ready_since=s.ready_since,covered=s.covered,required=s.required,stocked=s.stocked,
  transport_status=counts,transport_problems=problems,sources=sources,production=production,boiler_ash=ash,
  small_process_tanks=s.small_process_tanks,lightning_energy=lightning_energy,chemistry_primed=s.chemistry_primed,bulk_transport=s.bulk_transport,
  power_demo=s.demo_load and {energy=s.demo_load.energy,network=s.demo_load.electric_network_id,backup=s.demo_backup.power_production,steam_generated=steam_energy} or nil},false)
end

local function gui(player)
 local s=state();if not s then return end
 local old=player.gui.left.esir_campus
 if old then old.destroy() end
 local root=player.gui.left.add{type="frame",name="esir_campus",direction="vertical",caption="FULGORA / SCRAP CAMPUS"}
 root.style.maximal_width=320
 root.add{type="label",caption="Native belts, pipes and recipes"}
 root.add{type="label",name="campus_status",caption="State: "..s.phase}
 local buttons=root.add{type="flow",direction="horizontal"}
 buttons.add{type="button",caption=s.paused and "Resume intake" or "Pause intake",tags={parent_gui="esir_campus",campus_action="pause"}}
 buttons.add{type="button",caption=s.backup and "Backup: ON" or "Backup: OFF",tags={parent_gui="esir_campus",campus_action="power"}}
 for _,d in ipairs(plan.districts) do
  root.add{type="button",caption=d.id.." / "..d.name,tags={parent_gui="esir_campus",campus_action="visit",district=d.id}}
 end
 s.review_districts=s.review_districts or {}
 local district=s.review_districts[player.index] or 1
 root.add{type="label",caption="Processes in district "..district}
 local pane=root.add{type="scroll-pane"};pane.style.maximal_height=300
 local routes=pane.add{type="flow",direction="vertical"};local seen={}
 for _,cell in ipairs(s.cells) do if cell.district==district and not seen[cell.group] then
  seen[cell.group]=true
  local caption=cell.recipe and {"","[recipe="..cell.recipe.."] ",prototypes.recipe[cell.recipe].localised_name} or cell.group
  local button=routes.add{type="button",caption=caption,tags={parent_gui="esir_campus",campus_action="recipe",cell=cell.id}}
  button.style.maximal_width=280;button.tooltip=cell.group
 end end
 root.add{type="button",caption="Save review checkpoint",tags={parent_gui="esir_campus",campus_action="save"}}
 root.add{type="label",caption="Imports: coal, gold, high-energy crystals"}.style.single_line=false
 root.add{type="label",caption="Rate/stock gates move no material."}.style.single_line=false
end

local function place_player(player)
 local s=state();if not s then return end
 player.teleport({50,65},s.surface)
 player.set_controller{type=defines.controllers.god}
 player.zoom=.55;player.opened=nil
 player.game_view_settings.show_entity_info=true
 gui(player)
end

local function find_place(surface,name,position,radius)
 for r=0,radius do
  for dx=-r,r do for dy=-r,r do
   if math.abs(dx)==r or math.abs(dy)==r then
    local p={position[1]+dx,position[2]+dy}
    if surface.can_place_entity{name=name,position=p,force="player"} then return p end
   end
  end end
 end
end

local function spoilage_export(surface,position)
 for _,d in ipairs({{1,0,12},{-1,0,4},{0,1,0},{0,-1,8}}) do
  local arm={position.x+d[1],position.y+d[2]};local sink={position.x+2*d[1],position.y+2*d[2]}
  if surface.can_place_entity{name="bulk-inserter",position=arm,force="player"}
   and surface.can_place_entity{name="infinity-chest",position=sink,force="player"} then
   local e=surface.create_entity{name="bulk-inserter",position=arm,direction=d[3],force="player"}
   e.set_filter(1,"ei-energy-crystal");e.use_filters=true;e.destructible=false;e.minable_flag=false
   local chest=surface.create_entity{name="infinity-chest",position=sink,force="player"}
   chest.remove_unfiltered_items=true;chest.destructible=false;chest.minable_flag=false
   rendering.draw_text{surface=surface,target={sink[1]-2,sink[2]-2},text="[item=ei-energy-crystal] SPENT CRYSTAL EXPORT",color=colors[6],scale=.5}
   return e
  end
 end
 error("No native spoilage export site at "..position.x..","..position.y)
end

local function power(surface,s)
 local poles={}
 -- A visible native pole grid connects the districts. Only the labelled
 -- commissioning interfaces generate free power; ordinary poles distribute it.
 local bounds=s.bounds
 for x=math.floor(bounds[1]/24)*24,bounds[3]+24,24 do
  for y=math.floor(bounds[2]/24)*24,bounds[4]+24,24 do
   local p=not exhibit_area(x,y) and find_place(surface,"big-electric-pole",{x,y},5)
   if p then poles[#poles+1]=surface.create_entity{name="big-electric-pole",position=p,force="player",raise_built=false} end
  end
 end
 local loads={}
 for _,cell in ipairs(s.cells) do if not cell.power_demo then
  for _,offset in ipairs({{-18,-24},{0,-24},{18,-24},{-18,-6},{18,-6},{-18,12},{18,12},{36,24},{0,0}}) do loads[#loads+1]={cell.x+offset[1],cell.y+offset[2]} end
 end end
 for _,spec in ipairs(plan.entities) do if spec.name=="pump" and not exhibit_area(spec.x,spec.y) then loads[#loads+1]={spec.x,spec.y} end end
 for _,spec in ipairs(plan.entities) do if spec.infinity_source or spec.role=="oil-source" then loads[#loads+1]={spec.x,spec.y} end end
 for _,point in ipairs(loads) do
  local p=find_place(surface,"substation",point,6)
  if p then
   local sub=surface.create_entity{name="substation",position=p,force="player",raise_built=false}
   local nearest,dist
   for _,pole in ipairs(poles) do
    local d=(pole.position.x-p[1])^2+(pole.position.y-p[2])^2
    if not dist or d<dist then nearest=pole;dist=d end
   end
   if nearest then
    sub.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(nearest.get_wire_connector(defines.wire_connector_id.pole_copper,true))
   end
  end
 end
 for _,d in ipairs(plan.districts) do
  local p=assert(find_place(surface,"electric-energy-interface",{d.x+5,d.y+10},12),"No bootstrap power site")
  local supply=surface.create_entity{name="electric-energy-interface",position=p,force="player"}
  supply.power_production=1e11;supply.electric_buffer_size=1e11;supply.power_usage=0
  s.supplies[#s.supplies+1]=supply
  local sp=find_place(surface,"substation",{p[1]+3,p[2]},8)
  if sp then surface.create_entity{name="substation",position=sp,force="player"} end
  rendering.draw_text{surface=surface,target={p[1],p[2]-3},text="BOOTSTRAP / BACKUP POWER",color={1,.8,.25},scale=.8}
 end
 -- These two small grids are separated from the commissioning grid by a wire
 -- reach gap. Their visible loads therefore prove actual recovered generation.
 local function exhibit(x,y,load)
  local p=assert(find_place(surface,"electric-energy-interface",{x,y},12))
  local e=surface.create_entity{name="electric-energy-interface",position=p,force="player"}
  e.power_production=0;e.power_usage=load;e.electric_buffer_size=load*10
  local q=assert(find_place(surface,"substation",{p[1]+3,p[2]},12))
  surface.create_entity{name="substation",position=q,force="player"}
  return e
 end
 for x=2374,2542,12 do for y=2090,2200,12 do
  local p=find_place(surface,"substation",{x,y},2)
  if p then surface.create_entity{name="substation",position=p,force="player"} end
 end end
 s.demo_load=exhibit(2500,2165,300000)
 s.demo_backup=exhibit(2450,2175,0);s.demo_backup.electric_buffer_size=200000000;s.demo_backup.power_production=20000000
 s.lightning_load=exhibit(2700,2155,50000)
 for x=2688,2714,12 do
  local p=find_place(surface,"substation",{x,2150},4)
  if p then surface.create_entity{name="substation",position=p,force="player"} end
 end
end

local function lightning_protection(surface,bounds)
 local installed=#surface.find_entities_filtered{type="lightning-attractor"}
 local function protect(name,x,y)
  if #surface.find_entities_filtered{name=name,position={x,y},radius=7}>0 then return end
  local p=find_place(surface,name,{x,y},5) or find_place(surface,name,{x,y},12)
  if not p then return end
  local e=assert(surface.create_entity{name=name,position=p,force="player",raise_built=false})
  e.destructible=false;e.minable_flag=false;installed=installed+1
 end
 -- Native attractors remove the hazard warning as well as protecting the map.
 -- Keep generating collectors outside the independently loaded steam exhibit.
 for x=math.floor((bounds[1]-16)/24)*24,bounds[3]+24,24 do
  for y=math.floor((bounds[2]-16)/24)*24,bounds[4]+24,24 do
   if not (x>2350 and x<2580 and y>2070 and y<2215) then protect("lightning-collector",x,y) end
  end
 end
 -- Native ruins absorb lightning without generating electricity, preserving
 -- the recovered-fuel exhibit's separate energy accounting.
 for x=2336,2592,16 do for y=2064,2224,16 do protect("fulgoran-ruin-attractor",x,y) end end
 return installed
end

local function construct()
 assert(settings.startup["ei-scrap-recycling-mode"].value=="complex","Complex recycling required")
 local surface=game.planets.fulgora.create_surface()
 local s={surface=surface,entities={},supplies={},cells=plan.cells,phase="warming",start_tick=game.tick,paused=false,backup=true,
          baseline={},history={},bounds={-32,-32,32,32}}
 storage.campus=s
 local force=game.forces.player
 for _,recipe in pairs(force.recipes) do recipe.enabled=true end
 -- Finite inserter/belt technology equivalents; no recipe/productivity or
 -- quality effects are rewritten for the review.
 force.inserter_stack_size_bonus=2;force.bulk_inserter_capacity_bonus=11;force.belt_stack_size_bonus=3
 for _,e in ipairs(plan.entities) do
  s.bounds[1]=math.min(s.bounds[1],e.x-10);s.bounds[2]=math.min(s.bounds[2],e.y-10)
  s.bounds[3]=math.max(s.bounds[3],e.x+10);s.bounds[4]=math.max(s.bounds[4],e.y+10)
 end
 local bounds=s.bounds
 for x=math.floor(bounds[1]/32),math.ceil(bounds[3]/32) do
  for y=math.floor(bounds[2]/32),math.ceil(bounds[4]/32) do surface.request_to_generate_chunks({x*32+16,y*32+16},0) end
 end
 surface.force_generate_chunk_requests()
 for _,e in ipairs(surface.find_entities_filtered{area={{bounds[1],bounds[2]},{bounds[3],bounds[4]}}}) do if e.type~="character" then e.destroy() end end
 local tiles={}
 for x=math.floor(bounds[1])-24,math.ceil(bounds[3])+24 do
  for y=math.floor(bounds[2])-24,math.ceil(bounds[4])+24 do
   tiles[#tiles+1]={name="refined-concrete",position={x,y}}
   if #tiles>=30000 then surface.set_tiles(tiles);tiles={} end
  end
 end
 if #tiles>0 then surface.set_tiles(tiles) end
 -- North-facing offshore pump at the edge of a real oil-ocean patch.
 tiles={};for x=1672,1688 do for y=1798,1810 do tiles[#tiles+1]={name="oil-ocean-shallow",position={x,y}} end end
 surface.set_tiles(tiles)
 for i,spec in ipairs(plan.entities) do
  local args={name=spec.name,position={spec.x,spec.y},direction=spec.direction,force=force,raise_built=false}
  if spec.belt_to_ground_type then args.type=spec.belt_to_ground_type end
  local e=assert(surface.create_entity(args),"Failed placement "..spec.id.." "..spec.name)
  e.destructible=false;e.minable_flag=false
  s.entities[spec.id]=e
  if spec.recipe and e.type=="assembling-machine" then e.set_recipe(spec.recipe) end
  if spec.modules and spec.modules>0 then
   local inv=e.get_module_inventory();if inv then
    local count=math.min(spec.modules,#inv)
    assert(inv.insert{name="speed-module-3",count=count}==count,"Module insertion "..spec.name)
   end
  end
  if spec.filter then e.set_filter(1,spec.filter) end
  if spec.loader_type then e.loader_type=spec.loader_type;e.loader_belt_stack_size_override=4 end
  if spec.splitter_filter then e.splitter_filter=spec.splitter_filter;e.splitter_output_priority=spec.splitter_output_priority end
  if spec.infinity_source then e.set_infinity_container_filter(1,{name=spec.infinity_source,count=1000,mode="at-least"}) end
  if spec.void then e.remove_unfiltered_items=true end
  if spec.void_fluid then e.set_infinity_pipe_filter{name=spec.void_fluid,percentage=0,mode="at-most"} end
  if i%10000==0 then log("Campus built "..i.." / "..#plan.entities) end
 end
 for _,label in ipairs(plan.labels) do
  rendering.draw_text{surface=surface,target={label.x,label.y},text=label.text,scale=label.scale,
   color=label.color or colors[label.district or 9],draw_on_ground=false}
 end
 for _,cell in ipairs(s.cells) do if cell.recipe then
  rendering.draw_text{surface=surface,target={cell.x-29,cell.y-28},text=prototypes.recipe[cell.recipe].localised_name,
   scale=.65,color=colors[cell.district],draw_on_ground=false}
 end end
 for _,d in ipairs(plan.districts) do force.add_chart_tag(surface,{position={d.x,d.y},text=d.id.." / "..d.name,icon={type="item",name="scrap"}}) end
 power(surface,s)
 force.chart(surface,{{bounds[1],bounds[2]},{bounds[3],bounds[4]}})
 report(game.tick)
 for _,player in pairs(game.players) do place_player(player) end
end

-- Supervisory gates act only on machine/arm enable states. All material moves
-- through native entities, and all process stock comes from actual crafts.
local function supervise(event)
 local s=state();if not s then return end
 local tick=event.tick
 if not s.spoilage_exports then
  s.spoilage_exports={}
  for _,cell in ipairs(s.cells) do
   for _,input in ipairs(cell.inputs) do if input.name=="ei-high-energy-crystal" then
    s.spoilage_exports[#s.spoilage_exports+1]=spoilage_export(s.surface,s.entities[cell.input_chest].position)
   end end
  end
  for _,b in ipairs(plan.buffers) do if b.name=="ei-high-energy-crystal" then
   local stock=s.entities[b.entity]
   local tap=s.surface.find_entity("bulk-inserter",{stock.position.x,stock.position.y-1})
   tap.set_filter(2,"ei-energy-crystal");tap.use_filters=true
   s.spoilage_exports[#s.spoilage_exports+1]=spoilage_export(s.surface,stock.position)
  end end
 end
 if not s.productive_utilities then
  s.productive_utilities={}
  for _,cell in ipairs(s.cells) do if productive_utilities[cell.group] then
   local e=s.entities[cell.entity];local inventory=e.get_module_inventory()
   assert(prototypes.recipe[cell.recipe].allowed_effects.productivity,"Utility does not allow productivity: "..cell.group)
   assert(inventory.remove{name="speed-module-3",count=1}==1,"Missing utility speed module")
   assert(inventory.insert{name="productivity-module-3",quality="legendary",count=1}==1,"Utility rejected productivity module: "..cell.group)
   s.productive_utilities[#s.productive_utilities+1]=cell.id
  end end
  s.utility_productivity_quality=true
 end
 if not s.utility_productivity_quality then
  for _,id in ipairs(s.productive_utilities) do
   local inventory=s.entities[s.cells[id].entity].get_module_inventory()
   assert(inventory.remove{name="productivity-module-3",quality="normal",count=1}==1)
   assert(inventory.insert{name="productivity-module-3",quality="legendary",count=1}==1)
  end
  s.utility_productivity_quality=true
 end
 if not s.machine_spoilage_exports then
  s.machine_spoilage_exports={}
  for _,cell in ipairs(s.cells) do
   if cell.group=="ei-magnet" or cell.group=="ei-damaged-magnet-core-refurbishment" then
    -- A crystal can expire after the input chest, inside the crafting machine.
    -- Collect its native spoil result at the sorter's otherwise unused outlet.
    s.machine_spoilage_exports[#s.machine_spoilage_exports+1]=spoilage_export(s.surface,{x=cell.x-25.5,y=cell.y+13.5})
   end
  end
 end
 -- Coal-gas production also emits a large coke stream. Stack outputs and
 -- loaders keep that coproduct moving through a visible reserve and export.
 -- Refit only empty hands/containers; existing process material stays native.
 if not s.bulk_transport_v2 then
  local pending=false
  s.stack_outputs=s.stack_outputs or {}
  if not s.output_specs then
   s.output_specs={}
   for _,spec in ipairs(plan.entities) do if spec.role=="machine-output" then s.output_specs[#s.output_specs+1]=spec end end
  end
  for _,spec in ipairs(s.output_specs) do
    local old=s.entities[spec.id]
    if old.name=="bulk-inserter" then
     if old.held_stack.valid_for_read then pending=true else
      local p,d=old.position,old.direction;old.destroy()
      local e=assert(s.surface.create_entity{name="stack-inserter",position=p,direction=d,force="player"})
      e.inserter_stack_size_override=16;e.destructible=false;e.minable_flag=false;s.entities[spec.id]=e
     end
    end
    local e=s.entities[spec.id]
    if e.name=="stack-inserter" and not s.stack_outputs[spec.id] then s.stack_outputs[spec.id]={entity=e,tick=tick,count=0} end
  end
  for _,b in ipairs(plan.buffers) do if bulk_streams[b.name] then
   local stock=s.entities[b.entity];local out=s.entities[b.export]
   local input=s.surface.find_entity("bulk-inserter",{stock.position.x,stock.position.y-1})
   if input then
    if input.held_stack.valid_for_read then pending=true else
     local p=input.position
     local ident;for id,e in pairs(s.entities) do if e==input then ident=id;break end end
     input.destroy()
     local loader=assert(s.surface.create_entity{name="ei-neo-loader",position=p,direction=defines.direction.south,force="player"})
     loader.loader_type="input";loader.direction=defines.direction.south;loader.destructible=false;loader.minable_flag=false;s.entities[ident]=loader
     s.surface.find_entity("ei-neo-belt",{p.x,p.y-1}).direction=defines.direction.south
    end
   end
   if out.name=="bulk-inserter" then
    local sink=s.surface.find_entity("infinity-chest",{out.position.x,out.position.y+1})
    if out.held_stack.valid_for_read or not sink.get_inventory(defines.inventory.chest).is_empty() then pending=true else
     local p=out.position
     assert(sink.teleport({p.x,p.y+2}),"Bulk export extension blocked: "..b.name)
     out.destroy()
     local loader=assert(s.surface.create_entity{name="ei-neo-loader",position=p,direction=defines.direction.south,force="player"})
     loader.loader_type="output";loader.loader_belt_stack_size_override=4;loader.destructible=false;loader.minable_flag=false;s.entities[b.export]=loader
     local intake=assert(s.surface.create_entity{name="ei-neo-loader",position={p.x,p.y+1},direction=defines.direction.south,force="player"})
     intake.loader_type="input";intake.direction=defines.direction.south;intake.destructible=false;intake.minable_flag=false
    end
   end
  end end
  if not pending then
   s.bulk_transport=true;s.bulk_transport_v2=true
   -- Recheck sustained flow after expanding the structural-cage concrete outlet.
   s.ready_since=nil;s.phase="warming"
  end
 end
 -- The native stack-size signal can release a partial hand. Let common output
 -- form belt stacks, but flush rare finds after two seconds without a new item.
 for _,stacker in pairs(s.stack_outputs or {}) do
  local e=stacker.entity;local hand=e.held_stack
  if not hand.valid_for_read then e.inserter_stack_size_override=16;stacker.count=0;stacker.tick=tick
  elseif hand.count~=stacker.count or hand.name~=stacker.name then
   stacker.count=hand.count;stacker.name=hand.name;stacker.tick=tick
  elseif tick-stacker.tick>=120 then e.inserter_stack_size_override=hand.count end
 end
 if config.mode=="verify" and not s.verification then
  assert(s.phase=="ready","Verification requires a commissioned checkpoint")
  s.verification={tick=tick,baseline={}};s.paused=true
  for _,c in ipairs(s.cells) do if c.recipe then s.verification.baseline[c.id]=s.entities[c.entity].products_finished end end
 end
 if not s.small_process_tanks_v2 then
  s.small_process_tanks=s.small_process_tanks or {}
  for _,b in ipairs(plan.buffers) do
   if b.kind=="fluid" and (b.name=="ei-holmium-conditioned-pulp" or b.name=="ei-holmium-crude-liquor" or b.name=="ei-neodym-solution" or b.name=="ei-acidic-water") then
    local old=s.entities[b.entity];local pump=s.entities[b.export]
    if old.name=="storage-tank" and old.get_fluid_count(b.name)==0 and pump.get_fluid_count(b.name)==0 then
     local p=old.position;local outlet={pump.position.x,pump.position.y-1}
     local inlet={p.x-2,p.y}
     local sink=s.surface.find_entity("infinity-pipe",{pump.position.x+1.5,pump.position.y})
     if sink and s.surface.can_place_entity{name="pump",position=outlet,direction=pump.direction,force="player"}
      and s.surface.can_place_entity{name="infinity-pipe",position={sink.position.x,sink.position.y-1},force="player"}
      and s.surface.can_place_entity{name="pipe",position=inlet,force="player"} then
      assert(pump.teleport(outlet));assert(sink.teleport({sink.position.x,sink.position.y-1}))
      old.destroy()
      local tank=assert(s.surface.create_entity{name="ei-insulated-tank",position=p,force="player"})
      tank.destructible=false;tank.minable_flag=false;s.entities[b.entity]=tank
      local pipe=s.surface.create_entity{name="pipe",position=inlet,force="player"};pipe.destructible=false;pipe.minable_flag=false
      s.small_process_tanks[#s.small_process_tanks+1]=b.net
     end
    end
   end
  end
  s.small_process_tanks_v2=true
 end
 if not s.tank_catalog then
  local rows={}
  for name,p in pairs(prototypes.entity) do if p.type=="storage-tank" then
   local boxes={}
   for i,b in pairs(p.fluidbox_prototypes) do boxes[#boxes+1]={index=i,volume=b.get_volume(),connections=b.pipe_connections} end
   rows[#rows+1]={name=name,selection_box=p.selection_box,boxes=boxes}
  end end
  helpers.write_file("campus/tanks.json",helpers.table_to_json(rows),false)
  s.tank_catalog=true
 end
 if not s.power_isolated and s.infrastructure_protected and s.exterior_grid_repaired then
  local function group(p)
   if exhibit_area(p.x,p.y) then return p.x<2580 and "steam" or "lightning" end
   return "main"
  end
  for _,pole in ipairs(s.surface.find_entities_filtered{type="electric-pole",force="player"}) do
   local connector=pole.get_wire_connector(defines.wire_connector_id.pole_copper,true)
   for _,wire in ipairs(connector.connections) do
    if wire.target.owner.valid and group(pole.position)~=group(wire.target.owner.position) then connector.disconnect_from(wire.target,wire.origin) end
   end
  end
  -- Runtime interface energy values are applied per update (60 updates/s).
  s.demo_load.power_usage=300000/60;s.lightning_load.power_usage=50000/60
  s.demo_backup.power_production=20000000/60
  s.power_isolated=true
 end
 if not s.boiler_ash then
  s.boiler_ash={}
  local ash=prototypes.item["solid-fuel"].burnt_result
  if ash then for _,cell in ipairs(s.cells) do
   local boiler=s.entities[cell.entity]
   if boiler.type=="boiler" then
    local x,y
    for dx=-1,1 do
     local candidate=boiler.position.x+dx
     local clear=true
     for dy=1.5,4.5 do
      if not s.surface.can_place_entity{name="steel-chest",position={candidate,boiler.position.y+dy},force="player"} then clear=false end
     end
     if clear then x=candidate;y=boiler.position.y;break end
    end
    assert(x,"No boiler ash handling site")
    local function place(name,dy)
     local e=s.surface.create_entity{name=name,position={x,y+dy},direction=defines.direction.north,force="player"}
     e.destructible=false;e.minable_flag=false;return e
    end
    local arm=place("bulk-inserter",1.5);arm.set_filter(1,ash.name);arm.use_filters=true
    local stock=place("steel-chest",2.5)
    local export=place("bulk-inserter",3.5);export.set_filter(1,ash.name);export.use_filters=true
    local sink=place("infinity-chest",4.5);sink.remove_unfiltered_items=true
    s.boiler_ash[#s.boiler_ash+1]={name=ash.name,stock=stock,export=export,target=2*ash.stack_size}
    rendering.draw_text{surface=s.surface,target={x-3,y+6},text="BOILER ASH / STOCK + EXPORT",color=colors[9],scale=.65}
   end
  end end
 end
 for _,ash in ipairs(s.boiler_ash) do
  ash.export.disabled_by_script=ash.stock.get_inventory(defines.inventory.chest).get_item_count(ash.name)<2*ash.target
 end
 if not s.exterior_grid_repaired then
  -- Route detours outside the two small exhibits belong to the main grid.
  for x=2352,s.bounds[3]+24,24 do for y=2088,s.bounds[4]+24,24 do
   if not exhibit_area(x,y) and #s.surface.find_entities_filtered{position={x,y},radius=7,name="big-electric-pole",force="player"}==0 then
    local p=find_place(s.surface,"big-electric-pole",{x,y},4)
    if p then local pole=s.surface.create_entity{name="big-electric-pole",position=p,force="player"};pole.destructible=false;pole.minable_flag=false end
   end
  end end
  s.exterior_grid_repaired=true
 end
 if not s.infrastructure_protected then
  -- Fill small coverage holes around native machine/beacon footprints. These
  -- are ordinary substations and wires, added before any process stock exists.
  local electric={['assembling-machine']=true,furnace=true,inserter=true,beacon=true,pump=true,['offshore-pump']=true,['loader-1x1']=true}
  s.coverage_poles=0
  for _,spec in ipairs(plan.entities) do
   local e=s.entities[spec.id]
   if electric[e.type] and not e.electric_network_id then
    local p=find_place(s.surface,"substation",{e.position.x,e.position.y},6)
    assert(p,"No electrical coverage site for "..spec.id)
    local sub=s.surface.create_entity{name="substation",position=p,force="player"}
    for _,pole in ipairs(s.surface.find_entities_filtered{position=p,radius=20,type="electric-pole",force="player"}) do
     if pole~=sub then sub.get_wire_connector(defines.wire_connector_id.pole_copper,true).connect_to(pole.get_wire_connector(defines.wire_connector_id.pole_copper,true)) end
    end
    s.coverage_poles=s.coverage_poles+1
   end
  end
  for _,e in ipairs(s.surface.find_entities_filtered{force="player"}) do e.destructible=false;e.minable_flag=false end
  s.infrastructure_protected=true
 end
 -- Install protection after outlets and power repairs have reserved their sites.
 if s.bulk_transport_v2 and s.infrastructure_protected and s.boiler_ash and not s.lightning_protection then
  s.lightning_protection=lightning_protection(s.surface,s.bounds)
 end
 if config.mode=="warm" and s.phase~="ready" then game.speed=64 end
 -- Keep pressure available to machine branches before opening a terminal
 -- surplus drain. A chain of pumps otherwise sends fluid straight past hungry
 -- private crafting buffers into the export tank.
 if not s.ingredient_amounts then
  s.ingredient_amounts={}
  for _,node in ipairs(plan.coverage.nodes) do
   local amounts={};for _,ingredient in ipairs(node.ingredients) do amounts[ingredient.name]=ingredient.amount end
   s.ingredient_amounts[node.id]=amounts
  end
 end
 if not s.fluid_inputs_working then
  s.fluid_inputs={}
  for _,cell in ipairs(s.cells) do
   local e=s.entities[cell.entity]
   for _,port in ipairs(cell.fluid_ports) do if port.role=="input" then
    for i=1,e.fluids_count do
     local p=e.get_fluid_box_prototype(i)
     if p then
      local boxes=p.object_name and {p} or p
      for _,box in ipairs(boxes) do if box.index==port.storage then
       -- A working batch is the useful demand threshold. Native input storage
       -- can be larger than the amount the recipe normally requests.
       local batch=assert(s.ingredient_amounts[cell.group][port.name])
       local target=cell.recipe and batch or 10
       s.fluid_inputs[#s.fluid_inputs+1]={entity=e,index=i,net=port.net,target=math.min(target,e.get_fluid_capacity(i))}
      end end
     end
    end
   end end
  end
  s.pressure_gates=nil;s.fluid_inputs_working=true
 end
 local fluid_demand={}
 for _,input in ipairs(s.fluid_inputs) do
  local fluid=input.entity.get_fluid(input.index)
  if not fluid or fluid.amount<input.target then fluid_demand[input.net]=true end
 end
 if not s.pressure_gates then
  local segments={}
  for _,input in ipairs(s.fluid_inputs) do
   for _,connection in ipairs(input.entity.get_fluid_box_pipe_connections(input.index)) do
    local target,index=connection.target,connection.target_fluidbox_index
    if target and target.has_fluid_segment(index) then
     local id=target.get_fluid_segment_id(index);segments[id]=segments[id] or {};segments[id][#segments[id]+1]=input
    end
   end
  end
  s.pressure_gates={}
  for _,spec in ipairs(plan.entities) do if spec.role=="pipeline-pump" then
   local pump=s.entities[spec.id]
   for _,connection in ipairs(pump.get_fluid_box_pipe_connections(1)) do
    local target,index=connection.target,connection.target_fluidbox_index
    if connection.flow_direction=="input" and target and target.has_fluid_segment(index) then
     local inputs=segments[target.get_fluid_segment_id(index)]
     if inputs then s.pressure_gates[#s.pressure_gates+1]={entity=pump,inputs=inputs} end
    end
   end
  end end
 end
 for _,gate in ipairs(s.pressure_gates) do
  local hold=false
  for _,input in ipairs(gate.inputs) do
   local fluid=input.entity.get_fluid(input.index)
   if not fluid or fluid.amount<input.target then hold=true end
  end
  gate.entity.disabled_by_script=hold
 end
 local item_demand={}
 for _,cell in ipairs(s.cells) do if cell.input_chest then
  local stock=s.entities[cell.input_chest].get_inventory(defines.inventory.chest)
  local machine=s.entities[cell.entity].get_inventory(cell.recipe and defines.inventory.crafter_input or defines.inventory.fuel)
  for _,input in ipairs(cell.inputs) do
   local amount=stock.get_item_count(input.name)+(machine and machine.get_item_count(input.name) or 0)
   local working=math.max(4*(s.ingredient_amounts[cell.group][input.name] or 1),math.min(20,input.target))
   if amount<working then item_demand[input.net]=true end
  end
 end end
 s.endpoint_intakes=s.endpoint_intakes or {}
 local stocks,targets={},{};local stocked=0
 for _,b in ipairs(plan.buffers) do
  local e=s.entities[b.entity]
  if b.kind=="fluid" then b.target=math.floor(e.get_fluid_capacity(1)*.65) end
  local amount=b.kind=="item" and e.get_inventory(defines.inventory.chest).get_item_count(b.name) or (e.get_fluid_contents()[b.name] or 0)
  stocks[b.net]=amount
  targets[b.net]=b.target
  if amount>=b.target then stocked=stocked+1 end
  local export=s.entities[b.export]
  -- Leave transfer headroom above the review reserve, so one native arm/pump
  -- cycle cannot repeatedly dip a stocked endpoint below its acceptance level.
  local headroom=b.kind=="item" and 2*prototypes.item[b.name].stack_size or math.floor(e.get_fluid_capacity(1)*.2)
  if b.kind=="fluid" then headroom=math.max(headroom,650) end
  if bulk_streams[b.name] then headroom=400 end
  local retain_process=s.phase=="warming" and b.kind=="fluid" and (string.find(b.name,"holmium",1,true)~=nil or string.find(b.name,"neodym",1,true)~=nil or b.name=="electrolyte")
  -- The isolated power boiler has no coproduct supply. Shared process steam
  -- must vent surplus from lubricant manufacture; its standby boiler is gated.
  export.disabled_by_script=b.net=="steam@power-demo" or retain_process or amount<b.target+headroom or (b.kind=="fluid" and fluid_demand[b.net]==true) or (b.kind=="item" and item_demand[b.net]==true)
  if b.kind=="item" then
   local intake=s.endpoint_intakes[b.net]
   if not intake or not intake.valid then
    intake=s.surface.find_entity("bulk-inserter",{e.position.x,e.position.y-1}) or s.surface.find_entity("ei-neo-loader",{e.position.x,e.position.y-1})
    s.endpoint_intakes[b.net]=assert(intake,"Missing endpoint intake: "..b.net)
   end
   -- Stop the terminal intake at its visible reserve. When consumers need
   -- items, a backed-up native belt gives their taps another chance to pick up
   -- instead of silently exporting the material that passed a swinging arm.
   intake.disabled_by_script=amount>=b.target+(item_demand[b.net] and 0 or headroom)
  end
 end
 local covered,required=0,0
 local chemistry_primed=true
 s.recipe_verified=s.recipe_verified or {}
 s.rate_credit=s.rate_credit or {}
 local rate_elapsed=(tick-(s.rate_tick or tick))/60;s.rate_tick=tick
 for _,cell in ipairs(s.cells) do
  local e=s.entities[cell.entity]
  local reserve_first=s.phase=="warming" and cell.recipe~=nil and e.products_finished>=10
  local input_short=false
  for _,input in ipairs(cell.inputs) do
   if (stocks[input.net] or 0)<targets[input.net] then input_short=true end
  end
  for _,port in ipairs(cell.fluid_ports) do if port.role=="input" and (stocks[port.net] or 0)<targets[port.net] then input_short=true end end
  if cell.input_chest then
   local inv=s.entities[cell.input_chest].get_inventory(defines.inventory.chest)
   for _,tap in ipairs(cell.taps) do
    local limit=tap.target
    if string.find(tap.name,"holmium",1,true) or string.find(tap.name,"neodym",1,true) then limit=20 end
    s.entities[tap.entity].disabled_by_script=s.paused or inv.get_item_count(tap.name)>=limit or (reserve_first and (stocks[tap.name] or 0)<(targets[tap.name] or 0))
   end
  end
  if cell.recipe then
   required=required+1
   local done=e.products_finished
   if prime_chemistry[cell.group] and done<10 then chemistry_primed=false end
   local selected=e.get_recipe()
   if done>=10 and selected and selected.name==cell.recipe then s.recipe_verified[cell.id]=true end
   if s.recipe_verified[cell.id] then covered=covered+1 end
   -- Bound catch-up after starvation. Accumulating allowance from map creation
   -- lets a late-starting consumer monopolize a shared feed for hours.
   -- The native finished counter includes productivity completions. Preserve
   -- the planned ordinary craft rate while retaining the utility bonus output.
   local rate=cell.rate*(productive_utilities[cell.group] and (1+(e.effects.productivity or 0)) or 1)
   local burst=math.max(2,math.min(20,rate*30))
   local credit=s.rate_credit[cell.id] or {amount=burst,finished=done}
   credit.amount=math.max(0,math.min(burst,credit.amount+rate_elapsed*rate)-(done-credit.finished))
   credit.finished=done;s.rate_credit[cell.id]=credit
   local fill=false
   for _,output in ipairs(cell.outputs) do if (stocks[output.net] or 0)<targets[output.net] or item_demand[output.net] then fill=true end end
   for _,port in ipairs(cell.fluid_ports) do
    if port.role=="output" and ((stocks[port.net] or 0)<targets[port.net] or fluid_demand[port.net]) then fill=true end
   end
   -- The excavation target determines most utility demand. Its deliberately
   -- oversized parallel machines must not exceed that target during prefill.
   local boostable=cell.group~="ei-excavator-running-fulgora" and cell.group~="ei-drill-fluid"
   e.disabled_by_script=s.paused or (reserve_first and input_short) or (credit.amount<1 and not (s.phase=="warming" and fill and boostable))
  elseif cell.group=="boiler-water-steam" then
   e.disabled_by_script=s.paused or (stocks.steam or 0)>=targets.steam
  end
 end
 s.chemistry_primed=s.chemistry_primed or chemistry_primed
 if s.phase=="warming" and not s.chemistry_primed then
  -- Prime the low-volume chemistry before the mining supply takes its full
  -- acid allocation. This only pauses native drill-fluid crafts during startup.
  for _,cell in ipairs(s.cells) do if cell.group=="ei-drill-fluid" then s.entities[cell.entity].disabled_by_script=true end end
 end
 s.covered=covered;s.stocked=stocked;s.required=required
 if s.demo_backup then
  for _,c in ipairs(s.cells) do if c.group=="power-steam-engine" then
   local engine=s.entities[c.entity]
   if (engine.get_fluid_contents().steam or 0)>0 then s.demo_backup.power_production=0 end
  end end
 end
 if covered>=required and stocked==#plan.buffers then
  if not s.ready_since then
   s.ready_since=tick;s.phase="stability"
   for _,c in ipairs(s.cells) do if c.recipe then s.baseline[c.id]=s.entities[c.entity].products_finished end end
  end
 end
 if s.ready_since and tick-s.ready_since>=108000 and s.phase=="stability" then
  local moving=true
  for _,c in ipairs(s.cells) do if c.recipe and s.entities[c.entity].products_finished<=s.baseline[c.id] then moving=false end end
  if moving and stocked==#plan.buffers and (s.transport_problems or 0)==0 then
   s.phase="ready";game.speed=1;report(tick);game.server_save("fulgora-campus-ready")
  end
 end
 if config.mode=="verify" then
  local v=s.verification
  if tick-v.tick==600 then
   for _,c in ipairs(s.cells) do if c.recipe then assert(s.entities[c.entity].products_finished==v.baseline[c.id],"Pause failed: "..c.group) end end
   v.pause_passed=true;s.paused=false
  elseif tick-v.tick>=36600 then
   local advanced=0
   for _,c in ipairs(s.cells) do if c.recipe then
    assert(s.entities[c.entity].products_finished>v.baseline[c.id],"No production after reload/resume: "..c.group)
    advanced=advanced+1
   end end
   report(tick)
   assert((s.transport_problems or 0)==0,"Transport fault after reload")
   helpers.write_file("campus/reload.json",helpers.table_to_json{pause_passed=v.pause_passed,advanced=advanced,required=s.required,elapsed_ticks=tick-v.tick},false)
   script.finish_test()
  end
 end
 if tick%600==0 then
  report(tick)
  for _,p in pairs(game.connected_players) do
   local root=p.gui.left.esir_campus
   if root then root.campus_status.caption=s.phase.." / "..covered.." machines / "..stocked.." stocked routes" end
  end
 end
 if script.test_arg=="probe" and tick-s.start_tick>=18000 and not s.probe_saved then
  s.probe_saved=true;report(tick);script.finish_test()
 end
 if config.mode=="warm" and s.phase~="ready" and tick-(s.last_progress_tick or s.start_tick)>=108000 then
  s.last_progress_tick=tick;report(tick);game.server_save("fulgora-campus-progress")
 end
end

script.on_init(construct)
script.on_event(defines.events.on_player_created,function(event) place_player(game.get_player(event.player_index)) end)
script.on_event(defines.events.on_player_joined_game,function(event) place_player(game.get_player(event.player_index)) end)
script.on_nth_tick(30,supervise)
script.on_event(defines.events.on_gui_click,function(event)
 local tags=event.element and event.element.valid and event.element.tags
 if not tags or tags.parent_gui~="esir_campus" or not tags.campus_action then return end
 local s=state();local player=game.get_player(event.player_index)
 if tags.campus_action=="pause" then s.paused=not s.paused
 elseif tags.campus_action=="power" then
  s.backup=not s.backup;for _,supply in ipairs(s.supplies) do supply.power_production=s.backup and 1e11 or 0 end
 elseif tags.campus_action=="visit" then
  s.review_districts=s.review_districts or {};s.review_districts[player.index]=tags.district
  local d=plan.districts[tags.district];player.teleport({d.x+30,d.y+45},s.surface);player.zoom=.55
 elseif tags.campus_action=="recipe" then
  local cell=s.cells[tags.cell];player.teleport({cell.x,cell.y},s.surface);player.zoom=.7
 elseif tags.campus_action=="save" then game.auto_save("fulgora-campus-review") end
 gui(player)
end)
commands.add_command("campus-report","Write native campus status",function(event) report(event.tick) end)
