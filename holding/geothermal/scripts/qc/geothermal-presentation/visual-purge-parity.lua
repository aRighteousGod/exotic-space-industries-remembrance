-- Exact-catalogue finite-supply witness, run once for the accepted preview and
-- once for final pixels. Native attacks own damage, effect delivery and fluid debits.
-- This unregistered target observes treatment triggers, not owner-ledger changes.
-- Registered treatment/expiry acceptance belongs to the Bloom and multiplayer suites.
-- Fixture healing preserves one ordinary Bloom target through both quiet tails.
local config=require("__esir-qc-native-tests__.fixture-config")
local balance=require("lib/geothermal-config")
local per_shot=balance.purge_reference_fluid_consumption*(balance.purge_radius/balance.purge_reference_radius)^2
local state={damage=0,supplied=0,debits={},launches={},impacts={},checks={},
    effects={initial=0,recurring=0,ground=0,sterilize=0}}

---@param name string
---@param passed boolean
---@param detail any
local function check(name,passed,detail)
    state.checks[#state.checks+1]={name=name,passed=not not passed,detail=detail}
end

---@return table<string, number> Quiet-tail observations, including cosmetic events.
local function tail_snapshot()
    return {damage=state.damage,launches=#state.launches,impacts=#state.impacts,
        initial=state.effects.initial,recurring=state.effects.recurring,
        ground=state.effects.ground,sterilize=state.effects.sterilize}
end

---@param name string
---@param before table<string, number>
local function check_tail(name,before)
    local after=tail_snapshot()
    local settled=true
    for key,value in pairs(before) do settled=settled and after[key]==value end
    check(name,settled and after.damage>0,{before=before,after=after})
end

---@param event EventData.on_script_trigger_effect
local function observe(event)
    if not state.start or state.complete then return end
    local elapsed=event.tick-state.start
    if event.effect_id=="esir-qc-purge-parity-launch" then
        assert(ei_lib.entity_check(event.source_entity) and event.source_entity==state.body)
        state.launches[#state.launches+1]={tick=elapsed,position=event.source_position}
        return
    end
    local role=event.effect_id=="esir-qc-purge-parity-initial" and "initial"
        or event.effect_id=="esir-qc-purge-parity-recurring" and "recurring"
        or event.effect_id==balance.ground_impact_effect and "ground"
        or event.effect_id==balance.sterilize_effect and "sterilize"
    if role then
        state.effects[role]=state.effects[role]+1
        if role=="ground" then
            state.impacts[#state.impacts+1]={tick=elapsed,position=event.target_position}
        end
    end
end

---@param tick MapTick
local function step(tick)
    if state.complete or not game.players[1] then return end
    if not state.start then
        local player=game.players[1]
        player.set_controller{type=defines.controllers.god}
        player.game_view_settings.show_controller_gui=false
        local surface=game.create_surface("purge-final-parity",{width=96,height=96,
            autoplace_settings={entity={treat_missing_as_default=false},decorative={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        for _,entity in ipairs(surface.find_entities()) do entity.destroy() end
        local tiles={}
        for x=-32,32 do for y=-32,32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        state.body=assert(surface.create_entity{name="ei-geothermal-purge-turret",position={0,0},
            direction=defines.direction.east,force="player"})
        state.target=assert(surface.create_entity{name="ei-mantle-bloom-root",position={9,0},force="enemy"})
        player.teleport({4,0},surface);player.force.chart(surface,{{-32,-32},{32,32}})
        state.start=tick;state.previous=0
        return
    end
    local elapsed=tick-state.start
    assert(state.body.valid and state.target.valid)
    local amount=state.body.get_fluid_count("ei-geothermal-sterilant")
    local debit=state.previous-amount
    if debit>1e-6 then state.debits[#state.debits+1]={tick=elapsed,amount=debit} end
    state.previous=amount
    local damage=state.target.max_health-state.target.health
    state.damage=state.damage+damage
    if damage>0 then state.last_damage=elapsed end
    state.target.health=state.target.max_health
    if elapsed==180 or elapsed==1000 then
        local accepted=state.body.insert_fluid{name="ei-geothermal-sterilant",amount=30}
        check("finite-supply-"..elapsed,accepted==30,accepted)
        state.supplied=state.supplied+accepted
        state.previous=state.body.get_fluid_count("ei-geothermal-sterilant")
    elseif elapsed==900 then
        state.first_damage=state.damage
        state.first_tail=tail_snapshot()
        check("first-starved",amount<per_shot and state.last_damage and state.last_damage<850,
            {amount=amount,last_damage=state.last_damage})
    elseif elapsed==999 then
        check_tail("first-tail-settled",state.first_tail)
    elseif elapsed==2100 then
        state.second_tail=tail_snapshot()
    end
    if elapsed~=2200 then return end
    local consumed=state.supplied-amount
    local exact=#state.debits>0
    for _,entry in ipairs(state.debits) do exact=exact and math.abs(entry.amount-per_shot)<1e-5 end
    check("native-area-scaled-debits",exact,{per_shot=per_shot,shots=#state.debits,consumed=consumed})
    -- A stationary stream has many paid shots per source event; target motion can
    -- restart it. Compare the launch trace across runs instead of assuming 1:1.
    local first_launches,second_launches=0,0
    for _,entry in ipairs(state.launches) do
        if entry.tick>=180 and entry.tick<900 then first_launches=first_launches+1 end
        if entry.tick>=1000 and entry.tick<2100 then second_launches=second_launches+1 end
    end
    check("launches-in-both-supply-windows",first_launches>0 and second_launches>0,
        {first=first_launches,second=second_launches,debits=#state.debits})
    check("first-particle-effect-once",state.effects.initial==#state.launches,state.effects)
    check("ground-and-entity-effect-delivery",state.effects.ground>0 and state.effects.sterilize>0,state.effects)
    check("restart-hit-and-settled",state.damage>state.first_damage and state.last_damage<2100 and amount<per_shot)
    check_tail("second-tail-settled",state.second_tail)
    local passed=true
    for _,entry in ipairs(state.checks) do passed=passed and entry.passed end
    helpers.write_file("geothermal-visual.json",helpers.table_to_json{passed=passed,run_id=config.run_id,
        input_hash=config.input_hash,engine=script.active_mods.base,frames={},checks=state.checks,
        parity={supplied=state.supplied,remaining=amount,consumed=consumed,damage=state.damage,
            damage_before_refill=state.first_damage,last_damage_tick=state.last_damage,
            debits=state.debits,launches=state.launches,impacts=state.impacts,effects=state.effects},
        scope="Two finite30-unit native supplies, damage/effect delivery, starvation and restart; registered treatment acceptance is separate; exact catalogue cross-run parity reviewed separately"},false)
    state.complete=true
end
remote.add_interface("esir-geothermal-visual",{step=step,observe=observe})
