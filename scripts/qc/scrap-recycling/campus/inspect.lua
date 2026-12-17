-- Private read-only prototype survey; replaced by the campus control at build.
-- blueprint: .codex/esir/blueprints/fulgora-campus.md#contract
script.on_init(function()
  local out={recipes={},entities={},items={},fluids={}}
  for name,p in pairs(prototypes.recipe) do
    out.recipes[name]={ingredients=p.ingredients,products=p.products,energy=p.energy,categories=p.categories}
  end
  for name,p in pairs(prototypes.entity) do
    if p.crafting_categories or p.type=="boiler" or p.type=="generator" or p.type=="offshore-pump" or p.type=="storage-tank" or p.belt_speed or p.type=="container" then
      local boxes={}
      for i,b in pairs(p.fluidbox_prototypes) do
        boxes[#boxes+1]={index=i,production_type=b.production_type,volume=b.get_volume(),filter=b.filter and b.filter.name,pipe_connections=b.pipe_connections}
      end
      out.entities[name]={type=p.type,collision_box=p.collision_box,selection_box=p.selection_box,
        categories=p.crafting_categories,crafting_speed=p.get_crafting_speed(),fluidboxes=boxes,module_inventory_size=p.module_inventory_size,
        belt_speed=p.belt_speed,max_underground_distance=p.max_underground_distance,inventory_size=p.get_inventory_size(defines.inventory.chest),
        vector_to_place_result=p.vector_to_place_result}
    end
  end
  for name,p in pairs(prototypes.item) do out.items[name]={stack_size=p.stack_size,localised_name=p.localised_name} end
  for name,p in pairs(prototypes.fluid) do out.fluids[name]={default_temperature=p.default_temperature,max_temperature=p.max_temperature} end
  helpers.write_file("campus-prototypes.json",helpers.table_to_json(out),false)
end)
