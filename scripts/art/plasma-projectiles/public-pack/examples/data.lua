-- Copy into your mod's data.lua after declaring helios-plasma-effects >= 1.0.0.
local plasma=require("__helios-plasma-effects__.lib.graphics")
local fx=plasma.register("cobalt-undertow")
local area_effects={fx.hit,{type="damage",damage={amount=100,type="explosion"}}}
local impact_effects={{type="nested-result",action={type="area",radius=8,
    action_delivery={type="instant",target_effects=area_effects}}}}
for _,effect in ipairs(fx.impact_effects) do table.insert(impact_effects,effect) end
data:extend({{
    type="projectile",name="my-mod-tidal-projectile",flags={"not-on-map"},
    acceleration=.03,animation=fx.flight.animation,smoke=fx.flight.smoke,
    action={type="direct",action_delivery={type="instant",target_effects=impact_effects}},
}})
