-- Data stage for the isolated, playable comparison scenario.
local layouts = require("night_layout")
local hit = require("__helios-plasma-effects__.hit_effects")
local area = require("area")
local plasma=require("__helios-plasma-effects__.lib.graphics")
local capture=require("range_capture_mode")
local root = "__helios-plasma-effects__/"
require("ground_data")
local empty = {filename="__core__/graphics/empty.png", width=1, height=1}

local chassis = {
    filename="__exotic-space-industries-remembrance-graphics-1__/graphics/entities/plasma-turret_animation.png", width=512, height=512,
    direction_count=64, line_length=8, scale=0.7, frame_count=1,
}
local sounds = {}
for i=1,6 do
    sounds[i]={filename="__exotic-space-industries-remembrance-graphics-2__/sounds/weapons/plasma_turret_firing_"..i..".ogg",volume=.88}
end

local chest=table.deepcopy(data.raw.container["steel-chest"])
chest.name="range-reinforced-chest"
chest.max_health=20000
chest.localised_name={"","Reinforced target chest"}
local tank=table.deepcopy(data.raw.car.tank)
tank.name="range-target-tank"
tank.max_health=20000
tank.localised_name={"","Armoured target tank"}
local biter=table.deepcopy(data.raw.unit["behemoth-biter"])
biter.name="range-target-biter"
biter.max_health=20000
biter.movement_speed=.065
biter.localised_name={"","Range biter"}
local pole={
    type="electric-pole", name="range-power-pole", flags={"not-on-map","not-blueprintable","not-deconstructable"},
    hidden=true, selectable_in_game=false, maximum_wire_distance=6, supply_area_distance=6,
    pictures={layers={{filename=empty.filename,width=1,height=1,direction_count=1}}},
    connection_points={{wire={copper={0,0},red={0,0},green={0,0}},shadow={copper={0,0},red={0,0},green={0,0}}}},
    auto_connect_up_to_n_wires=0,
}
local supply={
    type="electric-energy-interface", name="range-power-supply", flags={"not-on-map","not-blueprintable","not-deconstructable"},
    hidden=true, selectable_in_game=false, picture=empty,
    energy_source={type="electric",usage_priority="primary-output",buffer_capacity="5GJ",output_flow_limit="1GW"},
    energy_production="550MW",energy_usage="0W",
}
for _,sample in ipairs({chest,tank,biter}) do sample.trigger_target_mask={"range-sample-hit"} end
data:extend({chest,tank,biter,pole,supply,{type="damage-type",name="ei-plasma"},{type="trigger-target-type",name="range-sample-hit"}})

local function register_lane(row)
    local key=row.key
    local prefix="range-"..row.id
    local graphics=root..key.."/"
    local options=capture and {"flight","explosion","scar"} or nil
    if row.scale then options={scale=row.scale,flight_scale=row.flight_scale} end
    local fx=plasma.register(key,options)
    data:extend{{type="mod-data",name=prefix,data={scar=fx.scar.entity_name,ground=fx.ground and fx.ground.effect_id}}}
    if not row.scale then
        local unlit=table.deepcopy(data.raw["trivial-smoke"][fx.flight.smoke[1].name])
        unlit.name=unlit.name.."-color-only"
        unlit.glow_animation=nil
        data:extend({unlit})
    end
    if capture then data:extend(hit.animations(key,graphics)) end
    local mask=prefix.."-aim"
    local marker=table.deepcopy(chest)
    marker.name=mask
    marker.is_military_target=true
    marker.trigger_target_mask={mask}
    marker.picture=empty
    marker.corpse=nil
    marker.dying_explosion=nil
    marker.damaged_trigger_effect=nil
    marker.hidden=true
    marker.selectable_in_game=false
    marker.collision_box={{-.05,-.05},{.05,.05}}
    marker.collision_mask={layers={}}
    marker.flags={"placeable-enemy","not-on-map","not-deconstructable","not-blueprintable"}
    local turret={
        type="electric-turret",name=prefix.."-turret",localised_name={"",row.name},
        icon="__exotic-space-industries-remembrance-graphics-1__/graphics/items/plasma-turret.png",icon_size=64,flags={"placeable-player","player-creation"},
        max_health=2000,collision_box={{-2.8,-2.8},{2.8,2.8}},selection_box={{-3,-3},{3,3}},
        energy_source={type="electric",buffer_capacity="1.6GJ",input_flow_limit="400MW",drain="70MW",usage_priority="primary-input"},
        folded_animation=chassis,attacking_animation=chassis,
        graphics_set={base_visualisation={animation=empty}},
        rotation_speed=.0025,preparing_speed=.06,folding_speed=.06,attacking_speed=.2,
        prepare_range=200,call_for_help_radius=0,attack_target_mask={mask},
        attack_parameters={type="projectile",ammo_category="electric",cooldown=240,
            range=200,min_range=40,projectile_center={0,.14},projectile_creation_distance=2.3,
            sound={category="weapon",variations=sounds,aggregation={max_count=6,remove=true,count_already_playing=true}},
            ammo_type={category="electric",energy_consumption="1.4GJ",
                action={type="direct",action_delivery={type="projectile",projectile=prefix.."-shot",starting_speed=.1}}}},
    }
    local splash=table.deepcopy(area)
    splash.trigger_target_mask={"range-sample-hit"}
    if capture then hit.apply_to_area(splash,key)
    else table.insert(splash.action_delivery.target_effects,1,fx.hit) end
    local impact={{type="damage",damage={amount=2500,type="ei-plasma"}},{type="nested-result",action=splash}}
    for _,effect in ipairs(fx.impact_effects) do table.insert(impact,effect) end
    table.insert(impact,{type="script",effect_id=prefix.."-impact"})
    local bullet={type="projectile",name=prefix.."-shot",flags={"not-on-map"},acceleration=.13,
        animation=fx.flight.animation,smoke=fx.flight.smoke,
        action={type="direct",action_delivery={type="instant",target_effects=impact}}}
    data:extend({{type="trigger-target-type",name=mask},marker,turret,bullet})
end
for _,layout in ipairs(layouts) do
    for _,row in ipairs(layout) do register_lane(row) end
end
