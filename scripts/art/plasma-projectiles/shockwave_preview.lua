-- Soil-only Threefold Rupture preview. The engine advances each released particle.
local M={}

local function release(surface,state,axis,stage,step,role,count)
    local rng=state.rng
    local nx,ny=axis[1],axis[2]
    local length=math.sqrt(nx*nx+ny*ny)
    nx,ny=nx/length,ny/length
    local radial,spread,branch,velocity
    if stage=="contact" then
        radial=.9+step*.82
        spread=.27+.06*step
        branch=0
        velocity=.22
    elseif stage=="front" then
        radial=2.8+step*.97
        spread=.38+.06*step
        branch=math.max(0,step-1.7)*.49
        velocity=.14
    else
        radial=8.1+step*.48
        spread=.72
        branch=1.85+step*.24
        velocity=.090
    end
    for i=1,count do
        local fork=i%2==0 and -1 or 1
        local reach=radial+(rng()+rng()-1)*(stage=="fallout" and 2.2 or 1.55)
        local side=fork*branch+(rng()+rng()-1)*spread*2
        local x=state.center.x+nx*reach-ny*side
        local y=state.center.y+ny*reach+nx*side
        assert(surface.get_tile(math.floor(x),math.floor(y)).name=="dirt-7","shockwave escaped the soil pad")
        local speed=velocity*(.65+.8*rng())
        local drift=fork*branch*.024+(rng()-.5)*.08
        local lift=.060
        if role=="dust" then
            speed=speed*.50
            lift=.014
        elseif role=="chip" then
            lift=stage=="fallout" and .155 or .105
        end
        surface.create_particle{name="range-ground-soil-"..role,position={x,y},
            movement={nx*speed-ny*drift,ny*speed+nx*drift},height=.05+.08*rng(),
            vertical_speed=lift*(.70+.68*rng()),frame_speed=.75+.5*rng()}
    end
    state.births=state.births+count
    state.counts.soil=(state.counts.soil or 0)+count
    local report=storage.shockwave_report
    report.stages[stage]=report.stages[stage]+count
    report.roles[role]=report.roles[role]+count
end

function M.emit(surface,state,age,anchors)
    for arm,axis in ipairs(anchors) do
        local t=age-2-(arm-1)*3
        if t>=0 and t<=6 and t%2==0 then
            release(surface,state,axis,"contact",t/2,"grit",24)
        elseif t>=12 and t<=40 and (t-12)%4==0 then
            local step=(t-12)/4
            release(surface,state,axis,"front",step,"grit",15)
            release(surface,state,axis,"front",step,"dust",8)
            release(surface,state,axis,"front",step,"chip",4)
        elseif t>=47 and t<=77 and (t-47)%6==0 then
            local step=(t-47)/6
            release(surface,state,axis,"fallout",step,"chip",6)
            release(surface,state,axis,"fallout",step,"grit",4)
            release(surface,state,axis,"fallout",step,"dust",2)
        end
    end
end

return M
