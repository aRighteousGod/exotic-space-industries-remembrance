-- Private headless fixture. Fire the original nested splash at several entity types.
local playback = require("hit_playback")
local families = {"captive-sun", "eclipse-engine", "shear-star", "fractured-helios", "cobalt-undertow", "viridian-thorn"}
local hosts = {
    {name="behemoth-biter", x=-7, y=-5}, {name="hit-test-chest", x=10, y=5},
    {name="tank", x=-5, y=5}, {name="wooden-chest", x=6, y=-5},
    {name="hit-test-chest", x=16, y=0}, {name="hit-test-character", x=-9, y=2},
}

script.on_init(function()
    local s=game.surfaces[1]
    storage.origin=game.tick
    storage.rows={}
    for i,family in ipairs(families) do
        local x=200+i*45
        s.request_to_generate_chunks({x,0},1)
        s.force_generate_chunk_requests()
        for _,e in pairs(s.find_entities_filtered{area={{x-21,-17},{x+21,17}}}) do
            if e.valid and e.type~="character" then e.destroy() end
        end
        local tiles={}
        for a=-18,18 do for b=-9,9 do tiles[#tiles+1]={name="refined-concrete",position={x+a,b}} end end
        s.set_tiles(tiles)
        local row={hits={},entities={},before={}}
        storage.rows[family]=row
        for j,spec in ipairs(hosts) do
            local e=assert(s.create_entity{name=spec.name,position={x+spec.x,spec.y},force="enemy"})
            row.entities[j]=e
            row.before[j]=e.health
        end
    end
end)

script.on_event(defines.events.on_script_trigger_effect,function(event)
    playback.on_script_trigger_effect(event)
    local e=event.target_entity
    local position=e and e.valid and e.position or event.target_position
    if not position then return end
    for i,family in ipairs(families) do
        if event.effect_id=="ei-plasma-"..family.."-hit" then
            local row=storage.rows[family]
            for j,spec in ipairs(hosts) do
                if math.abs(position.x-(200+i*45+spec.x))<1.0 and math.abs(position.y-spec.y)<1.0 then
                    row.hits[j]=(row.hits[j] or 0)+1
                    row.when=event.tick
                end
            end
        end
    end
end)

script.on_event(defines.events.on_tick,function(event)
    local age=event.tick-storage.origin
    local s=game.surfaces[1]
    if age==5 then
        for i,family in ipairs(families) do
            local x=200+i*45
            assert(s.create_entity{name="hit-test-"..family,position={x-2,0},target={x,0},speed=1,force="player"})
        end
    elseif age==24 then
        local played={}
        local counts={}
        for _,o in pairs(rendering.get_all_objects(script.mod_name)) do
            if o.type=="animation" then
                assert(o.animation_frame>0 and o.animation_frame<15)
                local kind=o.target.type
                assert(o.light_mode==(o.animation:sub(-5)=="-glow" and "light" or "occluder"))
                if o.animation:find("-sparks",1,true) then
                    assert(kind=="position")
                    counts[o.animation]=(counts[o.animation] or 0)+1
                end
                if kind=="entity" then
                    assert(o.target.entity.valid)
                    if o.target.entity.type=="car" then played[o.animation]=o.id end
                end
            end
        end
        for _,family in ipairs(families) do
            local row=storage.rows[family]
            assert(counts["ei-plasma-"..family.."-hit-sparks"]==5 and
                   counts["ei-plasma-"..family.."-hit-sparks-glow"]==5,
                   "world sparks including lethal hit "..family.." "..serpent.line(counts))
            assert(row.when and age+storage.origin-row.when<24,family)
            for j=1,4 do assert(row.hits[j]==1,family.." recipient "..j.." "..serpent.line(row.hits)) end
            assert(not row.hits[5] and row.entities[5].health==row.before[5],"outside")
            assert(not row.entities[4].valid,"lethal target")
            assert(row.hits[6]==1 and row.entities[6].health<row.before[6],"character")
            for j=1,3 do assert(row.entities[j].valid and row.entities[j].health<row.before[j],"damage "..j) end
            row.car_draw=assert(played["ei-plasma-"..family.."-hit-surface"],family)
            local pos=row.entities[3].position
            assert(row.entities[3].teleport({pos.x+3,pos.y+1}))
            row.moved={x=pos.x+3,y=pos.y+1}
        end
    elseif age==30 then
        for _,family in ipairs(families) do
            local row=storage.rows[family]
            local pos=rendering.get_object_by_id(row.car_draw).target.entity.position
            assert(pos.x==row.moved.x and pos.y==row.moved.y,"follow")
        end
    elseif age==115 then
        assert(#rendering.get_all_objects(script.mod_name)==0,"expired")
        local receipt={}
        for _,f in ipairs(families) do
            receipt[f]={recipients=storage.rows[f].hits,moving_host=true,lethal=true,expired=true}
        end
        helpers.write_file("hit-acceptance.json",helpers.table_to_json(receipt),false)
        script.finish_test(true)
    end
end)
