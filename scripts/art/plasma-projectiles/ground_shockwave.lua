-- Each motif follows the registered blast lobes. Coordinates, velocities and widths are in tiles.
-- The three columns of pulses share one soil budget regardless of the number of lobes.
local M={}
local pi=math.pi
local pleat_length={10.9,8.0,11.7,8.9,10.3}

local patterns={
    ["captive-sun"]={anchors={2,7,1,6,9,3,8},delays={0,4,8,12,15,18,21}},
    ["eclipse-engine"]={anchors={1,9},delays={0,9}},
    ["shear-star"]={anchors={1,3,5},delays={0,4,8}},
    ["fractured-helios"]={anchors={1,2,3},delays={0,3,6}},
    ["cobalt-undertow"]={anchors={2,4,5,7,8,10,1},delays={0,2,3,6,7,10,12}},
    ["viridian-thorn"]={anchors={1,3,4,5,7},delays={1,7,0,10,4}},
}

-- The sampler returns a birth point and a direction of travel. Threefold uses the
-- pilot's original fork, random draws and ballistic speeds on soil.
local function position(key,axis,arm,stage,step,role,i,a,b)
    local nx,ny=axis.nx,axis.ny
    local fork=i%2==0 and -1 or 1
    local front,late=stage=="front",stage=="fallout"
    local p=step/(front and 7 or (late and 5 or 3))
    local r,side,radial,tangent
    if key=="fractured-helios" then
        local spread,branch
        if front then
            r,spread,branch,radial=2.8+step*.97,.38+.06*step,math.max(0,step-1.7)*.49,.14
        elseif late then
            r,spread,branch,radial=8.1+step*.48,.72,1.85+step*.24,.090
        else
            r,spread,branch,radial=.9+step*.82,.27+.06*step,0,.22
        end
        r=r+a*(late and 2.2 or 1.55)
        side=fork*branch+b*spread*2
        tangent=fork*branch*.024
    elseif key=="captive-sun" then
        -- Drops strike separate, fixed pits. Each pit kicks out two flanks of a crown.
        local angle=fork*(.50+1.55*(i%7)/6)+b*.28
        local radius=(front and (1.0+1.85*p) or (late and (2.4+.6*p) or (.24+.63*p)))+a*.45
        local c,s=math.cos(angle),math.sin(angle)
        r=axis.length*.80+c*radius
        side=s*radius
        local v=late and .072 or .16
        radial,tangent=c*v,s*v
    elseif key=="eclipse-engine" then
        -- Two banks peel away from the right rim, finishing at opposite crescent tips.
        local sign=arm==1 and -1 or 1
        local arc=front and (.32+.68*p) or (late and (.78+.22*p) or (.09+.25*p))
        local angle=sign*(arc*axis.tip+a*.14)
        local radius=(front and (7.7+.9*p) or (late and (9+.5*p) or (7.1+.7*p)))+b*.95
        local cx,cy=math.cos(angle),math.sin(angle)
        return cx*radius,cy*radius,.040*cx-sign*.17*cy,.040*cy+sign*.17*cx
    elseif key=="shear-star" then
        -- Offset the root of each clockwise hook. The outer tips release glancing skids.
        local bend=(front and (.25+1.11*p*p) or (late and (1.32+.28*p) or (.04+.17*p)))+b*.10
        local c,s=math.cos(bend),math.sin(bend)
        nx,ny=nx*c-ny*s,ny*c+nx*s
        r=(front and (4.0+5.9*p) or (late and (9.6+.8*p) or (2.1+1.85*p)))+a*.93
        side=b*.65
        radial,tangent=late and .026 or .095,late and .25 or .18
    elseif key=="cobalt-undertow" then
        -- Heavy material retreats through the slower dust still moving out to sea.
        r=(front and (2.8+6.7*p) or (late and (9.4-(role=="dust" and -1.0 or 5.2)*p) or (1.2+1.55*p)))+a
        side=b*(front and 2.05 or 1.35)
        radial,tangent=late and (role=="dust" and .12 or -.24) or .19,0
    else
        -- Unequal pleats stay thin at the root, widen in the middle, pinch at the tips.
        local extent=pleat_length[arm]
        local width=front and (.33+.70*math.sin(pi*p)) or .34
        r=(front and (2.7+(extent-2.7)*p) or (late and (extent-.75+1.15*p) or (.8+1.6*p)))+a*.95
        side=b*width+fork*.19
        radial,tangent=late and .080 or .18,fork*.019
    end
    return nx*r-ny*side,ny*r+nx*side,nx*radial-ny*tangent,ny*radial+nx*tangent
end

-- Percent of each role that the local tile can supply. Use integer carry so a
-- budget or a different surface never perturbs the seeded trajectories.
local rates={paving={grit=70,dust=43,chip=100},metal={grit=37,dust=0,chip=70},
    water={grit=75,dust=0,chip=90},neutral={grit=30,dust=0,chip=0}}
local function particle(state,ground,role)
    if ground=="soil" or ground=="sand" then return ground.."-"..role end
    local rate=rates[ground] and rates[ground][role]
    if not rate or rate==0 then return end
    local slot=ground..role
    local carries=state.carries
    if not carries then carries={};state.carries=carries end
    local value=(carries[slot] or 0)+rate
    carries[slot]=value%100
    if value<100 then return end
    if ground=="paving" then return "paving-"..role end
    if ground=="metal" then return "metal-grit" end
    if ground=="water" then return "droplet" end
    return "neutral"
end

-- Pulses sharing an age must retain their arm and role order for the shot's RNG and terrain carries.
local function compile(key,anchors)
    local pattern=patterns[key]
    local total=#pattern.anchors
    local ages={}
    for arm,index in ipairs(pattern.anchors) do
        local a=anchors[index]
        local length=math.sqrt(a[1]^2+a[2]^2)
        local axis={length=length,nx=a[1]/length,ny=a[2]/length}
        if key=="eclipse-engine" then axis.tip=math.abs(math.atan2(axis.ny,axis.nx)) end
        local function pulse(offset,stage,step,role,budget)
            local age=2+pattern.delays[arm]+offset
            local list=ages[age]
            if not list then list={};ages[age]=list end
            list[#list+1]={axis=axis,arm=arm,stage=stage,step=step,role=role,
                count=math.floor(arm*budget/total)-math.floor((arm-1)*budget/total)}
        end
        for step=0,3 do pulse(2*step,"contact",step,"grit",72) end
        for step=0,7 do
            local offset=12+4*step
            pulse(offset,"front",step,"grit",45)
            pulse(offset,"front",step,"dust",24)
            pulse(offset,"front",step,"chip",12)
        end
        for step=0,5 do
            local offset=47+6*step
            pulse(offset,"fallout",step,"chip",18)
            pulse(offset,"fallout",step,"grit",12)
            pulse(offset,"fallout",step,"dust",6)
        end
    end
    return {anchors=anchors,ages=ages}
end

local schedules={}
for key,spec in pairs(require("__helios-plasma-effects__.ground")) do
    schedules[key]=compile(key,spec.anchors)
end

local function release(surface,state,material,rows,pulse)
    local axis,arm,stage,step,role=pulse.axis,pulse.arm,pulse.stage,pulse.step,pulse.role
    local rng,key=state.rng,state.key
    local scale=state.scale or 1
    local nx,ny=axis.nx,axis.ny
    for i=1,pulse.count do
        local a,b=rng()+rng()-1,rng()+rng()-1
        local dx,dy,vx,vy=position(key,axis,arm,stage,step,role,i,a,b)
        local px,py=state.center.x+dx*scale,state.center.y+dy*scale
        local speed,drift=.65+.8*rng(),(rng()-.5)*.08
        if key=="fractured-helios" then
            -- The pilot scales radial speed only. Sideways drift follows the fork.
            local radial=(stage=="front" and .14 or (stage=="fallout" and .09 or .22))
            vx,vy=vx+nx*radial*(speed-1),vy+ny*radial*(speed-1)
            if role=="dust" then vx,vy=vx-nx*radial*speed*.5,vy-ny*radial*speed*.5 end
        else
            if role=="dust" then speed=speed*.50 end
            vx,vy=vx*speed,vy*speed
        end
        vx,vy=vx-ny*drift,vy+nx*drift
        local lift=role=="dust" and .014 or (role=="chip" and (stage=="fallout" and .155 or .105) or .060)
        local height,vertical,frame=.05+.08*rng(),lift*(.70+.68*rng()),.75+.5*rng()
        local x,y=math.floor(px),math.floor(py)
        local row=rows[y]
        if not row then row={};rows[y]=row end
        local ground=row[x]
        if not ground then
            ground=material(surface.get_tile(x,y))
            row[x]=ground
        end
        local name=particle(state,ground,role)
        if name then
            if ground=="metal" then vertical=vertical*.50 end
            surface.create_particle{name=(state.prefix or "range-ground-")..name,position={px,py},movement={vx*scale,vy*scale},
                height=height*scale,vertical_speed=vertical*scale,frame_speed=frame}
            state.counts[ground]=(state.counts[ground] or 0)+1
            state.births=state.births+1
        end
    end
end

function M.emit(surface,state,age,anchors,material,terrain)
    local schedule=schedules[state.key]
    if schedule.anchors~=anchors then
        schedule=compile(state.key,anchors)
        schedules[state.key]=schedule
    end
    local pulses=schedule.ages[age]
    if not pulses then return end
    local rows
    if terrain then
        rows=terrain[surface.index]
        if not rows then rows={};terrain[surface.index]=rows end
    else
        rows={}
    end
    for _,pulse in ipairs(pulses) do release(surface,state,material,rows,pulse) end
end

local pulse_ages={}
for key,schedule in pairs(schedules) do
    local ages={}
    for age in pairs(schedule.ages) do ages[#ages+1]=age end
    table.sort(ages)
    pulse_ages[key]=ages
end
function M.pulse_ages(key) return pulse_ages[key] end
function M.has_pulse(key,age) return schedules[key].ages[age]~=nil end
return M
