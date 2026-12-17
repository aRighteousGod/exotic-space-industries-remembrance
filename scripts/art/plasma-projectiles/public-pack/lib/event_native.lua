-- blueprint: .codex/esir/blueprints/plasma-effect-library.md#contract
-- Experimental data-stage implementation. All native light phases reuse the original mask.
local M={}
local root="__helios-plasma-effects__/"
local specs=require("__helios-plasma-effects__.ground")
local empty={filename="__core__/graphics/empty.png",width=1,height=1,frame_count=1}
local prefix="helios-event-"
local reflected={["cobalt-undertow"]={.085,.43,1},["eclipse-engine"]={.52,.21,1}}

local function color_at(spec,key,age)
    local hue=reflected[key] or spec.hue
    local a,b,f=spec.hot,hue,age/12
    if age>=12 then a,b,f=hue,spec.cold,math.min(1,(age-12)/120) end
    return {a[1]+(b[1]-a[1])*f,a[2]+(b[2]-a[2])*f,a[3]+(b[3]-a[3])*f}
end

function M.register(key,suffix,scale)
    if not data.raw["combat-robot"][prefix.."alarm"] then
        local alarm=table.deepcopy(data.raw["combat-robot"].defender)
        alarm.name=prefix.."alarm"
        alarm.flags={"placeable-off-grid","not-on-map","not-repairable","not-in-kill-statistics","not-in-made-in"}
        alarm.hidden=true
        alarm.is_military_target=false
        alarm.selectable_in_game=false
        alarm.collision_mask={layers={}}
        alarm.collision_box={{0,0},{0,0}}
        alarm.idle,alarm.in_motion,alarm.shadow_idle,alarm.shadow_in_motion=empty,empty,empty,empty
        alarm.speed,alarm.time_to_live,alarm.follows_player=0,150,false
        alarm.attack_parameters.range=0
        alarm.attack_parameters.cooldown=100000
        alarm.dying_explosion,alarm.corpse,alarm.light,alarm.working_sound=nil,nil,nil,nil
        alarm.destroy_action={type="direct",action_delivery={type="instant",source_effects={
            {type="script",effect_id=prefix.."due"}}}}
        data:extend{alarm}
    end
    local first=prefix..key..suffix.."-light"
    if data.raw.explosion[first] then return end
    local spec=specs[key]
    local effects,prototypes={},{}
    for age=1,131 do
        local name=first.."-"..age
        local tail=math.max(0,math.min(1,(132-age)/90))
        local light={type="oriented",size=1,picture={filename=root..key.."/"..key.."-ground.png",
            size=spec.size,scale=32*spec.span/spec.size*scale,flags={"light"}},minimum_darkness=.13,add_perspective=false,
            color=color_at(spec,key,age),intensity=(reflected[key] and 1 or .83)*math.min(1,(age+1)/10)*tail*tail}
        prototypes[#prototypes+1]={type="explosion",name=name,flags={"not-on-map","placeable-off-grid"},hidden=true,height=0,
            delay=age+1,animations={empty},light=light,light_size_factor_initial=1,light_size_factor_final=1,
            light_intensity_factor_initial=1,light_intensity_factor_final=1}
        effects[#effects+1]={type="create-explosion",entity_name=name}
    end
    prototypes[#prototypes+1]={type="explosion",name=first,flags={"not-on-map","placeable-off-grid"},height=0,hidden=true,animations={empty},
        created_effect={type="direct",action_delivery={type="instant",source_effects=effects}}}
    data:extend(prototypes)
end

return M
