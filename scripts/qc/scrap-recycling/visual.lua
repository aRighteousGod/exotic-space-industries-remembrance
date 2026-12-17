-- Private graphical fixture: native handcraft, belt readability, body and scene.
local config=require("fixture-config")
local functional_only=script.test_arg=="functional"
local checks,events,frames={},{},{}
local state
local function check(name,ok)
 checks[#checks+1]={name=name,passed=not not ok};assert(ok,name)
end
local function marker(passed,detail)
 helpers.write_file("scrap-salvage-visual.json",helpers.table_to_json{passed=passed,detail=detail,
  run_id=config.run_id,input_hash=config.input_hash,checks=checks,frames=frames,handcraft_events=events,
  blocked_state=state and state.blocked_state,
  scope="Native recycler execution, output blocking, connected-player handcraft requested by API; rendered machine, belts and actual Factoriopedia"},false)
end
local function capture(player,path,surface,position,zoom,gui)
 game.take_screenshot{player=player,by_player=player,surface=surface,position=position,resolution={1600,1000},zoom=zoom,
  path="scrap-salvage/"..path..".png",show_gui=gui or false,show_entity_info=false,force_render=true,hide_clouds=true,hide_fog=true}
 frames[#frames+1]={path="scrap-salvage/"..path..".png",tick=game.tick}
end
script.on_event(defines.events.on_player_crafted_item,function(event)
 events[#events+1]={recipe=event.recipe.name,tick=event.tick}
end)
local hand={
 {"seized-drive-unit",{"ei-gear-cassette","ei-winding-pack","ei-structural-cage"}},
 {"burnt-storm-regulator",{"ei-power-cradle","ei-winding-pack","ei-structural-cage"}},
 {"gear-cassette",{"ei-iron-mechanical-parts","ei-copper-mechanical-parts","ei-steel-mechanical-parts"}},
 {"pressure-sequencer",{"rp-steam-soul","rp-steam-calculator"}},
 {"sealed-coolant-cassette",{"ei-saturated-ceramic-wick"}},
}
local slugs={"seized-drive-unit","burnt-storm-regulator","crushed-control-cabinet","buckled-traverse-carriage","stalled-pneumatic-controller",
 "gear-cassette","winding-pack","power-cradle","logic-rack","structural-cage","lattice-cartridge","pressure-sequencer","iron-scrap","steel-scrap"}
local recyclables={}
for i=1,12 do recyclables[#recyclables+1]=slugs[i] end
for _,row in ipairs(require("expected").outer) do recyclables[#recyclables+1]=row[1] end
for _,slug in ipairs(require("expected").items) do slugs[#slugs+1]=slug end
for _,slug in ipairs(require("expected").holmium.items) do slugs[#slugs+1]=slug end
local function prepare(surface)
 surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
 for _,entity in ipairs(surface.find_entities_filtered{area={{-32,-40},{32,36}}}) do if entity.type~="character" then entity.destroy() end end
 local tiles={};for x=-32,32 do for y=-40,36 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end;surface.set_tiles(tiles)
 surface.daytime=0;surface.freeze_daytime=true
end
local function step(tick)
 if game.simulation then return end
 local player=game.connected_players[1];if not player then return end
 if not state then
  state={start=tick,index=1};game.tick_paused=false
  check("complex-startup",settings.startup["ei-scrap-recycling-mode"].value=="complex")
  local surface=game.create_surface("salvage-visual",{width=96,height=96});prepare(surface)
  player.teleport({-9,-6},surface)
  if not player.character then player.set_controller{type=defines.controllers.god};assert(player.create_character()) end
  player.cheat_mode=false;player.opened=nil
  local force=player.force
  for _,tech in ipairs({"recycling","holmium-processing"}) do force.technologies[tech].researched=true end
  state.surface=surface
  state.machine=assert(surface.create_entity{name="ei-reclamation-furnace",position={0,0},force=force})
  surface.create_entity{name="substation",position={5,0},force=force}
  local power=surface.create_entity{name="electric-energy-interface",position={8,0},force=force}
  power.power_production=1e9;power.electric_buffer_size=1e9;power.power_usage=0
  state.recyclers={}
  for i,slug in ipairs(recyclables) do
   local position={-20+((i-1)%6)*8,-17-math.floor((i-1)/6)*8}
   local recycler=assert(surface.create_entity{name="recycler",position=position,force=force})
   local substation=assert(surface.create_entity{name="substation",position={position[1]+3,position[2]},force=force})
   local supply=assert(surface.create_entity{name="electric-energy-interface",position={position[1]+3,position[2]+3},force=force})
   supply.power_production=1e9;supply.electric_buffer_size=1e9;supply.power_usage=0
   check("seed-recycler-"..slug,recycler.get_inventory(defines.inventory.crafter_input).insert{name="ei-"..slug,count=1}==1)
   state.recyclers[#state.recyclers+1]={entity=recycler,slug=slug}
  end
  state.blocked=assert(surface.create_entity{name="ei-reclamation-furnace",position={0,-9},force=force})
  surface.create_entity{name="substation",position={5,-9},force=force}
  local blocked_power=surface.create_entity{name="electric-energy-interface",position={8,-9},force=force}
  blocked_power.power_production=1e9;blocked_power.electric_buffer_size=1e9;blocked_power.power_usage=0
  check("seed-blocked-furnace",state.blocked.get_inventory(defines.inventory.crafter_input).insert{name="ei-seized-drive-unit",count=2}==2)
  for i,slug in ipairs(slugs) do
   local x=-21+((i-1)%15)*3
   local row=9*math.floor((i-1)/15)
   for y=8+row,13+row do
    local belt=surface.create_entity{name="transport-belt",position={x,y},direction=defines.direction.south,force=force}
    for lane=1,2 do belt.get_transport_line(lane).insert_at_back{name="ei-"..slug,count=1} end
   end
  end
  state.cold=game.planets.aquilo.create_surface();prepare(state.cold)
  state.frozen=assert(state.cold.create_entity{name="ei-reclamation-furnace",position={0,0},force=force})
  return
 end
 if state.done then return end
 if tick-state.start>3000 then error("Salvage graphical fixture timed out") end
 local machine=state.machine
 for _,row in ipairs(state.recyclers) do
  local recipe=row.entity.get_recipe()
  if recipe then row.selected=recipe.name=="ei-"..row.slug.."-recycling" end
 end
 if not state.block_deadline then
  local recipe=state.blocked.get_recipe()
  if recipe then
   check("blocked-furnace-selected",recipe.name=="ei-reclaim-seized-drive-unit")
   check("blocked-before-first-product",state.blocked.products_finished==0)
   local output=state.blocked.get_output_inventory()
   check("blocked-output-four-slots",#output==4 and #recipe.products==4)
   state.block_stacks={}
   for slot,product in ipairs(recipe.products) do
    local count=prototypes.item[product.name].stack_size
    check("seed-blocker-"..product.name,output[slot].set_stack{name=product.name,count=count})
    check("inserted-blocker-"..product.name,output.get_item_count(product.name)==count)
    state.block_stacks[product.name]=count
   end
   state.block_deadline=tick+math.ceil(recipe.energy*60)*3+120
  end
 end
 if state.block_deadline and not state.unblocked and tick>=state.block_deadline then
  check("blocked-furnace-powered",state.blocked.energy>0)
  local blocked_recipe=state.blocked.get_recipe()
  state.blocked_state={status=state.blocked.status,recipe=blocked_recipe and blocked_recipe.name,
   progress=state.blocked.crafting_progress,products=state.blocked.products_finished,
   contents=state.blocked.get_output_inventory().get_contents()}
  for name,value in pairs(defines.entity_status) do if value==state.blocked.status then state.blocked_state.status_name=name end end
  -- A completed craft can wait in the native furnace's internal result buffer.
  -- Two inputs prove it cannot continue while all four actual product stacks are full.
  check("blocked-furnace-stopped",state.blocked.products_finished<2)
  for name,count in pairs(state.block_stacks) do
   check("blocked-stack-preserved-"..name,state.blocked.get_output_inventory().get_item_count(name)==count)
  end
  state.blocked.get_output_inventory().clear();state.unblocked=tick
 end
 machine.get_inventory(defines.inventory.crafter_input).insert{name="ei-seized-drive-unit",count=50}
 machine.get_output_inventory().clear()
 if state.index<=#hand then
  local row=hand[state.index];local recipe="ei-"..row[1].."-dismantling"
  if not state.craft_start then
   player.get_main_inventory().clear();check(recipe.."-inserted",player.insert{name="ei-"..row[1],count=1}==1)
   check(recipe.."-available",player.force.recipes[recipe].enabled)
   check(recipe.."-accepted",player.begin_crafting{count=1,recipe=recipe}==1)
   state.craft_start=tick;return
  end
  if tick-state.craft_start>600 then error("Handcraft timed out: "..recipe) end
  if tick-state.craft_start<10 or player.crafting_queue_size>0 then return end
  check(recipe.."-input-consumed",player.get_item_count("ei-"..row[1])==0)
  local observed=false;for _,event in ipairs(events) do if event.recipe==recipe then observed=true end end
  check(recipe.."-native-event",observed)
  for _,name in ipairs(row[2]) do check(recipe.."-output-"..name,player.get_item_count(name)>=1) end
  state.index=state.index+1;state.craft_start=nil;return
 end
 if not state.opened then
  if machine.products_finished<1 or machine.crafting_progress<=0 or not state.frozen.frozen then return end
  if not state.unblocked or state.blocked.products_finished<2 then return end
  check("connected-native-character",player.connected and player.character~=nil and not player.cheat_mode)
  check("unblocked-furnace-completed",state.blocked.products_finished==2)
  check("unblocked-furnace-slag",state.blocked.get_output_inventory().get_item_count("ei-slag")==2)
  for _,row in ipairs(state.recyclers) do
   check("recycler-selected-"..row.slug,row.selected)
   check("recycler-completed-"..row.slug,row.entity.products_finished==1)
   check("recycler-input-consumed-"..row.slug,row.entity.get_inventory(defines.inventory.crafter_input).is_empty())
  end
  check("active-machine",machine.products_finished>0)
  check("actual-frozen-machine",state.frozen.is_freezable and state.frozen.frozen)
  if functional_only then state.done=true;marker(true);script.finish_test(true);return end
  capture(player,"machine-active",state.surface,{0,0},3,false)
  capture(player,"machine-frozen",state.cold,{0,0},3,false)
  capture(player,"belt-items",state.surface,{0,19},0.85,false)
  player.cheat_mode=true;player.opened=nil
  player.open_factoriopedia_gui(prototypes.entity["ei-reclamation-furnace"])
  state.opened=tick;return
 end
 if tick-state.opened==60 then capture(player,"factoriopedia-initial",player.surface,player.position,1,true) end
 if tick-state.opened==300 then capture(player,"factoriopedia-running",player.surface,player.position,1,true) end
 if tick-state.opened>=330 then state.done=true;marker(true) end
end
local probed=false
remote.add_interface("esir-salvage-visual",{probe=function()
 if probed then return end
 local entity=game.surfaces[1].find_entity("ei-reclamation-furnace",{0,0})
 if game.simulation and entity and entity.products_finished>1 then
  local recipe=entity.get_recipe()
  local passed=recipe and recipe.name=="ei-reclaim-seized-drive-unit" and entity.energy>0 and not entity.frozen
  helpers.write_file("scrap-salvage-simulation.json",helpers.table_to_json{passed=not not passed,
   run_id=config.run_id,input_hash=config.input_hash,simulation=true,products=entity.products_finished,energy=entity.energy},false)
  probed=true
 end
end})
script.on_init(function()
 local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
 for name,prototype in pairs(prototypes.mod_setting) do defaults[prototype.setting_type][name]=prototype.default_value end
 helpers.write_file("native-setting-defaults.json",helpers.table_to_json{run_id=config.run_id,suite=config.suite,profile=config.profile,
  phase=config.phase,input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
 if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true) end
end)
script.on_event(defines.events.on_tick,function(event)
 local ok,err=pcall(step,event.tick)
 if not ok then marker(false,tostring(err));state=state or {};state.done=true;if functional_only then script.finish_test(false) end end
end)
