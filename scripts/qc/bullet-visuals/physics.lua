-- Side-by-side native trajectories against pre-finalizer copies. QC only.
local physics={}
local modes={"interception","penetration","miss-expiry"}
local function start(s,tick)
    for _,e in pairs(s.surface.find_entities()) do e.destroy() end
    local p=s.physics;p.start=tick;p.rows={}
    for i,f in ipairs(prototypes.mod_data["esir-qc-bullet-visuals"].data.native_flights) do
        local pair={family=f.family,lanes={}}
        for side,name in ipairs{f.reference,f.candidate} do
            local x=-25+(side-1)*40;local y=(i-1)*12-60
            local target=assert(s.surface.create_entity{name="esir-bullet-qc-target",position={x+18,y},force="enemy"})
            local block
            if p.index<3 then
                block=assert(s.surface.create_entity{name="esir-bullet-qc-target",position={x+7,y},force="neutral"})
                if p.index==2 then block.health=5 end
            end
            local projectile=assert(s.surface.create_entity{name=name,position={x,y},source={x,y},
                target={x+30,y},force=s.force,speed=.5,max_range=p.index==3 and 12 or 25})
            pair.lanes[side]={projectile=projectile,target=target,block=block,x=x,y=y,health=target.health,
                block_health=block and block.health,max_x=0}
        end
        p.rows[#p.rows+1]=pair
    end
end
function physics.poll(s,tick,check)
    if not s.physics then s.physics={index=1};start(s,tick) end
    local p=s.physics;local mode=modes[p.index]
    for _,pair in ipairs(p.rows) do
        local a,b=pair.lanes[1],pair.lanes[2]
        assert(a.projectile.valid==b.projectile.valid,"Native lifetime diverged: "..mode.."/"..pair.family)
        for _,lane in ipairs(pair.lanes) do
            if lane.projectile.valid then lane.max_x=math.max(lane.max_x,lane.projectile.position.x-lane.x) end
        end
        if a.projectile.valid then
            assert(math.abs((a.projectile.position.x-a.x)-(b.projectile.position.x-b.x))<1e-6
                and math.abs((a.projectile.position.y-a.y)-(b.projectile.position.y-b.y))<1e-6,
                "Native path diverged: "..mode.."/"..pair.family)
        end
    end
    if tick-p.start<120 then return false end
    for _,pair in ipairs(p.rows) do
        local a,b=pair.lanes[1],pair.lanes[2];local label=mode.."-"..pair.family
        local function health(e) return e and e.valid and e.health or 0 end
        check("native-physics-"..label,health(a.target)==health(b.target) and health(a.block)==health(b.block)
            and not a.projectile.valid and not b.projectile.valid)
        if p.index==1 then check("interception-exercised-"..pair.family,health(a.block)<a.block_health)
        elseif p.index==2 then check("fragile-blocker-hit-"..pair.family,health(a.block)<a.block_health)
        else check("miss-expires-before-receiver-"..pair.family,a.max_x>5 and a.max_x<14 and health(a.target)==a.health) end
    end
    p.index=p.index+1
    if p.index>#modes then return true end
    start(s,tick);return false
end
return physics
