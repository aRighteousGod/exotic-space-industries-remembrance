--==============================================================================
-- ESIR FILE MAP
-- owns: native grounded contact art and countdown-selected cocoon pulse layers
-- loaded_by: prototypes/mantle-bloom-graphics.lua and private presentation fixtures
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: reviewed ground/upper atlas catalogue
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
local config=require("lib/geothermal-config")
local model={}

---@param frame table Atlas dimensions, registration and relative pass filenames.
---@param root string Graphics root including trailing slash.
---@param index integer Zero-based static frame index.
---@param factor number Native size multiplier; one-tile art reuses two-tile sources.
---@param cycle integer? Native frames in the selected state animation.
---@return table[]
local function layers(frame,root,index,factor,cycle)
    local result={}
    for _,role in ipairs{"body","shadow","glow"} do
        if frame[role] then
            local leaf={filename=root..frame[role],width=frame.width,height=frame.height,
                x=(index%frame.columns)*frame.width,y=math.floor(index/frame.columns)*frame.height,
                scale=frame.scale*factor,shift={frame.shift[1]*factor,frame.shift[2]*factor},
                draw_as_shadow=role=="shadow",draw_as_glow=role=="glow",
                blend_mode=role=="glow" and "additive" or "normal"}
            if cycle then leaf.frame_count=cycle;leaf.line_length=frame.columns;leaf.animation_speed=0.1 end
            result[#result+1]=leaf
        end
    end
    return result
end

---@param assets table Reviewed generated catalogue; an empty catalogue retains alpha art.
---@param root string Graphics root including trailing slash.
---@param partial boolean? Private fixtures may inspect one upper band before full promotion.
function model.apply(assets,root,partial)
    local encasement=assets.encasement
    if encasement then
        local ground=encasement.ground
        local cocoon=data.raw["simple-entity-with-force"]["ei-mantle-bloom-cocoon"]
        local contact=data.raw["simple-entity-with-owner"]["ei-mantle-bloom-contact"]
        local source_band={[2]=1,[3]=2,[5]=3,[9]=4}
        assert(ground.count==16,"Encasement needs every ground size and rescue stage")
        cocoon.picture=nil;cocoon.pictures=nil;cocoon.animations={};cocoon.lower_pictures={}
        cocoon.render_layer="higher-object-above";cocoon.lower_render_layer="lower-object"
        cocoon.random_variation_on_create=false;contact.pictures={}
        for band,size in ipairs(config.encasement_size_bands) do
            local source_size=size==1 and 2 or size
            local factor=size==1 and 0.5 or 1
            local upper=encasement.upper[source_size]
            assert(not upper or upper.cycle==1 or upper.cycle==32,"Invalid encasement pulse cycle")
            assert(not upper or #upper.stages==4,"Encasement needs four upper stages")
            assert(partial or upper and upper.cycle==32,"Shipping encasement needs every animated size band")
            for stage=1,4 do
                local index=(band-1)*4+stage
                local ground_index=(assert(source_band[source_size])-1)*4+stage-1
                cocoon.lower_pictures[index]={layers=layers(ground,root,ground_index,factor)}
                if upper then
                    local frame=table.deepcopy(upper)
                    for role,filename in pairs(assert(upper.stages[stage])) do frame[role]=filename end
                    assert(frame.body and frame.shadow,"Upper tissue needs body and shadow passes")
                    -- Static pilots use one shared four-frame atlas. Production
                    -- uses four separate 32-frame bands, each starting at zero.
                    cocoon.animations[index]={layers=layers(frame,root,upper.cycle==1 and stage-1 or 0,factor,upper.cycle)}
                else
                    cocoon.animations[index]={filename="__core__/graphics/empty.png",width=1,height=1,frame_count=1}
                end
                if stage==1 then contact.pictures[band]=table.deepcopy(cocoon.lower_pictures[index]) end
            end
        end
        if encasement.icon then
            cocoon.icons=nil;cocoon.icon=root..encasement.icon;cocoon.icon_size=128;cocoon.icon_mipmaps=3
        end
    end
    if assets.blight then
        local frame=assets.blight
        local blight=data.raw["simple-entity-with-force"]["ei-mantle-bloom-blight"]
        blight.picture=nil;blight.animations=nil;blight.pictures={};blight.render_layer="lower-object"
        for index=0,frame.count-1 do blight.pictures[index+1]={layers=layers(frame,root,index,1)} end
        blight.random_variation_on_create=true
        if frame.icon then blight.icons=nil;blight.icon=root..frame.icon;blight.icon_size=128;blight.icon_mipmaps=3 end
    end
end
return model
