--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal machine sprite and inventory-icon registration, including alpha placeholders
-- loaded_by: prototypes/geothermal.lua
-- cadence: data-final-fixes
-- forwarded_events: apply
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: approved geothermal render manifests
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local model = {}
local alpha = require("prototypes/geothermal-alpha-assets")
local motion_assets = require("prototypes/geothermal-motion-assets")

---@class GeothermalAtlas
---@field width integer
---@field height integer
---@field scale number
---@field shift Vector

---@class GeothermalMachineAsset
---@field name string
---@field atlas GeothermalAtlas?
---@field body GeothermalAtlas?
---@field motion GeothermalAtlas?
local assets = {
    {
        name="boring-rig",
        body={width=620,height=604,scale=0.49991040274037013,
            shift={1.2497760068509254,-1.1404206062514692}},
        motion={width=228,height=232,scale=0.49991040274037013,
            shift={0,-0.9841986053951036}},
    },
}
for _,asset in ipairs(alpha.rigs) do assets[#assets+1]=asset end

---@param asset GeothermalMachineAsset
---@param part GeothermalAtlas
---@param role "base"|"motion"
---@return data.Animation4Way
local function rig_animation(asset,part,role)
    local result={}
    local static=role=="base"
    for _,direction in ipairs{"north","east","south","west"} do
        local path=ei_graphics_7_path.."graphics/entities/geothermal/"..asset.name
            .."/geothermal-"..asset.name.."-"..role.."-"..direction
        local body={filename=path..".png",width=part.width,height=part.height,
            scale=part.scale,shift=table.deepcopy(part.shift),
            frame_count=static and 1 or 32,line_length=static and 1 or 8,animation_speed=0.18}
        local effect=table.deepcopy(body)
        effect.filename=static and path.."_shadow.png" or path.."_light_additive.png"
        effect.draw_as_shadow=static
        effect.draw_as_glow=not static
        effect.blend_mode=static and "normal" or "additive"
        result[direction]={layers={body,effect}}
    end
    return result
end

---@param asset table Generated atlas record; deliberately static during alpha.
---@param index integer
---@param animated boolean
---@return table
local function alpha_layers(asset,index,animated)
    local layers={}
    for _,pass in ipairs{{suffix="",role="body"},{suffix="_shadow",role="shadow"},{suffix="_light_additive",role="glow"}} do
        if pass.role~="glow" or asset.glow then
            local sprite={filename=ei_graphics_7_path.."graphics/entities/geothermal/"..asset.name.."/"..asset.stem..pass.suffix..".png",
                width=asset.width,height=asset.height,y=(index-1)*asset.height,
                scale=asset.scale,shift=table.deepcopy(asset.shift),
                draw_as_shadow=pass.role=="shadow",draw_as_glow=pass.role=="glow",
                blend_mode=pass.role=="glow" and "additive" or "normal"}
            if animated then sprite.frame_count=1;sprite.line_length=1 end
            layers[#layers+1]=sprite
        end
    end
    return {layers=layers}
end

---@param name string
local function alpha_icon(name)
    for _,kind in ipairs{"assembling-machine","generator","heat-pipe","wall","item","recipe"} do
        local prototype=data.raw[kind]["ei-geothermal-"..name]
        if prototype then
            prototype.icons=nil;prototype.icon=ei_graphics_7_path.."graphics/items/geothermal-"..name..".png"
            prototype.icon_size=128;prototype.icon_mipmaps=3
            if kind=="item" then prototype.pictures=nil end
        end
    end
end

---@class GeothermalMotionPart: GeothermalAtlas
---@field glow boolean
---@class GeothermalMotionAsset
---@field name string
---@field kind string
---@field mode "native"|"native-full"|"worker"|"ambient"|"generator"
---@field base GeothermalMotionPart?
---@field motion GeothermalMotionPart?
---@field full GeothermalMotionPart? Transparent chambers require a combined beauty pass.

---@param asset GeothermalMotionAsset
---@param role "base"|"motion"|"full"
---@param direction string
---@param repeat_static boolean?
---@return data.Animation[]
local function motion_layers(asset,role,direction,repeat_static)
    local part=asset[role];local static=role=="base"
    local path=ei_graphics_7_path.."graphics/entities/geothermal/"..asset.name
        .."/geothermal-"..asset.name.."-"..role.."-"..direction
    local body={filename=path..".png",width=part.width,height=part.height,
        scale=part.scale,shift=table.deepcopy(part.shift),frame_count=static and 1 or 32,
        line_length=static and 1 or 8,animation_speed=0.18}
    if static and repeat_static then body.repeat_count=32 end
    local shadow=table.deepcopy(body);shadow.filename=path.."_shadow.png";shadow.draw_as_shadow=true
    local layers={body,shadow}
    if part.glow then
        local glow=table.deepcopy(body);glow.filename=path.."_light_additive.png"
        glow.draw_as_glow=true;glow.blend_mode="additive";layers[#layers+1]=glow
    end
    return layers
end

---@param asset GeothermalMotionAsset
local function apply_motion(asset)
    local entity=data.raw[asset.kind]["ei-geothermal-"..asset.name]
    local fixed,moving={},{}
    if asset.mode=="native-full" then
        -- Transparent chamber walls and the enclosed organism share one beauty
        -- pass; a solid fixed-body holdout would hide the native moving interior.
        for _,direction in ipairs{"north","east","south","west"} do
            fixed[direction]={layers=motion_layers(asset,"full",direction)}
        end
        entity.graphics_set={animation=fixed};return
    end
    for _,direction in ipairs{"north","east","south","west"} do
        local base=motion_layers(asset,"base",direction,asset.mode=="generator")
        local animation=motion_layers(asset,"motion",direction)
        if asset.mode=="generator" then
            for _,layer in ipairs(animation) do base[#base+1]=layer end
            fixed[direction]={animation={layers=base}}
        else fixed[direction]={layers=base};moving[direction]={layers=animation} end
    end
    if asset.mode=="generator" then entity.pictures=fixed;return end
    entity.graphics_set={animation=fixed}
    local owner=asset.mode=="worker" and data.raw["assembling-machine"][entity.name.."-worker"] or entity
    owner.graphics_set.working_visualisations={{always_draw=true,constant_speed=asset.mode=="ambient",
        render_layer="object",secondary_draw_order=10,north_animation=moving.north,east_animation=moving.east,
        south_animation=moving.south,west_animation=moving.west}}
end

function model.apply()
    for _,asset in ipairs(assets) do
        local name = "ei-geothermal-"..asset.name
        local path = ei_graphics_7_path.."graphics/entities/geothermal/"..asset.name.."/"
        if asset.body then
            data.raw["assembling-machine"][name].graphics_set={animation=rig_animation(asset,asset.body,"base")}
            local motion=rig_animation(asset,assert(asset.motion),"motion")
            local worker=data.raw["assembling-machine"][name.."-worker"]
            -- The public supply magazine owns the fixed silhouette. Its native
            -- worker owns the occluded moving parts and the animation cadence.
            worker.graphics_set.working_visualisations={{
                always_draw=true,render_layer="object",secondary_draw_order=10,
                north_animation=motion.north,east_animation=motion.east,
                south_animation=motion.south,west_animation=motion.west,
            }}
        else
            local atlas=assert(asset.atlas)
            local animation = {}
            for index,direction in ipairs{"north","east","south","west"} do
                local layers = {}
                for _,pass in ipairs{
                    {suffix="",role="base"},
                    {suffix="_shadow",role="shadow"},
                    {suffix="_light_additive",role="glow"},
                } do
                    layers[#layers+1] = {
                        filename=path.."geothermal-"..asset.name..pass.suffix..".png",
                        width=atlas.width, height=atlas.height,
                        y=(index-1)*4*atlas.height,
                        scale=atlas.scale, shift=table.deepcopy(atlas.shift),
                        frame_count=32, line_length=8, animation_speed=0.18,
                        draw_as_shadow=pass.role=="shadow",
                        draw_as_glow=pass.role=="glow",
                        blend_mode=pass.role=="glow" and "additive" or "normal",
                    }
                end
                animation[direction] = {layers=layers}
            end
            -- Each native Animation4Way direction selects its own 32-frame atlas band.
            data.raw["assembling-machine"][name].graphics_set = {animation=animation}
        end
        local icon = ei_graphics_7_path.."graphics/items/geothermal-"..asset.name..".png"
        for _,kind in ipairs{"assembling-machine","item","recipe"} do
            local prototype = data.raw[kind][name]
            prototype.icons = nil
            prototype.icon = icon
            prototype.icon_size = 128
            prototype.icon_mipmaps = 3
            if kind=="item" then prototype.pictures=nil end
        end
    end
    -- User-selected alpha pass: complete static directional renders are usable
    -- placeholders. Partial motion, connector polish and strict art review remain staged.
    local motion_by_name={}
    for _,asset in ipairs(motion_assets) do motion_by_name[asset.name]=true end
    for _,asset in ipairs(alpha.machines) do
        local entity=data.raw[asset.kind]["ei-geothermal-"..asset.name]
        if asset.kind=="heat-pipe" then
            for key in pairs(entity.connection_sprites) do entity.connection_sprites[key]={alpha_layers(asset,1,false)} end
            entity.heat_glow_sprites=nil
        elseif not motion_by_name[asset.name] then
            local facings={}
            for index,direction in ipairs{"north","east","south","west"} do
                local animation=alpha_layers(asset,index,true)
                facings[direction]=asset.kind=="generator" and {animation=animation} or animation
            end
            if asset.kind=="generator" then entity.pictures=facings
            else
                entity.graphics_set={animation=facings}
            end
        end
        local worker=asset.kind=="assembling-machine" and data.raw["assembling-machine"][entity.name.."-worker"]
        if worker then
            -- Keep the linked worker's base invisible before applying reviewed
            -- moving parts; retired alpha body paths must never be re-emitted.
            worker.graphics_set={animation={filename="__core__/graphics/empty.png",width=1,height=1}}
        end
        alpha_icon(asset.name)
    end
    local wall=data.raw.wall["ei-geothermal-sterile-barrier"]
    wall.pictures={}
    for key,asset in pairs(alpha.wall) do
        asset.name="sterile-barrier"
        wall.pictures[key]={alpha_layers(asset,1,false)}
    end
    -- Native wall slots ignore the north neighbour: that neighbour owns the
    -- south-going bridge. Retained alpha sheets use the opposite end labels and
    -- a centred half-length vertical arm; compose their pixels into native joins.
    local pictures=wall.pictures
    pictures.ending_left,pictures.ending_right=pictures.ending_right,pictures.ending_left
    local vertical=table.deepcopy(pictures.straight_vertical[1])
    for _,layer in ipairs(vertical.layers) do layer.shift[2]=layer.shift[2]+0.5 end
    ---@param cap data.SpriteVariations
    ---@return data.SpriteVariations
    local function wall_junction(cap)
        local layers=table.deepcopy(vertical.layers)
        for _,layer in ipairs(cap[1].layers) do layers[#layers+1]=table.deepcopy(layer) end
        return {{layers=layers}}
    end
    pictures.straight_vertical={vertical}
    pictures.corner_left_down=wall_junction(pictures.ending_left)
    pictures.corner_right_down=wall_junction(pictures.ending_right)
    pictures.t_up=wall_junction(pictures.straight_horizontal)
    -- Filling patches close dense wall interiors; they are not cross junctions.
    pictures.filling=table.deepcopy(data.raw.wall["stone-wall"].pictures.filling)
    alpha_icon("sterile-barrier")
    -- Reviewed motion replaces the corresponding alpha body only. Native
    -- crafting/generator clocks remain authoritative; ambient mode is explicitly
    -- cosmetic and does not signal pumping, power or containment availability.
    for _,asset in ipairs(motion_assets) do apply_motion(asset) end
    local entity=data.raw["fluid-turret"]["ei-geothermal-purge-turret"]
    require("__foam-cannon-library__.cannon").apply{
        entity=entity,stream=data.raw.stream["ei-geothermal-sterilant-stream"],fluid="ei-geothermal-sterilant"}
    for _,kind in ipairs{"item","recipe"} do
        local prototype=data.raw[kind][entity.name]
        prototype.icons=nil;prototype.icon=entity.icon
        prototype.icon_size=128;prototype.icon_mipmaps=3
        if kind=="item" then prototype.pictures=nil end
    end
end

return model
