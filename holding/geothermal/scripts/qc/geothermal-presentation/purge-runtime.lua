-- Native finite-supply A/B fixtures. No script damage or artificial firing calls.
local rows,checks,start={},{},nil
local variants={"baseline","control","clock","muzzle","static","static-mask","static-muzzle"}
local config=require("__exotic-space-industries-remembrance__/lib/geothermal-config")
local debit_per_shot=config.purge_reference_fluid_consumption*(config.purge_radius/config.purge_reference_radius)^2
local function check(name,value,detail) checks[#checks+1]={name=name,passed=not not value,detail=detail} end
local function fluid(entity) return entity.get_fluid_count("ei-geothermal-sterilant") end
local function same(a,b) return math.abs(a-b)<0.00001 end
-- Native stream particles coalesce into different per-tick health deltas even
-- for two unchanged donors. Align equal delivered damage mass, retaining the
-- maximum transport-time difference without weakening exact fluid-shot timing.
local function arrival_shift(left,right)
    local i,j,a,b,maximum,witness=1,1,0,0,0,nil
    while left[i] and right[j] do
        local amount=math.min(left[i].amount-a,right[j].amount-b)
        local difference=math.abs(left[i].tick-right[j].tick)
        if difference>maximum then maximum=difference;witness={baseline=left[i],actual=right[j],matched_amount=amount} end
        a=a+amount;b=b+amount
        if same(a,left[i].amount) then i=i+1;a=0 end
        if same(b,right[j].amount) then j=j+1;b=0 end
    end
    return maximum,not left[i] and not right[j],witness
end
return {poll=function(tick)
    if not start then
        start=tick
        local surface=game.create_surface("geothermal-purge-parity",{width=256,height=320,autoplace_settings={
            entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},6);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        local tiles={}
        for x=-127,127 do for y=-128,128 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        for facing=0,7 do
            local angle=facing*math.pi/4
            for column,name in ipairs(variants) do
                local position={x=(column-(#variants+1)/2)*32,y=(facing-3.5)*32}
                local turret=assert(surface.create_entity{name="esir-qc-purge-"..name,position=position,
                    direction=facing*2,force="player"})
                -- Use native placement snapping for both machines and pipes.
                -- Diagonal 8-way bodies use a different grid parity from the
                -- deliberately off-grid art fixtures; do not mix the two.
                position=turret.position
                if name=="static" or name=="static-mask" or name=="static-muzzle" then
                    local connections=turret.get_fluid_box_pipe_connections(1)
                    check("purge-"..name.."-two-centered-inlets-"..facing,#connections==2)
                    if #connections==2 then
                        local a,b=connections[1].target_position,connections[2].target_position
                        check("purge-"..name.."-opposing-inlets-"..facing,
                            same((a.x+b.x)/2,position.x) and same((a.y+b.y)/2,position.y),{a=a,b=b})
                        local pipes={}
                        for _,connection in ipairs(connections) do
                            local p=connection.target_position
                            check("purge-"..name.."-legal-pipe-"..facing.."-"..#pipes,
                                surface.can_place_entity{name="pipe",position=p,force="player"})
                            pipes[#pipes+1]=assert(surface.create_entity{name="pipe",position=p,force="player"})
                        end
                        local connected=0
                        for _,connection in ipairs(turret.get_fluid_box_pipe_connections(1)) do
                            if connection.target and connection.target.valid then connected=connected+1 end
                        end
                        check("purge-"..name.."-both-centered-pipes-connect-"..facing,connected==2,
                            {count=connected,body=position,ports={a,b},pipes={pipes[1].position,pipes[2].position}})
                        for _,pipe in ipairs(pipes) do pipe.destroy() end
                    end
                end
                local accepted=turret.insert_fluid{name="ei-geothermal-sterilant",amount=30}
                check("purge-"..name.."-finite-supply-"..facing,same(accepted,30),accepted)
                rows[#rows+1]={name=name,facing=facing,turret=turret,spent=0,damage=0,
                    target_position={position.x+math.sin(angle)*9,position.y-math.cos(angle)*9},
                    previous=accepted,damage_before_refill=0,debits={},impacts={},first={},last={},phase=1}
            end
        end
    end
    local elapsed=tick-start
    for _,row in ipairs(rows) do
        if elapsed==row.facing*4 then
            row.target=assert(row.turret.surface.create_entity{name="esir-qc-purge-target",force="enemy",
                position=row.target_position,snap_to_grid=false})
        end
        local amount=fluid(row.turret)
        local debit=math.max(0,row.previous-amount)
        row.spent=row.spent+debit;row.previous=amount
        local damage=row.target and row.target.max_health-row.target.health or 0
        if damage>row.damage then
            row.impacts[#row.impacts+1]={tick=elapsed,amount=damage-row.damage}
            row.last_impact=elapsed
        end
        row.damage=damage
        if debit>0.000001 then
            row.debits[#row.debits+1]={tick=elapsed,amount=debit}
            row.first[row.phase]=row.first[row.phase] or elapsed;row.last[row.phase]=elapsed
        end
        if elapsed==900 then
            check("purge-"..row.name.."-starves-"..row.facing,amount<debit_per_shot and row.first[1]~=nil,{fluid=amount,spent=row.spent,first=row.first[1],last=row.last[1]})
            row.damage_before_refill=row.damage
        elseif elapsed==1000 then
            check("purge-"..row.name.."-holds-empty-"..row.facing,row.last[1] and row.last[1]<900)
            check("purge-"..row.name.."-quiet-after-tail-"..row.facing,row.last_impact and row.last_impact<900
                and same(row.damage,row.damage_before_refill),{last_impact=row.last_impact,damage=row.damage})
            row.phase=2
            local accepted=row.turret.insert_fluid{name="ei-geothermal-sterilant",amount=30}
            check("purge-"..row.name.."-finite-refill-"..row.facing,same(accepted,30),accepted)
            row.previous=fluid(row.turret)
        end
    end
    if elapsed~=2200 then return {complete=false} end
    for _,row in ipairs(rows) do
        local exact_debits=true
        for _,entry in ipairs(row.debits) do exact_debits=exact_debits and same(entry.amount,debit_per_shot) end
        check("purge-"..row.name.."-native-area-scaled-debit-"..row.facing,exact_debits,
            {expected=debit_per_shot,reference=config.purge_reference_fluid_consumption,shots=#row.debits})
        check("purge-"..row.name.."-retained-native-trace-"..row.facing,#row.debits>0 and #row.impacts>0,
            {debits=row.debits,impacts=row.impacts,spent=row.spent,damage=row.damage})
    end
    for index=1,#rows,#variants do
        local baseline=rows[index]
        for offset=1,#variants-1 do
            local row=rows[index+offset]
            check("purge-"..row.name.."-finite-debit-parity-"..row.facing,same(row.spent,baseline.spent),{baseline=baseline.spent,actual=row.spent})
            check("purge-"..row.name.."-restart-"..row.facing,row.first[2]~=nil and row.last[2]<2100,{first=row.first,last=row.last})
            check("purge-"..row.name.."-damages-after-refill-"..row.facing,row.damage>row.damage_before_refill,
                {before=row.damage_before_refill,after=row.damage})
            local cadence=#row.debits==#baseline.debits
            for debit,entry in ipairs(row.debits) do
                local reference=baseline.debits[debit]
                cadence=cadence and reference and entry.tick==reference.tick and same(entry.amount,reference.amount)
            end
            check("purge-"..row.name.."-native-debit-cadence-"..row.facing,cadence,
                {baseline_count=#baseline.debits,actual_count=#row.debits,baseline_first=baseline.first,actual_first=row.first,baseline_last=baseline.last,actual_last=row.last})
            if row.name~="muzzle" and row.name~="static-muzzle" then
                local maximum,complete,witness=arrival_shift(baseline.impacts,row.impacts)
                check("purge-"..row.name.."-native-impact-arrival-"..row.facing,complete and maximum<=12,
                    {maximum_tick_shift=maximum,allowed_tick_shift=12,equal_damage_mass=complete,witness=witness,
                        baseline_count=#baseline.impacts,actual_count=#row.impacts})
            end
            -- Stream impact geometry can change arrival time. Wait through both
            -- starvation tails, retain totals and require useful damage parity.
            check("purge-"..row.name.."-settled-damage-parity-"..row.facing,baseline.damage>0 and row.damage>0
                and math.abs(row.damage-baseline.damage)<=math.max(1,baseline.damage*0.01),
                {baseline=baseline.damage,actual=row.damage,before_refill=row.damage_before_refill})
        end
    end
    return {complete=true,checks=checks}
end}
