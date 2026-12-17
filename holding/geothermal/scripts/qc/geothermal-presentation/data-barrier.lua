-- Private wall-slot witness; never modifies the shipping wall or vanilla wall.
local witness=table.deepcopy(data.raw.wall["stone-wall"])
witness.name="esir-qc-wall-slot-witness"
witness.hidden=true
witness.hidden_in_factoriopedia=true
witness.minable=nil
witness.visual_merge_group=87601
local colors={single={1,1,1},straight_horizontal={1,0.15,0.15},straight_vertical={0.2,1,0.2},
    corner_left_down={0.2,0.4,1},corner_right_down={1,0.8,0.1},t_up={1,0.1,1},
    ending_left={0.1,1,1},ending_right={1,0.4,0.1},filling={0.5,0.1,1}}
for key,color in pairs(colors) do
    local sprite=witness.pictures[key]
    if sprite.layers then
        for _,layer in ipairs(sprite.layers) do
            if not layer.draw_as_shadow then layer.tint=color end
        end
    else sprite.tint=color end
end
data:extend{witness}

-- The final review uses actual shipping pictures without a private override.
data:extend{{type="mod-data",name="esir-qc-barrier-final",data={
    wall=table.deepcopy(data.raw.wall["ei-geothermal-sterile-barrier"])}}}
