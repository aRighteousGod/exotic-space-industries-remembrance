-- Private native survey of recipe-specific merged fluid storage and its ports.
-- blueprint: .codex/esir/blueprints/fulgora-campus.md#contract
local coverage=require("campus-coverage")
script.on_init(function()
 local surface=game.surfaces[1]
 surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
 local out={}
 for _,node in ipairs(coverage.nodes) do
  local e=assert(surface.create_entity{name=node.machine,position={0,0},force="player"})
  if node.recipe and e.type=="assembling-machine" then e.set_recipe(node.recipe) end
  local row={input={},output={}}
  for i=1,e.fluids_count do
   local p=e.get_fluid_box_prototype(i)
   if p then
    local boxes=p.object_name and {p} or p
    local ids={};for _,b in ipairs(boxes) do ids[#ids+1]=b.index end
    local role=boxes[1].production_type
    if row[role] then row[role][#row[role]+1]=ids end
   end
  end
  out[node.id]=row;e.destroy()
 end
 helpers.write_file("campus-fluid-groups.json",helpers.table_to_json(out),false)
end)
