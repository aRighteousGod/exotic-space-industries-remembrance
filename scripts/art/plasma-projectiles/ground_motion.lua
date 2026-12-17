-- Review pads and isolated captures in the private range.
local motion=require("__helios-plasma-effects__.lib.ground_motion")
local shockwave=require("ground_shockwave")
local M={floors={"Soil","Pavement","Metal","Shoreline"}}
function M.floor(surface,i,center,samples)
    local tiles={}
    for dx=-14,14 do for dy=-14,14 do
        local tile=({"dirt-7","refined-concrete","range-metal-plate","dirt-7"})[i]
        if i==4 and dy<1+.24*dx then
            tile="water"
            for _,target in ipairs(samples) do
                if math.abs(dx-target[2])<=3 and dy>=target[3]-5 and dy<=target[3]+3 then tile="dirt-7" end
            end
            -- The settled scorchmark tests its inherited 9-by-9-tile collision box.
            if math.abs(dx)<=5 and math.abs(dy)<=5 then tile="dirt-7" end
        end
        tiles[#tiles+1]={name=tile,position={center.x+dx,center.y+dy}}
    end end
    surface.set_tiles(tiles,true,false,false)
end

function M.start(surface,key,center,tick,shot)
    return motion.start(surface,key,center,tick,shot,storage.ground_study_mode,storage.ground_study_size,"range-ground-")
end

function M.update(surface,state,tick)
    return motion.update(surface,state,tick,shockwave.emit)
end

return M
