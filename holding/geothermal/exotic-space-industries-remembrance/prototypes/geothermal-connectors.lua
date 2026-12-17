--==============================================================================
-- ESIR FILE MAP
-- owns: geothermal native-art connector composition and presentation records
-- loaded_by: approved geothermal graphics and private presentation fixtures
-- cadence: data-final-fixes
-- forwarded_events: decorate, static_animation
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: approved connector review revisions
--==============================================================================
-- blueprint: .codex/esir/blueprints/geothermal.md#contract
local model = {}

---@class GeothermalConnectorPresentation
---@field owner string
---@field fluid_index integer
---@field connection_index integer
---@field position Vector
---@field direction defines.direction
---@field treatment string
---@field inward_anchor Vector
---@field pieces table<string, data.Sprite>
---@field frozen boolean
---@field layering table<string, integer>

---Decorate an existing normal port; never change its fluid ownership or geometry.
---@param box data.FluidBox
---@param owner string
---@param fluid_index integer
---@param connection_index integer
---@return GeothermalConnectorPresentation
function model.decorate(box,owner,fluid_index,connection_index)
    local connection=assert(box.pipe_connections[connection_index])
    assert(not connection.connection_type or connection.connection_type=="normal",
        "Geothermal artwork must not expose a linked or underground worker connection")
    local donor=assert(data.raw["pipe-to-ground"]["pipe-to-ground"])
    -- Native capture ba73cb7e confirms pipe_picture uses the neighboring tile
    -- origin. Move the donor elbow one tile inward so its aperture meets the
    -- existing boundary. Keep its proportions and engine-owned covers intact.
    box.pipe_picture=table.deepcopy(donor.pictures)
    box.pipe_picture_frozen=table.deepcopy(donor.frozen_patch)
    box.mirrored_pipe_picture=table.deepcopy(donor.pictures)
    box.mirrored_pipe_picture_frozen=table.deepcopy(donor.frozen_patch)
    for facing,shift in pairs{north={0,1},east={-1,0},south={0,-1},west={1,0}} do
        for _,property in ipairs{"pipe_picture","pipe_picture_frozen","mirrored_pipe_picture","mirrored_pipe_picture_frozen"} do
            local pictures=box[property]
            if pictures then
                local sprite=pictures[facing]
                local prior=sprite.shift or {0,0}
                sprite.shift={(prior.x or prior[1])+shift[1],(prior.y or prior[2])+shift[2]}
            end
        end
    end
    box.pipe_covers=table.deepcopy(donor.fluid_box.pipe_covers)
    box.pipe_covers_frozen=table.deepcopy(donor.fluid_box.pipe_covers_frozen)
    box.always_draw_covers=true
    box.draw_only_when_connected=false
    box.secondary_draw_orders={north=-1,east=1,south=1,west=1}
    return {owner=owner,fluid_index=fluid_index,connection_index=connection_index,
        position=table.deepcopy(connection.position),direction=connection.direction,
        treatment="native-underground-elbow",inward_anchor=table.deepcopy(connection.position),
        pieces=table.deepcopy(box.pipe_picture),frozen=donor.frozen_patch~=nil,
        layering=table.deepcopy(box.secondary_draw_orders)}
end

---Repeat every static leaf inside a moving composition without changing its cadence.
---@param sprite data.Sprite
---@param frames integer
---@param speed number
---@param advance number?
---@return data.Animation
function model.static_animation(sprite,frames,speed,advance)
    local result=table.deepcopy(sprite)
    local function leaf(value)
        if value.layers then
            for _,layer in ipairs(value.layers) do leaf(layer) end
        else
            value.frame_count=1;value.repeat_count=frames
            value.animation_speed=speed;value.max_advance=advance
        end
    end
    leaf(result)
    return result
end

return model
