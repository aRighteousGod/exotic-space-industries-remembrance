--==============================================================================
-- ESIR FILE MAP
-- owns: reviewed Mantle Bloom sprite and matching icon registration
-- loaded_by: data.lua after prototypes/mantle-bloom.lua
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: generated Bloom atlas catalogue
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
local assets=require("prototypes/mantle-bloom-assets")
for _,asset in ipairs(assets.organs) do
    local prototype=data.raw["simple-entity-with-force"]["ei-mantle-bloom-"..asset.name]
    local path=ei_graphics_7_path.."graphics/entities/mantle-bloom/"..asset.name.."/mantle-bloom-"..asset.name
    local body={filename=path..".png",width=asset.width,height=asset.height,
        scale=asset.scale,shift=asset.shift,frame_count=32,line_length=8,animation_speed=asset.speed}
    local shadow=table.deepcopy(body)
    shadow.filename=path.."_shadow.png";shadow.draw_as_shadow=true
    local layers={body,shadow}
    if asset.glow then
        local glow=table.deepcopy(body)
        glow.filename=path.."_light_additive.png";glow.draw_as_glow=true;glow.blend_mode="additive"
        layers[#layers+1]=glow
    end
    -- Native pictures take precedence over animations. Remove only presentation
    -- fields; hostile ownership, collision, loot and combat remain authoritative.
    prototype.picture=nil;prototype.pictures=nil
    prototype.animations={{layers=layers}}
    prototype.random_variation_on_create=false
    prototype.icons=nil
    prototype.icon=ei_graphics_7_path.."graphics/items/mantle-bloom-"..asset.name..".png"
    prototype.icon_size=128;prototype.icon_mipmaps=3
end

---@param asset table Generated unit atlas record.
---@param action "move"|"attack"
---@return RotatedAnimation
local function unit_animation(asset,action)
    local frame=asset[action]
    local path=ei_graphics_7_path.."graphics/entities/mantle-bloom/"..asset.name.."/mantle-bloom-"..asset.name.."-"..action
    local body={filename=path..".png",width=frame.width,height=frame.height,scale=frame.scale,shift=frame.shift,
        frame_count=16,line_length=16,direction_count=16,apply_projection=true,counterclockwise=false,
        animation_speed=action=="attack" and 0.4 or 1,usage="enemy"}
    local shadow=table.deepcopy(body)
    shadow.filename=path.."_shadow.png";shadow.draw_as_shadow=true
    local layers={body,shadow}
    if frame.glow then
        local glow=table.deepcopy(body)
        glow.filename=path.."_light_additive.png";glow.draw_as_glow=true;glow.blend_mode="additive"
        layers[#layers+1]=glow
    end
    return {layers=layers}
end
for _,asset in ipairs(assets.units or {}) do
    local prototype=data.raw.unit["ei-mantle-bloom-"..asset.name]
    prototype.run_animation=unit_animation(asset,"move")
    prototype.attack_parameters.animation=unit_animation(asset,"attack")
    prototype.icons=nil
    prototype.icon=ei_graphics_7_path.."graphics/items/mantle-bloom-"..asset.name..".png"
    prototype.icon_size=128;prototype.icon_mipmaps=3
    -- The owned mantle collapse remains authoritative; a vanilla biter corpse
    -- would show unrelated anatomy after the bespoke organism dies.
    prototype.corpse=nil
end
require("prototypes/mantle-bloom-ground").apply(require("prototypes/mantle-bloom-ground-assets"),ei_graphics_7_path.."graphics/")
