-- Private base-only review. Promote art and geometry together after native fit.
local assembly=data.raw["assembling-machine"]["ei-geothermal-quench-assembly"]
local donor=data.raw["assembling-machine"]["assembling-machine-2"].fluid_boxes[1]
assembly.collision_box={{-2.35,-1.35},{2.35,1.35}}
assembly.selection_box={{-2.5,-1.5},{2.5,1.5}}
assembly.fluid_boxes[1].pipe_connections[1].position={-1,-1}
assembly.fluid_boxes[2].pipe_connections[1].position={-1,1}
for index=1,2 do
    local box=assembly.fluid_boxes[index]
    for _,key in ipairs{"pipe_picture","pipe_picture_frozen","mirrored_pipe_picture",
        "mirrored_pipe_picture_frozen","pipe_covers","pipe_covers_frozen","secondary_draw_orders"} do
        box[key]=table.deepcopy(donor[key])
    end
    box.always_draw_covers=true
    box.draw_only_when_connected=false
end
assert(assembly.fluid_boxes[1].pipe_picture and assembly.fluid_boxes[1].pipe_covers)
assert(#assembly.fluid_boxes[3].pipe_connections==0 and #assembly.fluid_boxes[4].pipe_connections==0)
local animation={}
for index,direction in ipairs{"north","east","south","west"} do
    local layers={}
    for _,pass in ipairs{"body","shadow"} do
        layers[#layers+1]={filename="__esir-qc-native-tests__/graphics/quench-draft/"..pass..".png",
            width=crop.frame_width,height=crop.frame_height,y=(index-1)*crop.frame_height,
            scale=crop.scale,shift=crop.shift,frame_count=1,draw_as_shadow=pass=="shadow"}
    end
    animation[direction]={layers=layers}
end
assembly.graphics_set={animation=animation}

