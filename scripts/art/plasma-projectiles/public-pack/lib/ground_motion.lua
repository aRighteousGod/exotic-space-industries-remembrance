-- The pack owns ground lifetimes. Each registered consumer supplies an impact position.
local art=require("__helios-plasma-effects__.ground")
local shockwave=require("__helios-plasma-effects__.lib.ground_shockwave")
local M={}
-- Compensate for warm dirt reflecting little blue. Preserve each dark opening.
local reflected={["cobalt-undertow"]={.085,.43,1},["eclipse-engine"]={.52,.21,1}}
local function material(tile)
    local name=tile.name
    if name=="out-of-map" or name=="empty-space" then return "void" end
    if name=="range-metal-plate" or name=="space-platform-foundation" then return "metal" end
    local fluid=tile.prototype.fluid
    if fluid then return fluid.name=="water" and "water" or "void" end
    if name:find("concrete",1,true) or name=="stone-path" then return "paving" end
    if name:find("sand",1,true) or name:find("desert",1,true) then return "sand" end
    if name:find("dirt",1,true) or name:find("grass",1,true) or name=="landfill" or name=="nuclear-ground" then return "soil" end
    return "neutral"
end

function M.start(surface,key,center,tick,shot,mode,multiplier,prefix)
    local spec=art[key]
    prefix=prefix or "esir-plasma-ground-"
    local sprite=prefix..key
    if multiplier then sprite=sprite.."-study-"..multiplier end
    local light
    if mode~="particles" and mode~="off" then
        light=rendering.draw_light{sprite=sprite,target=center,surface=surface,
            scale=32*spec.span/(multiplier or spec.size),intensity=0,color=spec.hot,time_to_live=133,minimum_darkness=.13}
    end
    return {key=key,center=center,born=tick,light=light,counts={},births=0,prefix=prefix,mode=mode,
        rng=game.create_random_generator((1777+shot*79+math.floor((center.x+4096)*17))%4294967296)}
end

local function mix(a,b,t)
    return {r=a[1]+(b[1]-a[1])*t,g=a[2]+(b[2]-a[2])*t,b=a[3]+(b[3]-a[3])*t}
end

function M.update(surface,state,tick,emit,terrain)
    local age=tick-state.born
    if age>=133 then return false end
    local spec=art[state.key]
    if state.light and state.light.valid then
        local rise=math.min(1,(age+1)/10)
        local tail=math.max(0,math.min(1,(132-age)/90))
        local hue=reflected[state.key] or spec.hue
        state.light.intensity=(reflected[state.key] and 1 or .83)*rise*tail*tail
        state.light.color=age<12 and mix(spec.hot,hue,age/12)
            or mix(hue,spec.cold,math.min(1,(age-12)/120))
    end
    if state.mode=="light" or state.mode=="off" then return true end
    emit=emit or shockwave.emit
    emit(surface,state,age,spec.anchors,material,terrain)
    return true
end

return M
