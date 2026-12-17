-- Native all-neighbour wall selection and build/remove invalidation review.
local config=require("__esir-qc-native-tests__.fixture-config")
local name="ei-geothermal-sterile-barrier"
local vectors={{0,-1,"N"},{1,0,"E"},{0,1,"S"},{-1,0,"W"}}

---@param tick uint
local function step(tick)
    local player=game.players[1]
    if not player then return end
    local f=storage.ei.geothermal_barrier_visual
    if not f then
        player.cheat_mode=true
        player.set_controller{type=defines.controllers.god}
        game.tick_paused=false
        local surface=game.surfaces.nauvis
        local origin={x=2048,y=2048}
        surface.request_to_generate_chunks(origin,2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities_filtered{area={{2010,2010},{2086,2086}}}) do
            if entity.type~="character" then entity.destroy() end
        end
        local tiles={}
        for x=2010,2086 do for y=2010,2086 do tiles[#tiles+1]={name="lab-dark-1",position={x,y}} end end
        surface.set_tiles(tiles)
        surface.destroy_decoratives{area={{2010,2010},{2086,2086}}}
        surface.freeze_daytime=true;surface.daytime=0
        player.teleport(origin,surface)
        player.game_view_settings.show_controller_gui=false
        player.game_view_settings.show_entity_info=false
        f={surface=surface,origin=origin,phase=1,next_tick=tick+90,frames={},checks={},entities={},labels={}}
        storage.ei.geothermal_barrier_visual=f
        return
    end
    if f.complete or tick<f.next_tick then return end
    if not f.prepared then
        if f.phase<=4 then
            for _,entity in ipairs(f.entities) do if entity.valid then entity.destroy() end end
            f.entities={}
        end
        for _,label in ipairs(f.labels) do if label.valid then label.destroy() end end
        f.labels={}
        local function place(prototype,x,y)
            local entity=assert(f.surface.create_entity{name=prototype,position={f.origin.x+x,f.origin.y+y},force=player.force})
            f.entities[#f.entities+1]=entity
            return entity
        end
        local function label(text,x,y)
            f.labels[#f.labels+1]=rendering.draw_text{text=text,surface=f.surface,
                target={f.origin.x+x,f.origin.y+y},color={1,1,1},scale=0.6,alignment="center"}
        end
        if f.phase<=3 then
            local prototype=({name,"stone-wall","esir-qc-wall-slot-witness"})[f.phase]
            for mask=0,15 do
                local x=-9+(mask%4)*6;local y=-9+math.floor(mask/4)*6
                place(prototype,x,y)
                local title=tostring(mask)..":"
                for i,v in ipairs(vectors) do
                    if bit32.band(mask,2^(i-1))~=0 then place(prototype,x+v[1],y+v[2]);title=title..v[3] end
                end
                label(title,x,y+2)
            end
        else
            -- Horizontal/vertical runs, then live T -> cross -> T changes.
            if f.phase==4 then
                for x=-10,10 do place(name,x,-8) end
                for y=-5,8 do place(name,-10,y) end
                for x=-4,4 do place(name,x,0) end
                f.north={}
                for y=-4,-1 do f.north[#f.north+1]=place(name,0,y) end
                for x=7,9 do for y=2,4 do place(name,x,y) end end
                for x=7,8 do for y=-4,-3 do place(name,x,y) end end
            end
            if f.phase==5 then for y=1,4 do place(name,0,y) end end
            if f.phase==6 then
                for _,entity in ipairs(f.north) do entity.destroy() end
            end
            label("Horizontal / vertical / "..({[4]="T (north)",[5]="cross",[6]="T (south, north removed)",[7]="T (south), night"})[f.phase],0,10)
            f.surface.daytime=f.phase==7 and 0.5 or 0
        end
        f.prepared=true;f.next_tick=tick+60;return
    end
    local count=0
    for _,entity in ipairs(f.entities) do if entity.valid then count=count+1 end end
    local expected=({48,48,48,61,65,61,61})[f.phase]
    f.checks[#f.checks+1]={name="wall-count-"..f.phase,passed=count==expected,actual=count,expected=expected}
    local path="geothermal-visual/barrier-"..f.phase..".png"
    game.take_screenshot{player=player,surface=f.surface,position=f.origin,resolution={1664,1664},zoom=2,
        path=path,show_gui=false,show_entity_info=false,daytime=f.phase==7 and 0.5 or 0,anti_alias=true,force_render=true,hide_clouds=true,hide_fog=true}
    f.frames[#f.frames+1]={path=path,phase=f.phase,tick=tick,entities=count}
    f.phase=f.phase+1;f.prepared=false;f.next_tick=tick+60
    if f.phase>7 then
        local passed=true;for _,check in ipairs(f.checks) do passed=passed and check.passed end
        helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
            input_hash=config.input_hash,engine=script.active_mods.base,frames=f.frames,checks=f.checks,
            final_wall=prototypes.mod_data["esir-qc-barrier-final"].data.wall,
            scope="16 adjacency masks, vanilla/slot controls, horizontal/vertical lines and T/cross removal"},false)
        f.complete=true
    end
end
remote.add_interface("esir-geothermal-visual",{step=step})
