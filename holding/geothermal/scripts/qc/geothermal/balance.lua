-- Controlled field/policy probes. Native settings are real; supplied field clocks
-- isolate accounting arithmetic rather than claiming factory progression.
local geology=require("scripts/control/geothermal-geology")
local balance=require("scripts/control/geothermal-balance")
local incidents=require("scripts/control/geothermal-incidents")
local config=require("lib/geothermal-config")
return function(tick,check)
    local original={}
    local names={"yield-multiplier","reserve-multiplier","stress-multiplier","maintenance-multiplier"}
    local function setting(name,value) settings.global["ei-geothermal-"..name]={value=value} end
    for _,name in ipairs(names) do original[name]=settings.global["ei-geothermal-"..name].value;setting(name,1) end
    local function close(a,b) return math.abs(a-b)<math.max(0.001,math.abs(b)*1e-9) end
    local field
    for x=20,40 do field=field or geology.candidate(game.planets.nauvis.surface,x,20) end
    assert(field,"Policy fixture needs a deterministic field")
    local raw=field.layers[1].power
    local first=table.deepcopy(field);first.last_tick=tick;first.accounting_window=nil;first.balance=nil
    setting("yield-multiplier",2);setting("stress-multiplier",4);setting("maintenance-multiplier",10)
    geology.recover(first,tick+1)
    check("balance-first-window-current-policy",first.balance.yield==2 and first.accounting_window.policy==first.balance
        and first.accounting_window.policy.stress==4 and first.accounting_window.policy.maintenance==10)
    local charge={layer=1,condition=100,override=false}
    incidents.extracted(charge,first,1e6,1,tick+1,1)
    check("balance-first-charge-current-price",charge.pending_service.maintenance==10)
    setting("yield-multiplier",1);setting("stress-multiplier",1);setting("maintenance-multiplier",1)
    field.reserve=raw*10;field.last_tick=tick;field.balance=nil
    geology.recover(field,tick)
    check("balance-default-parity",field.sustainable==raw and field.reserve_capacity==raw*1800 and field.reserve==raw*10)
    local stable={position=table.deepcopy(field.position),layers=table.deepcopy(field.layers),fluid=field.fluid,minerals=table.deepcopy(field.minerals)}
    setting("yield-multiplier",2);setting("reserve-multiplier",4)
    geology.recover(field,tick+30)
    check("balance-unfinished-interval-keeps-coefficients",field.balance.yield==1 and field.balance.reserve==1 and close(field.reserve,raw*10.5))
    geology.recover(field,tick+60)
    check("balance-old-interval-before-adoption",field.balance.yield==2 and close(field.reserve,raw*11) and field.reserve_capacity==raw*2*1800*4)
    field.reserve=field.reserve_capacity
    setting("yield-multiplier",0.25);setting("reserve-multiplier",0.25)
    geology.recover(field,tick+120)
    check("balance-capacity-shrink-clamps",field.reserve==raw*0.25*1800*0.25 and field.sustainable==raw*0.25)
    local stored=field.reserve
    setting("yield-multiplier",4);setting("reserve-multiplier",4)
    geology.recover(field,tick+180)
    check("balance-capacity-increase-no-free-heat",close(field.reserve,stored) and field.reserve_capacity==raw*4*1800*4)
    field.reserve=0;field.wells={};field.last_tick=tick+180
    setting("yield-multiplier",0.25);setting("yield-multiplier",2)
    geology.recover(field,tick+780)
    check("balance-dormant-old-coefficient-no-replay",field.balance.yield==2 and close(field.reserve,raw*4*10))
    for index,value in ipairs{0.25,4,1,2,0.5,1} do
        setting("yield-multiplier",value);setting("reserve-multiplier",value)
        geology.recover(field,tick+780+index*60)
        check("balance-repeat-from-unscaled-"..index,field.sustainable==raw*value and field.reserve_capacity==raw*value*1800*value and field.layers[1].power==raw)
    end
    local clock=tick+1140
    field.reserve=0;field.stress=12;field.pending_causes={circulation=1};field.accounting_window.policy=table.deepcopy(field.balance)
    local old_window=field.accounting_window
    old_window.sustainable=field.sustainable;old_window.seconds=1;field.window_energy=field.sustainable*1.5
    local pending={energy=field.window_energy,window=old_window,maintenance=1}
    setting("stress-multiplier",4);setting("maintenance-multiplier",10)
    geology.recover(field,clock+60)
    check("balance-earned-stress-old-price",close(field.stress,13.2) and field.balance.stress==4)
    check("balance-earned-service-not-repriced",old_window.closed and close(old_window.ratio,1.5) and balance.service_price(pending)==1)
    check("balance-zero-service-price-preserved",balance.service_price{maintenance=0}==0)
    field.pending_causes={circulation=1};field.window_energy=0
    geology.recover(field,clock+120)
    check("balance-next-stress-new-price",close(field.stress,17.2))
    geology.recover(field,clock+180)
    check("balance-recovery-not-scaled",close(field.stress,16.95))
    field.stress=100;field.wells={}
    geology.recover(field,clock+780)
    check("balance-idle-delayed-recovery",close(field.stress,97.5))
    geology.recover(field,clock+780)
    check("balance-idle-same-tick-no-double-recovery",close(field.stress,97.5))
    field.stress=100;field.wells={[999999]=true}
    geology.recover(field,clock+1380)
    check("balance-active-delayed-recovery-bounded",close(field.stress,99.5))
    geology.recover(field,clock+1380)
    check("balance-active-same-tick-no-double-recovery",close(field.stress,99.5))
    field.pending_impulses={["cold-injection"]=4}
    geology.recover(field,clock+1980)
    check("balance-delayed-impulse-once",close(field.stress,115.5))
    geology.recover(field,clock+1980)
    check("balance-impulse-not-replayed",close(field.stress,115.5))
    clock=clock+1980
    local before=field.reserve
    geology.unlock_layer(field,field.layers[3].depth,clock)
    check("balance-layer-unlock-no-refill",field.reserve==before and field.sustainable==field.layers[3].power*field.balance.yield)
    field.damage=2;balance.recalculate(field)
    check("balance-rupture-rating-shared-formula",close(field.sustainable,field.layers[3].power*field.balance.yield*0.8))
    check("balance-identity-and-ledgers-preserved",field.position.x==stable.position.x and field.position.y==stable.position.y and field.fluid==stable.fluid)
    for index,layer in ipairs(stable.layers) do check("balance-raw-layer-"..index,field.layers[index].power==layer.power and field.layers[index].depth==layer.depth) end
    for mineral,amount in pairs(stable.minerals) do check("balance-mineral-"..mineral,field.minerals[mineral]==amount) end
    for name,value in pairs(original) do setting(name,value) end
end


