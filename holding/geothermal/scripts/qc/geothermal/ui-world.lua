-- Native sprite gallery on six actual planet surfaces. Authored arrangements
-- inspect alpha appearance only; these bodies do not simulate a colony.
local bloom=require("scripts/control/mantle-bloom")
local gui=require("scripts/control/geothermal-gui")
local visual=require("scripts/control/geothermal-visualization")
local model={}
local terrains={{"nauvis","grass-1"},{"vulcanus","volcanic-ash-light"},{"fulgora","fulgoran-rock"},
    {"gleba","lowland-olive-blubber"},{"aquilo","snow-flat"},{"gaia","ei-gaia-grass-1"}}
function model.prepare(f,player,tick)
    f.worlds={};local scenes={};bloom.force()
    for _,row in ipairs(terrains) do
        local surface=game.planets[row[1]].surface or game.planets[row[1]].create_surface()
        local center={x=256,y=512};surface.request_to_generate_chunks(center,2);surface.force_generate_chunk_requests()
        local area={{224,480},{288,544}}
        for _,entity in ipairs(surface.find_entities_filtered{area=area}) do if entity.valid and entity.type~="character" then entity.destroy{raise_destroy=true} end end
        assert(prototypes.tile[row[2]],"Missing representative terrain "..row[2])
        local tiles={};for x=224,288 do for y=480,544 do tiles[#tiles+1]={name=row[2],position={x,y}} end end;surface.set_tiles(tiles)
        surface.freeze_daytime=true
        local bodies={}
        local function body(spec)
            local entity=assert(surface.create_entity(spec));entity.destructible=false
            bodies[#bodies+1]=entity
            return entity
        end
        -- Appearance-only prepared gallery: lightning and ambient combat must
        -- not remove a specimen before its capture. No combat claim is made.
        for index,kind in ipairs{"root","node","siphon","brood-loom","furnace","blight"} do
            body{name="ei-mantle-bloom-"..kind,position={x=236+(index-1)*8,y=505},force="ei-mantle-bloom"}
        end
        for stage=1,4 do
            local position={x=242+(stage-1)*9,y=518}
            body{name=stage%2==0 and "assembling-machine-2" or "steel-chest",position=position,force=player.force}
            local cocoon=body{name="ei-mantle-bloom-cocoon",position=position,force="ei-mantle-bloom"}
            cocoon.graphics_variation=stage+8
        end
        f.worlds[row[1]]={surface=surface,center=center,tile=row[2],bodies=bodies}
        for _,light in ipairs{"day","night"} do for _,zoom in ipairs{"normal","close"} do scenes[#scenes+1]=row[1].."-"..light.."-"..zoom end end
    end
    return scenes
end
function model.open(f,player,name,tick)
    local planet,light,zoom=name:match("^(%a+)%-(%a+)%-(%a+)$")
    local world=assert(f.worlds[planet])
    for _,entity in ipairs(world.bodies) do assert(entity.valid,"Missing native gallery specimen") end
    gui.close(player);player.opened=nil;visual.clear(player.index)
    player.teleport(world.center,world.surface)
    player.force.chart(world.surface,{{224,480},{288,544}})
    world.surface.daytime=light=="day" and 0 or 0.5
    player.zoom=zoom=="normal" and 0.8 or 1.5
end
return model
