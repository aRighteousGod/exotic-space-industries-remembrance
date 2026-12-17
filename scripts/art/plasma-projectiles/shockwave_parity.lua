-- Private Factorio test. Compare the ordered create_particle arguments of two pack revisions.
local pack="__esir-plasma-effect-assets__"
local current=require(pack..".lib.ground_motion")
local previous=require("prior_motion")
local old_wave=require("prior_wave")
local keys=require("keys")
local fixtures,shots,start
local bands={"dirt-7","refined-concrete","water","range-metal-plate","sand-1","lab-dark-1","out-of-map"}

local function floor(surface,kind,phase)
    local tiles={}
    for y=-23,23 do for x=-60,60 do
        local band=(math.floor(x/2)+math.floor(y/3)+phase)%#bands+1
        tiles[#tiles+1]={position={x,y},name=kind=="soil" and "dirt-7" or bands[band]}
    end end
    surface.set_tiles(tiles,false,false,false)
end

local function proxy(f,new)
    return {index=f.surface.index,get_tile=function(x,y)
        if new then
            local row=f.seen[y] or {}
            assert(not row[x],"duplicate coordinate lookup in one surface update")
            row[x]=true
            f.seen[y]=row
            f.new_reads=f.new_reads+1
        else
            f.old_reads=f.old_reads+1
        end
        return f.surface.get_tile(x,y)
    end,create_particle=function(p)
        if not new then f.expected[#f.expected+1]=p;return end
        f.index=f.index+1
        local a=f.expected[f.index]
        assert(a and a.name==p.name and a.height==p.height and a.frame_speed==p.frame_speed
            and a.vertical_speed==p.vertical_speed and a.position[1]==p.position[1] and a.position[2]==p.position[2]
            and a.movement[1]==p.movement[1] and a.movement[2]==p.movement[2],"particle mismatch at "..f.index)
    end}
end

script.on_event(defines.events.on_tick,function(e)
    if not start then
        start=e.tick
        fixtures={}
        shots={}
        for i,kind in ipairs({"soil","mixed","overlap"}) do
            local surface=game.create_surface("parity-"..kind,{width=160,height=96,
                default_enable_all_autoplace_controls=false,autoplace_settings={
                entity={treat_missing_as_default=false,settings={}},decorative={treat_missing_as_default=false,settings={}}}})
            surface.request_to_generate_chunks({0,0},3)
            surface.force_generate_chunk_requests()
            floor(surface,kind,i)
            local f={surface=surface,kind=kind,old_reads=0,new_reads=0}
            f.before,f.after=proxy(f,false),proxy(f,true)
            fixtures[i]=f
            for j,key in ipairs(keys) do
                local center={x=kind=="soil" and (j-3.5)*16 or -4.35,y=-3.625}
                shots[#shots+1]={f=f,key=key,
                    old=previous.start(surface,key,center,start,19*i+j,"particles"),
                    new=current.start(surface,key,center,start,19*i+j,"particles")}
            end
        end
    end
    local age=e.tick-start
    if age==45 then floor(fixtures[2].surface,"mixed",12) end
    for _,f in ipairs(fixtures) do f.seen={} end
    local terrain={}
    for _,shot in ipairs(shots) do
        local f=shot.f
        f.expected,f.index={},0
        local live=previous.update(f.before,shot.old,e.tick,old_wave.emit)
        assert(current.update(f.after,shot.new,e.tick,nil,terrain)==live)
        assert(#f.expected==f.index and shot.old.births==shot.new.births)
        assert(serpent.line(shot.old.carries)==serpent.line(shot.new.carries))
        assert(serpent.line(shot.old.counts)==serpent.line(shot.new.counts))
    end
    if age==133 then
        local results={}
        for _,f in ipairs(fixtures) do
            assert(f.new_reads<f.old_reads)
            results[f.kind]={before_reads=f.old_reads,after_reads=f.new_reads,families={}}
        end
        for _,shot in ipairs(shots) do
            assert(shot.old.rng()==shot.new.rng(),"final RNG position")
            assert(shot.new.births>0 and (shot.f.kind~="soil" or shot.new.births==1152))
            results[shot.f.kind].families[shot.key]={births=shot.new.births,terrain=shot.new.counts}
        end
        helpers.write_file("parity.json",helpers.table_to_json(results),false)
        script.finish_test(true)
    end
end)
