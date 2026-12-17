-- blueprint: .codex/esir/blueprints/plasma-effect-library.md#contract
-- Public data-stage API. No prototype is registered by require().
local root="__helios-plasma-effects__"
local ground=require(root..".ground")
local trails=require(root..".trails")
local hits=require(root..".hit_effects")
local particles=require(root..".lib.particles")
local M={}

local components={"flight","explosion","hit","scar","ground"}
local known={flight=true,explosion=true,hit=true,scar=true,ground=true}
local function ensure(prototype)
    local group=data.raw[prototype.type]
    if not (group and group[prototype.name]) then data:extend({prototype}) end
end

local function positive_scale(value,label,default)
    if value==nil then return default end
    assert(type(value)=="number" and value>0 and value<math.huge,label.." must be a finite positive number")
    return value
end

local function suffix(size)
    if size==1 then return "" end
    local digits=string.format("%.17g",size):gsub("%.","p"):gsub("%+","")
    return "-s"..digits
end

local function resize(layer,size)
    layer.scale=(layer.scale or 1)*size
    if layer.shift then layer.shift={layer.shift[1]*size,layer.shift[2]*size} end
end

---@class HeliosRegistrationOptions
---@field scale? number Overall visual size. Defaults to 1.
---@field flight_scale? number Absolute size of the orb and trail. Defaults to scale.
---@field components? string[] Omit to select all five components.

---@param key string Family ID from the README.
---@param selection? string[]|HeliosRegistrationOptions
---@return table fx Fresh caller-owned descriptors and an ordered impact_effects array.
function M.register(key,selection)
    local spec=assert(ground[key],"Unknown plasma family: "..tostring(key))
    local scale=positive_scale(selection and selection.scale,"scale",1)
    local flight=positive_scale(selection and selection.flight_scale,"flight_scale",scale)
    local impact_suffix=suffix(scale)
    local selected=selection
    if selection and (selection.components or selection.scale or selection.flight_scale) then
        selected=selection.components or (#selection>0 and selection) or components
    end
    local want={}
    for _,part in ipairs(selected or components) do
        assert(known[part],"Unknown plasma component: "..tostring(part))
        want[part]=true
    end
    local directory=root.."/"..key.."/"
    local name="esir-plasma-fx-"..key
    local fx={impact_effects={}}
    local art
    if want.flight or want.explosion then art=require(root.."."..key..".layers")(directory) end
    if want.flight then
        local trail=trails(key,directory,art.flight)
        local hue=spec.hue
        table.insert(trail.animation.layers,1,{filename="__core__/graphics/light-medium.png",width=300,height=290,
            direction_count=1,frame_count=1,repeat_count=art.flight.layers[1].frame_count,
            scale=4.4*32/300,draw_as_light=true,tint={hue[1]*.5,hue[2]*.5,hue[3]*.5,1}})
        if flight~=1 then
            for _,layer in ipairs(trail.animation.layers) do resize(layer,flight) end
            local wake=trail.prototype
            wake.name=wake.name..suffix(flight)
            resize(wake.animation,flight)
            resize(wake.glow_animation,flight)
            local emitter=trail.smoke[1]
            emitter.name=wake.name
            for _,v in ipairs({emitter.position,emitter.deviation}) do
                v[1],v[2]=v[1]*flight,v[2]*flight
            end
        end
        ensure(trail.prototype)
        fx.flight={animation=trail.animation,smoke=trail.smoke}
    end
    if want.explosion then
        local blast=art.explosion
        blast.type,blast.name,blast.flags="explosion",name..impact_suffix.."-blast",{"not-on-map"}
        if scale~=1 then
            for _,layer in ipairs(blast.animations[1].layers) do resize(layer,scale) end
        end
        ensure(blast)
        fx.explosion={type="create-entity",entity_name=blast.name}
        table.insert(fx.impact_effects,fx.explosion)
    end
    if want.scar then
        local scar=require(root.."."..key..".scar")(directory,impact_suffix)
        if scale~=1 then
            local cold,cooling=scar.prototypes[1],scar.prototypes[5]
            resize(cold.ground_patch[1],scale)
            for _,layer in ipairs(cooling.animations[1].layers) do resize(layer,scale) end
        end
        for _,p in ipairs(scar.prototypes) do ensure(p) end
        fx.scar=scar.on_impact
        table.insert(fx.impact_effects,fx.scar)
    end
    if want.hit then
        for _,p in ipairs(hits.animations(key,directory)) do ensure(p) end
        fx.hit={type="script",effect_id=name.."-hit",show_in_tooltip=false}
    end
    if want.ground then
        require(root..".lib.event_native").register(key,impact_suffix,scale)
        ensure{type="sprite",name="esir-plasma-ground-"..key,size=spec.size,flags={"light"},
            filename=directory..key.."-ground.png"}
        local prefix="esir-plasma-ground"..impact_suffix.."-"
        if not (data.raw["optimized-particle"] or {})[prefix.."soil-dust"] then
            particles(prefix,scale)
        end
        fx.ground={type="script",effect_id=name..impact_suffix.."-ground",show_in_tooltip=false}
        table.insert(fx.impact_effects,fx.ground)
    end
    -- blueprint-ref: .codex/esir/blueprints/plasma-effect-library.md#registration
    -- data.raw is shared by independent consumers; their require caches are not.
    if want.hit or want.ground then
        ensure{type="mod-data",name=name,data={}}
        local marker=data.raw["mod-data"][name].data
        if want.hit then marker.hit=true end
        if want.ground then
            if scale==1 then marker.ground=true
            else
                marker.ground_scales=marker.ground_scales or {}
                marker.ground_scales[impact_suffix]=scale
            end
        end
    end
    return fx
end

return M
