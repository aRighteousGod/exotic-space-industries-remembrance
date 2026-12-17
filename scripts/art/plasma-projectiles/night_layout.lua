-- Shared turret configurations for the data stage, board and headless checks.
local families=require("families")
local layouts={families}
local sizes={{.5,.5},{.75,.75},{1,1},{1.25,1.25},{1,.5},{1,1.5}}
local compare_sizes=require("range_size_mode") and not require("range_capture_mode")
for index,f in ipairs(families) do
    f.id=f.key
    f.label=f.impact
    if compare_sizes then
        local lanes={}
        for i,pair in ipairs(sizes) do
            local scale,flight=pair[1],pair[2]
            local label=scale==flight and (scale.."×") or ("Orb "..flight.."× / impact "..scale.."×")
            lanes[i]={id=f.key.."-size-"..i,key=f.key,name=f.name,impact=f.impact,label=label,
                scale=scale,flight_scale=flight}
        end
        layouts[index+1]=lanes
    end
end
return layouts
