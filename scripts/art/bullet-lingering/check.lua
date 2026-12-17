dofile("scripts/qc/salvo-searcher.lua")
mods = {["exotic-space-industries-remembrance"] = true}
-- Compare the complete family definitions while allowing only sticker art to vary.
ei_graphics_3_path="__exotic-space-industries-remembrance-graphics-3__/"
ei_graphics_6_path="__exotic-space-industries-remembrance-graphics-6__/"
local function copy(v)
    if type(v)~="table" then return v end
    local r={}
    for k,c in pairs(v) do r[k]=copy(c) end
    return r
end
table.deepcopy=copy
local function same(a,b)
    if type(a)~="table" then return a==b end
    if type(b)~="table" then return false end
    for k,v in pairs(a) do if not same(v,b[k]) then return false end end
    for k in pairs(b) do if a[k]==nil then return false end end
    return true
end
local path="exotic-space-industries-remembrance/prototypes/computer-age/exotic-magazine-effects.lua"
local original
local checks=0
local releases={
    cryo={72,13,49,42}, corrosive={240,1,63,123,183},
    oxyfluoride={16,1}, hexafluoride={252,21,112,114,184}, neutron={144,10,59,108},
    compound={240,7,23,49,75,90,112,140,157,180,199,216}
}
for _,style in ipairs{"original","custom-lean","custom-standard"} do
 for _,flight in ipairs{"off","lean","standard"} do
  for _,impact in ipairs{"original","custom-lean","custom-standard"} do
    settings={startup={["ei-bullet-lingering-style"]={value=style},["ei-bullet-visual-fidelity"]={value=flight},
        ["ei-bullet-impact-style"]={value=impact}}}
    data={raw={explosion={["explosion-gunshot"]={type="explosion",animations={{filename="fixture.png"}}}}}}
    function data:extend(items)
        for _,v in ipairs(items) do
            self.raw[v.type]=self.raw[v.type] or {}
            self.raw[v.type][v.name]=v
        end
    end
    dofile(path)
    original=original or copy(data.raw)
    local count=0
    for name,v in pairs(data.raw.sticker) do
        count=count+1
        local a=v.animation
        local accent=name:find("-accent-",1,true)~=nil
        if arg[1]=="--original" then
            local t=a.tint or {r=1,g=1,b=1,a=1}
            print(table.concat({name,v.duration_in_ticks,a.filename,a.width,a.height,a.line_length,a.frame_count,
                a.scale,a.shift[1],a.shift[2],a.animation_speed,t.r,t.g,t.b,t.a,a.blend_mode},"\t"))
        elseif style=="original" then assert(same(a,original.sticker[name].animation))
        elseif style=="custom-lean" and accent then assert(a.filename=="__core__/graphics/empty.png")
        else
            assert(a.width==128 and a.height==128 and a.line_length==12 and a.animation_speed==1)
            assert(a.frame_count<=255,"Factorio sticker animation frame limit")
            assert(a.filename:find("graphics/bullet-lingering/",1,true))
            if accent then assert(a.frame_count==v.duration_in_ticks) end
            if name=="ei-compound-ammo-sticker" then assert(a.frame_count==v.duration_in_ticks and a.frame_count==240) end
            if name=="ei-cryo-ammo-sticker" then assert(a.frame_count==216 and v.duration_in_ticks==300) end
            if name=="ei-corrosive-ammo-sticker" then assert(a.frame_count==240 and v.duration_in_ticks==300) end
        end
        local family = name:match("^ei%-(%a+)%-ammo%-sticker$")
        if name=="ei-compound-ammo-sticker" or name=="ei-compound-ammo-accent-sticker" then
            local drawn=style~="original" and (not accent or style=="custom-standard")
            assert(v.single_particle==(drawn or nil),name..": one attached plate")
            v.single_particle=nil
        end
        local timing = releases[family]
        if timing and style~="original" then
            assert(#v.update_effects==#timing-1)
            for i=1,#v.update_effects do
                local row=v.update_effects[i]
                local particle="ei-"..family.."-release-"..i
                assert(row.initial_time_cooldown==timing[i+1] and row.time_cooldown==timing[1])
                assert(same(row.effect,{type="create-trivial-smoke", smoke_name=particle, affects_target=false,
                    only_when_visible=true, show_in_tooltip=false}))
                local smoke=assert(data.raw["trivial-smoke"][particle])
                local width=family=="compound" and 192 or 128
                assert(smoke.animation.width==width and smoke.animation.height==width and smoke.animation.scale==.625)
                assert(smoke.duration==smoke.animation.frame_count and smoke.animation.animation_speed==1)
                assert(smoke.animation.filename:find(family.."-release-"..i..".png",1,true))
                data.raw["trivial-smoke"][particle]=nil
            end
            v.update_effects=nil
        else
            assert(v.update_effects==nil)
        end
        v.animation=original.sticker[name].animation
    end
    assert(count==16 and same(original,data.raw))
    if arg[1]=="--original" then return end
    checks=checks+1
  end
 end
end
print("PASS: 16 sticker definitions across "..checks.." independent startup combinations")
