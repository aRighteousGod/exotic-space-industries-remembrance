dofile("scripts/qc/salvo-searcher.lua")
-- Offline source/fixture checks only. This does not run Factorio.
-- Optional arguments: finalizer path, generated impact table, historical 24-tick fixture.
package.path = "exotic-space-industries-remembrance/?.lua;exotic-space-industries-remembrance/prototypes/computer-age/?.lua;"..package.path
local finalizer = arg[1] or "exotic-space-industries-remembrance/scripts/data-final-updates/bullet-visuals.lua"
ei_graphics_6_path = "__exotic-space-industries-remembrance-graphics-6__/"
for _, name in ipairs{"ei_graphics_3_path", "ei_graphics_item_path", "ei_graphics_item_2_path",
    "ei_graphics_item_4_path", "ei_graphics_fluid_path"} do _G[name]="fixture/" end
mods = {["exotic-space-industries-remembrance"] = true}
log = function() end
local function copy(value)
    if type(value)~="table" then return value end
    local result={}
    for key,child in pairs(value) do result[key]=copy(child) end
    return result
end
table.deepcopy=copy
local function equal(a,b)
    if type(a)~=type(b) then return false end
    if type(a)~="table" then return a==b end
    for key,value in pairs(a) do if not equal(value,b[key]) then return false end end
    for key in pairs(b) do if a[key]==nil then return false end end
    return true
end
local function entries(value) return not value and {} or (value.type and {value} or value) end
if arg[2] then package.loaded["lib/bullet-impact-assets"]=dofile(arg[2]) end
local impact_config=require("lib/bullet-impact-config")
local families=require("lib/bullet-impact-assets")
local original_assets=copy(families)
local standard_ticks = {firearm=24,piercing=24,uranium=24,arc=24,neutron=36,
    compound=36,cryo=36,morphium=36,oxyfluoride=36,corrosive=48,hexafluoride=48}
if arg[3]=="legacy-24" then
    for key in pairs(standard_ticks) do standard_ticks[key]=24 end
end
local flight_config=require("lib/bullet-visual-config")
-- Technology ingredients are outside this fixture; actual magazine payload and
-- effect factories are executed unchanged, using synthetic vanilla donors.
package.loaded["lib/data"]={science=setmetatable({}, {__index=function() return {{"fixture-science",1}} end})}

local function fixture()
    data={raw={ammo={},projectile={},explosion={},["trivial-smoke"]={},sticker={},recipe={},technology={}}}
    function data:extend(prototypes)
        for _, prototype in ipairs(prototypes) do
            self.raw[prototype.type]=self.raw[prototype.type] or {}
            self.raw[prototype.type][prototype.name]=prototype
        end
    end
    for _, name in ipairs{"explosion-hit","explosion-gunshot","big-explosion","big-cold-explosion"} do
        data.raw.explosion[name]={type="explosion",name=name,
            animations={{filename="fixture.png",width=16,height=16,frame_count=1}},
            smoke="smoke-fast",smoke_count=2,light={intensity=0.7,size=8},sound={filename="fixture.ogg"},
            scale=1.2,scale_deviation=0.1,scale_initial=0.8,scale_initial_deviation=0.2,
            fade_in_duration=2,fade_out_duration=3,scale_animation_speed=true}
    end
    data.raw.explosion["bullet-beam-basic"]={type="explosion",name="bullet-beam-basic",beam=true}
    package.loaded["exotic-magazine-effects"]=nil
    dofile("exotic-space-industries-remembrance/prototypes/computer-age/exotic-magazines.lua")
    for _, family in ipairs(families) do
        if not data.raw.ammo[family.ammo] then
            data.raw.ammo[family.ammo]={type="ammo",name=family.ammo,magazine_size=10,ammo_type={action={type="direct",
                action_delivery={type="instant",source_effects={{type="create-explosion",entity_name="explosion-hit"}},
                    target_effects={{type="create-entity",entity_name="explosion-hit",offset_deviation={{-0.1,-0.2},{0.3,0.4}},
                        probability=0.37,repeat_count=2,trigger_created_entity=true},
                        {type="damage",damage={amount=17,type="physical"}},
                        {type="activate-impact",deliver_category="bullet"}}}}}}
        end
    end
end

local style=impact_config.startup_setting_definition()
local size=impact_config.scale_startup_setting_definition()
assert(style.setting_type=="startup" and style.default_value=="custom-standard")
assert(equal(style.allowed_values,{"original","custom-lean","custom-standard"}))
assert(size.setting_type=="startup" and size.default_value==1 and size.minimum_value==0.25 and size.maximum_value==2)
assert(impact_config.resolve().enabled and impact_config.resolve().tier=="standard")
settings={startup={[impact_config.setting_name]={value="bad-value"}}}
assert(impact_config.resolve().tier=="standard")
for _, case in ipairs{{"invalid",1},{0,0.25},{3,2}} do
    settings.startup[impact_config.scale_setting_name]={value=case[1]}
    assert(impact_config.resolve().scale==case[2])
end

local scenarios, payloads, layers = 0,0,0
local styles = {"original","custom-lean","custom-standard"}
local helper_names
for _, mode in ipairs{"original","custom-lean","custom-standard"} do
 for _, flight in ipairs{"off","lean","standard"} do
  for index, scale in ipairs{0.25,1,2} do
   for _, kind in ipairs{"instant","owned","foreign"} do
    for _, trails in ipairs{false,true} do
      mods["bullet-trails"] = trails or nil
      settings={startup={
          [impact_config.setting_name]={value=mode},[impact_config.scale_setting_name]={value=scale},
          [flight_config.setting_name]={value=flight},["ei-bullet-lingering-style"]={value=styles[index]}}}
      fixture()
      local hex = data.raw.sticker["ei-hexafluoride-ammo-sticker"]
      local accent = data.raw.sticker["ei-hexafluoride-ammo-accent-sticker"]
      assert(#(hex.update_effects or {}) == (styles[index]=="original" and 0 or 4))
      assert((accent.animation.filename=="__core__/graphics/empty.png") == (styles[index]=="custom-lean"))
      for _, family in ipairs(families) do
          local ammo=data.raw.ammo[family.ammo]
          local original=copy(ammo.ammo_type.action.action_delivery)
          -- Exercise single-effect unions, trigger gates, unrelated bursts and
          -- nested area payloads; none may be rewritten except the initial hit.
          original.target_effects[#original.target_effects+1]={type="create-entity",entity_name="foreign-burst",probability=0.13}
          original.target_effects[#original.target_effects+1]={type="nested-result",action={type="area",radius=3,
              action_delivery={type="instant",target_effects={type="create-entity",entity_name="explosion-hit"}}}}
          if trails then original.target_effects[#original.target_effects+1]={type="create-explosion",entity_name="bullet-beam-basic"} end
          local branches={}
          for branch=1,2 do
              local payload=copy(original)
              local owned="ei-ballistic-divergence-"..family.ammo.."-"..branch.."-1-1"
              local foreign="shared-"..family.key.."-"..branch
              local projectile={type="projectile",name=owned,acceleration=0,max_speed=1,rotatable=false,
                  animation={filename="original.png",width=16,height=16},piercing_damage=9,
                  collision_box={{-0.1,-0.3},{0.1,0.3}},action={type="direct",probability=0.73,action_delivery=payload},
                  final_action={type="direct",action_delivery={type="instant",target_effects={type="damage",damage={amount=1,type="physical"}}}}}
              data.raw.projectile[owned]=projectile
              data.raw.projectile[foreign]=copy(projectile)
              data.raw.projectile[foreign].name=foreign
              data.raw.ammo["unrelated-"..family.key.."-"..branch]={ammo_type={action={type="direct",action_delivery={type="projectile",projectile=foreign}}}}
              local delivery=kind=="instant" and payload or {type="projectile",projectile=kind=="owned" and owned or foreign,
                  starting_speed=1,max_range=40,source_effects=copy(payload.source_effects)}
              branches[branch]={action={{type="direct",probability=0.83,action_delivery=delivery},
                  {type="area",radius=2,action_delivery={type="instant",target_effects={type="create-entity",entity_name="explosion-hit"}}}}}
          end
          ammo.ammo_type=branches
      end
      local before=copy(data.raw)
      dofile(finalizer)
      local names={}
      for prototype_type, group in pairs(data.raw) do
          for name in pairs(group) do
              if name:match("^ei%-bullet%-") then names[prototype_type..":"..name]=true end
          end
      end
      helper_names=helper_names or names
      assert(equal(names,helper_names),"Helper identities changed with startup options")
      assert(equal(data.raw.sticker,before.sticker),"Status sticker changed")
      for name,smoke in pairs(before["trivial-smoke"]) do assert(equal(data.raw["trivial-smoke"][name],smoke)) end
      for _, donor in ipairs{"explosion-hit","explosion-gunshot","big-explosion","big-cold-explosion"} do
          assert(equal(data.raw.explosion[donor],before.explosion[donor]),"Shared donor changed")
      end
      for _, family in ipairs(families) do
          local conventional=family.key=="firearm" or family.key=="piercing" or family.key=="uranium"
          local name=conventional and "ei-bullet-impact-"..family.key or "ei-"..family.key.."-ammo-impact-burst"
          local burst=assert(data.raw.explosion[name])
          local old=copy(before.explosion[conventional and "explosion-hit" or name])
          if conventional then old.name=name;old.hidden=true end
          if mode=="original" then
              assert(equal(burst,old),"Original changed: "..family.key)
          else
              assert(not burst.light and not burst.sound and burst.smoke_count==0)
              assert(burst.scale==1 and burst.scale_initial==1 and burst.scale_end==1)
              assert(burst.scale_deviation==0 and burst.scale_initial_deviation==0 and burst.scale_animation_speed==false)
              assert(burst.fade_in_duration==0 and burst.fade_out_duration==0 and burst.scale_out_duration==0)
              assert(#burst.animations==2)
              local tier=mode=="custom-lean" and "lean" or "standard"
              for vi,variation in ipairs(burst.animations) do
                  assert(#variation.layers==2)
                  for li,layer in ipairs(variation.layers) do
                      assert(layer.scale==family.tiers[tier][vi].layers[li].scale*scale)
                      local expected=tier=="lean" and 12 or assert(standard_ticks[family.key])
                      assert(layer.frame_count==expected and layer.animation_speed==1,family.key.."/"..tier)
                      assert(layer.filename==family.tiers[tier][vi].layers[li].filename)
                      layers=layers+1
                  end
              end
              local function remaining(created)
                  local targets={}
                  for _,action in ipairs(entries(created)) do
                      for _,delivery in ipairs(entries(action.action_delivery)) do
                          for _,effect in ipairs(entries(delivery.target_effects)) do
                              if effect.type~="create-trivial-smoke" then targets[#targets+1]=effect end
                          end
                      end
                  end
                  return targets
              end
              assert(equal(remaining(burst.created_effect),remaining(old.created_effect)),"Scorchmark or other payload changed")
              for _,action in ipairs(entries(burst.created_effect)) do
                  for _,delivery in ipairs(entries(action.action_delivery)) do
                      for _,effect in ipairs(entries(delivery.target_effects)) do assert(effect.type~="create-trivial-smoke") end
                  end
              end
          end
          local source="ei-"..family.key.."-ammo-source-flash"
          assert(equal(data.raw.explosion[source],before.explosion[source]),"Muzzle flash changed")
          for branch=1,2 do
              local owned="ei-ballistic-divergence-"..family.ammo.."-"..branch.."-1-1"
              local foreign="shared-"..family.key.."-"..branch
              local clone="ei-bullet-visual-"..family.key.."-"..branch.."-1-1"
              assert(equal(data.raw.projectile[foreign],before.projectile[foreign]),"Shared foreign projectile changed")
              assert(equal(data.raw.ammo["unrelated-"..family.key.."-"..branch],before.ammo["unrelated-"..family.key.."-"..branch]))
              local a=data.raw.ammo[family.ammo].ammo_type[branch].action
              assert(equal(a[2],before.ammo[family.ammo].ammo_type[branch].action[2]),"Unsupported area branch changed")
              assert(a[1].probability==0.83)
              local delivery=a[1].action_delivery
              local old_delivery=before.ammo[family.ammo].ammo_type[branch].action[1].action_delivery
              assert(equal(delivery.source_effects,old_delivery.source_effects))
              local expected=copy(before.projectile[owned].action.action_delivery)
              if mode~="original" then
                  for _,effect in ipairs(expected.target_effects) do
                      if effect.entity_name=="explosion-hit" then effect.entity_name=name end
                  end
              end
              if flight~="off" and trails then
                  for i=#expected.target_effects,1,-1 do
                      if expected.target_effects[i].entity_name=="bullet-beam-basic" then table.remove(expected.target_effects,i) end
                  end
              end
              if kind=="instant" then
                  if flight~="off" then expected.target_effects[#expected.target_effects+1]={type="create-explosion",
                      entity_name="ei-bullet-tracer-"..family.key,only_when_visible=true,show_in_tooltip=false,trigger_created_entity=false} end
                  assert(equal(delivery,expected),"Instant payload changed: "..family.key)
              else
                  local expected_name=kind=="owned" and owned or ((flight~="off" or mode~="original") and clone or foreign)
                  assert(delivery.projectile==expected_name)
                  assert(delivery.starting_speed==1 and delivery.max_range==40)
                  local projectile=data.raw.projectile[expected_name]
                  assert(equal(projectile.action.action_delivery,expected),"Projectile payload changed: "..family.key)
                  assert(projectile.action.probability==0.73 and projectile.piercing_damage==9)
                  assert(projectile.acceleration==0 and projectile.max_speed==1)
                  assert(equal(projectile.final_action,before.projectile[owned].final_action))
                  assert(equal(projectile.collision_box,before.projectile[owned].collision_box))
                  if flight=="off" then assert(equal(projectile.animation,before.projectile[owned].animation)) end
              end
              payloads=payloads+1
          end
      end
      assert(equal(families,original_assets),"Shared atlas table mutated")
      scenarios=scenarios+1
    end
   end
  end
 end
end
-- Single-effect unions and custom created-effect gates require their own cases:
-- the factory's ordinary smoke lists do not exercise these shapes.
settings={startup={[impact_config.setting_name]={value="custom-standard"}}}
fixture()
local source_trigger={type="create-entity",entity_name="explosion-hit",probability=0.41}
local retained={
    {type="create-trivial-smoke",smoke_name="foreign-smoke",probability=0.22},
    {type="create-entity",entity_name="medium-scorchmark",check_buildability=true},
    {type="damage",damage={amount=2,type="physical"}},
}
local created={type="direct",probability=0.31,repeat_count=3,action_delivery={type="instant",source_effects=copy(source_trigger),
    target_effects={{type="create-trivial-smoke",smoke_name="ei-corrosive-ammo-impact-smoke-mist"}}}}
for _,effect in ipairs(retained) do created.action_delivery.target_effects[#created.action_delivery.target_effects+1]=copy(effect) end
data.raw.explosion["ei-corrosive-ammo-impact-burst"].created_effect=created
local context=require("lib/bullet-impact-effects").build()
assert(created.type=="direct" and created.probability==0.31 and created.repeat_count==3)
assert(equal(created.action_delivery.source_effects,source_trigger))
assert(equal(created.action_delivery.target_effects,retained),"Unrelated smoke/non-cosmetic created effect changed")
local singleton={type="instant",target_effects={type="create-entity",entity_name="explosion-hit",probability=0.17},source_effects=copy(source_trigger)}
context.apply_delivery(singleton,{key="firearm"})
assert(singleton.target_effects.type=="create-entity" and singleton.target_effects.entity_name=="ei-bullet-impact-firearm")
assert(singleton.target_effects.probability==0.17 and equal(singleton.source_effects,source_trigger))
local projectile={final_action={type="direct",action_delivery=copy(singleton)}}
projectile.final_action.action_delivery.target_effects.entity_name="explosion-hit"
context.apply_projectile(projectile,{key="piercing"})
assert(projectile.final_action.action_delivery.target_effects.entity_name=="ei-bullet-impact-piercing")
assert(equal(projectile.final_action.action_delivery.source_effects,source_trigger))
assert(equal(families,original_assets))
print(string.format("PASS: %d startup/delivery/compatibility scenarios, %d preserved payloads, %d custom layers, %d families; offline Lua only",scenarios,payloads,layers,#families))
