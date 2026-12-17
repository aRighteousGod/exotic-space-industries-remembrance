-- Private data-final-fixes for the film. Each pass loads the full-resolution sheets for one lane.
local key=require("film_family")
local dir="__esir-plasma-range__/film-masters/"
local function single(layer)
    local name=assert(layer.filename:match("([^/]+)$"))
    layer.filename=dir..name
end
local shot=data.raw.projectile["range-"..key.."-shot"]
for i=2,#shot.animation.layers do single(shot.animation.layers[i]) end
local smoke=data.raw["trivial-smoke"]["ei-plasma-"..key.."-wake"]
single(smoke.animation)
single(smoke.glow_animation)
for _,role in ipairs({"surface","surface-glow","sparks","sparks-glow"}) do
    local hit=data.raw.animation["ei-plasma-"..key.."-hit-"..role]
    single(hit)
    hit.frame_count,hit.animation_speed=96,1
end
local blast=data.raw.explosion["esir-plasma-fx-"..key.."-blast"].animations[1].layers
for _,layer in ipairs(blast) do
    assert(#layer.filenames==24 and layer.frame_count==192 and layer.animation_speed==1)
    for i,filename in ipairs(layer.filenames) do layer.filenames[i]=dir..filename:match("([^/]+)$") end
    layer.width,layer.height,layer.scale=1760,1760,.5
end
local scar="ei-plasma-"..key.."-scar"
local cold=data.raw.corpse[scar.."-cold"].ground_patch[1]
assert(cold.width==1760 and cold.scale==.5)
single(cold)
local cooling=data.raw.explosion[scar.."-cooling"]
assert(cooling.height==0 and data.raw["delayed-active-trigger"][scar.."-handoff"].delay==480)
-- Factorio limits an individual animation to 255 poses. Start both handoffs from the same native update.
local second=table.deepcopy(cooling)
second.name=cooling.name.."-second"
second.created_effect=nil
local timer=table.deepcopy(data.raw["delayed-active-trigger"][scar.."-handoff"])
timer.name, timer.delay=scar.."-filming-midpoint",240
timer.action.action_delivery.source_effects[1].entity_name=second.name
cooling.created_effect={cooling.created_effect,{type="direct",
    action_delivery={type="delayed",delayed_trigger=timer.name}}}
for half,prototype in ipairs({cooling,second}) do
    for i,layer in ipairs(prototype.animations[1].layers) do
        layer.width,layer.height,layer.scale=1760,1760,.5
        layer.frame_count,layer.animation_speed=240,1
        layer.filenames={}
        for page=1,30 do
            local n=page+(half-1)*30
            layer.filenames[page]=dir..key.."-scar-"..(i==1 and "glass" or "glow")..string.format("-%02d.png",n)
        end
    end
end
data:extend({second,timer})
