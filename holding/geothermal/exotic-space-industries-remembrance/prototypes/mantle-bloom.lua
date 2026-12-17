--==============================================================================
-- ESIR FILE MAP
-- owns: Mantle Bloom combat entities and rescue selection tool
-- loaded_by: data.lua
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: prototype startup
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
-- Fixed hostile families; they do not clone arbitrary player machines or recipes.
-- Alpha native composition: family emblems and open-centre rescue shells.
-- Existing bodies retain their combat/collision/death and encyclopedia owners.
local config=require("lib/geothermal-config")
local families={
    root={item="dormant-sample",scale=0.65,tint={0.24,0.19,0.24}},
    node={item="inert-mantle-biomass",scale=0.42,tint={0.48,0.34,0.16},glow=true},
    siphon={native="pump",scale=0.9,tint={0.23,0.21,0.29}},
    ["brood-loom"]={native="assembling-machine-2",scale=1.3,tint={0.38,0.25,0.38}},
    furnace={native="stone-furnace",scale=1.1,tint={0.48,0.28,0.13}},
    blight={item="live-mantle-material",scale=0.22,tint={0.2,0.17,0.23},glow=true},
}
local function symbol(family,shift)
    return {filename=family.native and "__base__/graphics/icons/"..family.native..".png"
        or ei_graphics_7_path.."graphics/items/geothermal-"..family.item..".png",
        width=family.native and 64 or 128,height=family.native and 64 or 128,
        scale=family.scale,shift=shift or {0,-0.35},draw_as_glow=family.glow or false}
end
local function compose(p,kind,size)
    if kind=="cocoon" then
        p.picture=nil;p.animations=nil;p.random_variation_on_create=false;p.pictures={}
        p.render_layer="lower-object"
        for _,band in ipairs(config.encasement_size_bands) do for stage=1,4 do
            local layers={}
            for index=1,stage do
                local shift=({{-1,-1},{1,1},{1,-1},{-1,1}})[index]
                layers[#layers+1]=symbol({item="inert-mantle-biomass",scale=0.45*band/3},
                    {shift[1]*band/3,shift[2]*band/3})
            end
            p.pictures[#p.pictures+1]={layers=layers}
        end end
    else
        local family=families[kind]
        local body=table.deepcopy(p.pictures[1])
        -- Vanilla big-rock is a single sprite leaf in the pinned data set.
        body.scale=(body.scale or 1)*size/4;body.tint=family.tint
        if kind=="blight" then
            -- A low paired patch contrasts with the taller node. Native glow
            -- keeps these small silhouettes readable at night without a lamp,
            -- terrain replacement or recurring script-owned render objects.
            p.pictures={{layers={symbol(family,{-0.2,0}),symbol(family,{0.2,0.08})}}}
        else p.pictures={{layers={body,symbol(family)}}} end
        p.random_variation_on_create=false
    end
end

local prefix="ei-mantle-bloom-"
for _,row in ipairs{{"root",5,3000},{"node",2,350},{"siphon",3,900},{"brood-loom",5,2000},{"furnace",4,1800},{"cocoon",3,600},{"blight",1,80}} do
    local p=table.deepcopy(data.raw["simple-entity"]["big-rock"])
    p.type="simple-entity-with-force";p.name=prefix..row[1];p.localised_name={"entity-name."..p.name}
    -- Reuse the translated threat/rescue guidance in the encyclopedia as well.
    p.localised_description={"ei-geothermal-ui."..(row[1]=="cocoon" and "help-encased" or "hazard-"..row[1])}
    p.minable=nil;p.max_health=row[3];p.is_military_target=true;p.count_as_rock_for_filtered_deconstruction=false
    p.flags={"placeable-enemy","not-blueprintable","not-deconstructable","not-upgradable"}
    p.subgroup="ei-geothermal-biotechnology";p.order="z-"..row[1];p.hidden=true;p.hidden_in_factoriopedia=false
    p.collision_box={{-row[2]/2+0.2,-row[2]/2+0.2},{row[2]/2-0.2,row[2]/2-0.2}}
    p.selection_box={{-row[2]/2,-row[2]/2},{row[2]/2,row[2]/2}}
    if row[1]=="blight" or row[1]=="cocoon" then p.collision_mask={layers={}} end
    compose(p,row[1],row[2])
    p.resistances={{type="fire",percent=-50},{type="physical",percent=10}}
    data:extend{p}
end
-- Derived ground art has no colony membership, biomass, combat or map presence.
-- It uses the neutral force at runtime so hostile discovery limits remain intact.
local contact={type="simple-entity-with-owner",name=prefix.."contact",hidden=true,hidden_in_factoriopedia=true,
    flags={"not-on-map","not-blueprintable","not-deconstructable","not-flammable","not-upgradable"},
    selectable_in_game=false,is_military_target=false,max_health=1,
    collision_mask={layers={}},collision_box={{0,0},{0,0}},selection_box={{0,0},{0,0}},
    render_layer="lower-object",random_variation_on_create=false,pictures={},
    subgroup="ei-geothermal-biotechnology",order="zz-contact"}
for band=1,#config.encasement_size_bands do
    contact.pictures[band]=table.deepcopy(data.raw["simple-entity-with-force"][prefix.."cocoon"].pictures[(band-1)*4+1])
end
data:extend{contact}
for _,row in ipairs{{"scavenger","small-biter",1},{"carrier","big-biter",2}} do
    local p=table.deepcopy(data.raw.unit[row[2]])
    p.name=prefix..row[1];p.localised_name={"entity-name."..p.name};p.autoplace=nil
    p.localised_description={"ei-geothermal-ui.hazard-"..row[1]}
    p.subgroup="ei-geothermal-biotechnology";p.order="z-"..row[1];p.hidden=true;p.hidden_in_factoriopedia=false
    p.max_health=p.max_health*2;p.movement_speed=p.movement_speed*0.75
    p.ai_settings=p.ai_settings or {};p.ai_settings.allow_try_return_to_spawner=false;p.ai_settings.destroy_when_commands_fail=false
    p.absorptions_to_join_attack={pollution=0};p.loot=nil
    data:extend{p}
end
local rescue=data.raw.item["ei-geothermal-rescue-tool"]
data.raw.item[rescue.name]=nil
rescue.type="selection-tool";rescue.stack_size=1;rescue.flags={"only-in-cursor"}
rescue.select={border_color={r=0.3,g=1,b=0.9},mode={"any-entity"},cursor_box_type="entity",
    entity_filters={prefix.."cocoon",prefix.."blight",prefix.."root",prefix.."node"}}
rescue.alt_select=table.deepcopy(rescue.select);rescue.alt_select.border_color={r=1,g=0.6,b=0.2}
data:extend{rescue}
