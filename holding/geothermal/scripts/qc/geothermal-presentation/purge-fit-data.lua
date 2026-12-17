-- Private size comparison. Scaled old pixels are preview evidence only: final
-- artwork must be rerendered from a newly measured uniform model derivative.
local donor=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
local stock=data.raw["fluid-turret"]["flamethrower-turret"].fluid_box
local scales=require("__esir-qc-native-tests__.fixture-config").parameters.fit_scales
local function scale_sprites(value,factor)
    if type(value)~="table" then return end
    if value.filename or value.filenames or value.stripes then
        value.scale=(value.scale or 1)*factor
        local shift=value.shift or {0,0}
        value.shift={(shift.x or shift[1])*factor,(shift.y or shift[2])*factor}
    else for _,child in pairs(value) do scale_sprites(child,factor) end end
end
for index,factor in ipairs(scales) do
    local body=table.deepcopy(donor)
    body.name="esir-qc-purge-fit-"..index
    scale_sprites(body.graphics_set,factor)
    for _,state in ipairs{"folded","preparing","prepared","attacking","ending_attack","folding"} do
        scale_sprites(body[state.."_animation"],factor)
    end
    for _,shift in pairs(body.attack_parameters.gun_center_shift) do
        shift[1]=shift[1]*factor;shift[2]=shift[2]*factor
    end
    body.attack_parameters.gun_barrel_length=body.attack_parameters.gun_barrel_length*factor
    for _,field in ipairs{"pipe_covers","pipe_covers_frozen"} do
        body.fluid_box[field]=stock[field] and table.deepcopy(stock[field]) or nil
    end
    data:extend{body}
end
