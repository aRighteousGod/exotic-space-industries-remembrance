-- Private graphical probe; never included in the shipping mod.
for index,constant in ipairs{false,true} do
    local body=table.deepcopy(data.raw["assembling-machine"]["assembling-machine-1"])
    body.name="esir-geothermal-animation-probe-"..index
    body.minable=nil;body.next_upgrade=nil;body.energy_source={type="void"};body.energy_usage="1W"
    body.crafting_categories={"esir-geothermal-animation-probe"}
    body.fixed_recipe=nil
    body.graphics_set={animation={filename="__core__/graphics/empty.png",width=1,height=1},
        working_visualisations={{always_draw=true,constant_speed=constant,
            animation={filename="__esir-qc-native-tests__/graphics/clock-probe.png",
                width=64,height=64,line_length=4,frame_count=16,animation_speed=0.25}}}}
    data:extend{body}
end
data:extend{{type="recipe-category",name="esir-geothermal-animation-probe"},
    {type="recipe",name="esir-geothermal-animation-probe",categories={"esir-geothermal-animation-probe"},
        energy_required=1000,ingredients={},results={{type="item",name="iron-plate",amount=1}},hidden=true}}
