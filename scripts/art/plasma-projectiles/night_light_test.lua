-- Each distinct native light leaves a marker at its contact in the test profile.
local function check_lane(row)
    local fx=data.raw["mod-data"]["range-"..row.id].data
    local variant=fx.ground:match("^esir%-plasma%-fx%-(.+)%-ground$")
    local name="range-witness-"..variant
    local group="helios-event-"
    local phase=data.raw.explosion[group..variant.."-light-32"]
    if row.scale then
        local base=data.raw.explosion[group..row.key.."-light-32"]
        assert(phase.light.picture.filename==base.light.picture.filename)
        assert(phase.light.picture.scale==base.light.picture.scale*row.scale)
        local register=require("__helios-plasma-effects__.lib.graphics").register
        local normal=register(row.key)
        local sizes=register(row.key,{scale=row.scale,flight_scale=row.flight_scale})
        local function layers(a,b,scale)
            assert(#a==#b)
            for i,v in ipairs(a) do assert(v.scale==b[i].scale*scale) end
        end
        local function explosion(ref) return data.raw.explosion[ref.entity_name] end
        layers(sizes.flight.animation.layers,normal.flight.animation.layers,row.flight_scale)
        layers(explosion(sizes.explosion).animations[1].layers,explosion(normal.explosion).animations[1].layers,row.scale)
        local function cooling(ref)
            local begin=data.raw["delayed-active-trigger"][explosion(ref).created_effect.action_delivery.delayed_trigger]
            return explosion(begin.action.action_delivery.source_effects[1]).animations[1].layers
        end
        layers(cooling(sizes.scar),cooling(normal.scar),row.scale)
        layers(data.raw.corpse[sizes.scar.entity_name.."-cold"].ground_patch,
            data.raw.corpse[normal.scar.entity_name.."-cold"].ground_patch,row.scale)
        local a,b=sizes.flight.smoke[1],normal.flight.smoke[1]
        assert(a.position[2]==b.position[2]*row.flight_scale and a.deviation[1]==b.deviation[1]*row.flight_scale)
        local wake,ref=data.raw["trivial-smoke"][a.name],data.raw["trivial-smoke"][b.name]
        assert(wake.animation.scale==ref.animation.scale*row.flight_scale and wake.glow_animation.scale==ref.glow_animation.scale*row.flight_scale)
        assert(sizes.hit.effect_id==normal.hit.effect_id and sizes.scar.entity_name==fx.scar and sizes.ground.effect_id==fx.ground)
    end
    if data.raw["simple-entity"][name] then return end
    data:extend{{type="simple-entity",name=name,hidden=true,flags={"placeable-off-grid","not-on-map"},
        collision_mask={layers={}},collision_box={{0,0},{0,0}},picture={filename="__core__/graphics/empty.png",size=1}}}
    assert(phase.light and not phase.created_effect)
    phase.created_effect={type="direct",action_delivery={type="instant",source_effects={
        {type="create-entity",entity_name=name}}}}
end
for _,layout in ipairs(require("night_layout")) do
    for _,row in ipairs(layout) do check_lane(row) end
end
