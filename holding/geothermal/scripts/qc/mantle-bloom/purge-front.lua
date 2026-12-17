-- One finite-supply cannon clears a paid, owner-registered local front. The
-- protection interval then advances on the actual native simulation clock.
-- Growth calls below prepare the initial front; combat uses ordinary dispatch.
local bloom=require("scripts/control/mantle-bloom")
local config=require("lib/geothermal-config")
local model={}
local function members(colony)
    local result={}
    for id,member in pairs(bloom.state().members) do
        if member.colony==colony.id and member.entity.valid then
            result[#result+1]={id=id,kind=member.kind,position=member.entity.position,mass=member.mass}
        end
    end
    table.sort(result,function(a,b) return a.id<b.id end)
    return result
end
---@param surface LuaSurface
---@param tick MapTick
---@param check function
function model.begin(surface,tick,check)
    local origin={x=-1500,y=0}
    surface.request_to_generate_chunks(origin,2);surface.force_generate_chunk_requests()
    for _,entity in ipairs(surface.find_entities_filtered{position=origin,radius=256,force="enemy"}) do entity.destroy() end
    check("front-no-ambient-enemies",surface.count_entities_filtered{position=origin,radius=256,force="enemy"}==0)
    for _,entity in ipairs(surface.find_entities_filtered{area={{-1532,-32},{-1468,32}}}) do
        if entity.type~="character" then entity.destroy{raise_destroy=true} end
    end
    local tiles={}
    for x=-1532,-1468 do for y=-32,32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local colony=assert(bloom.release(surface,origin,game.forces.player,tick,24e6))
    local attempts=0
    while colony.occupied<8 and attempts<128 do
        bloom.qc.grow(colony,tick);attempts=attempts+1
    end
    check("front-prepared-eight-paid-cells",colony.occupied==8 and colony.stock==24,
        {occupied=colony.occupied,stock=colony.stock,attempts=attempts})
    local root_id=next(colony.roots)
    local root=bloom.state().members[root_id].entity
    local target=root.position
    local turret=assert(surface.create_entity{name="ei-geothermal-purge-turret",position={target.x-10,target.y},
        direction=defines.direction.east,force="player"})
    -- insert_fluid returns the actual amount admitted by the native buffer.
    local requested=500
    local supplied=turret.insert_fluid{name="ei-geothermal-sterilant",amount=requested}
    local stored=turret.get_fluid_count("ei-geothermal-sterilant")
    check("front-finite-real-supply",supplied>0 and supplied<=requested and math.abs(stored-supplied)<1e-6,
        {requested=requested,supplied=supplied,stored=stored})
    local initial=members(colony)
    local mass=colony.stock
    for _,entry in ipairs(initial) do mass=mass+entry.mass end
    check("front-preparation-conserves-biomass",mass==colony.biomass and colony.biomass==96)
    return {surface=surface,start=tick,colony=colony,root_id=root_id,turret=turret,requested=requested,supplied=supplied,
        initial={members=initial,stock=colony.stock,heat=colony.heat,biomass=colony.biomass},
        position=target,key=surface.index..":"..math.floor(target.x)..":"..math.floor(target.y),last_refresh=tick,
        impact_cursor=#bloom.qc.ground_impacts,impacts={}}
end
---@param f table
---@param tick MapTick
---@param check function
---@return boolean
function model.step(f,tick,check)
    if f.complete then return true end
    local remaining=f.turret.get_fluid_count("ei-geothermal-sterilant")
    local impacts=bloom.qc.ground_impacts
    for index=f.impact_cursor+1,#impacts do
        local impact=impacts[index]
        local dx,dy=impact.position.x-f.position.x,impact.position.y-f.position.y
        if impact.surface_index==f.surface.index and dx*dx+dy*dy<64 then
            f.impacts[#f.impacts+1]=impact
            f.last_observed_impact=impact.tick
        end
    end
    f.impact_cursor=#impacts
    if not f.first_debit and remaining<f.supplied-1e-6 then f.first_debit=tick end
    local expiry=bloom.state().sterilized[f.key]
    if f.quiet then
        assert(#f.impacts==f.quiet_impacts,"Quiet front received another scoped native impact")
        assert(math.abs(remaining-f.quiet_remaining)<1e-6,"Quiet front consumed additional sterilant")
    end
    if f.quiet and tick<f.expiry then
        assert(expiry==f.expiry,"Quiet front protection was unexpectedly refreshed or retired")
    end
    if expiry and expiry~=f.expiry then
        local actual_tick=expiry-config.sterile_ticks
        local observed=false
        for _,impact in ipairs(f.impacts) do if impact.tick==actual_tick then observed=true;break end end
        check("front-refresh-from-native-impact",observed and actual_tick<=tick,{tick=tick,impact=actual_tick,expiry=expiry})
        f.first_impact=f.first_impact or actual_tick;f.last_refresh=actual_tick;f.expiry=expiry
    end
    if not f.quiet and tick%60==0 then
        local survivors=members(f.colony)
        if #survivors==0 then f.cleared=f.cleared or tick end
        if f.cleared and f.last_observed_impact and tick-math.max(f.cleared,f.last_observed_impact)>=180 then
            f.quiet=tick;f.spent=f.supplied-remaining
            f.quiet_impacts=#f.impacts;f.quiet_remaining=remaining
            local death=bloom.qc.deaths[f.root_id]
            check("front-root-killed-by-single-cannon",death and death.cause_id==f.turret.unit_number,death)
            check("front-zero-surviving-threats",#survivors==0,survivors)
            check("front-quiet-projectile-tail",f.turret.shooting_target==nil)
            check("front-consumed-finite-supply",f.spent>0 and f.spent<=f.supplied,f.spent)
            check("front-native-ten-minute-deadline",f.expiry and f.expiry-f.last_refresh==36000,
                {last_impact=f.last_refresh,expiry=f.expiry})
            check("front-rejects-immediate-recolonization",bloom.release(f.surface,f.position,game.forces.player,tick,24e6)==nil)
        end
    end
    assert(f.cleared or tick-f.start<1500,"Single cannon failed to clear its local front within 25 seconds")
    assert(f.quiet or not f.cleared or tick-f.cleared<420,"Cleared front continued receiving native impacts")
    if f.expiry and tick==f.expiry-1 then
        check("front-rejects-real-last-protected-tick",bloom.release(f.surface,f.position,game.forces.player,tick,24e6)==nil)
    elseif f.expiry and tick==f.expiry then
        check("front-no-impacts-through-real-expiry",#f.impacts==f.quiet_impacts,
            {quiet=f.quiet,expiry=tick,quiet_impacts=f.quiet_impacts,final_impacts=#f.impacts})
        check("front-no-consumption-through-real-expiry",f.quiet_remaining~=nil and math.abs(remaining-f.quiet_remaining)<1e-6,
            {quiet_remaining=f.quiet_remaining,final_remaining=remaining})
        local admitted=bloom.release(f.surface,f.position,game.forces.player,tick,24e6)
        check("front-admits-after-real-ten-minutes",admitted~=nil,
            {last_impact=f.last_refresh,now=tick,elapsed=tick-f.last_refresh})
        check("front-combat-and-protection-measurement",f.quiet~=nil,
            {initial=f.initial,start=f.start,first_debit=f.first_debit,first_impact=f.first_impact,
                cleared=f.cleared,quiet=f.quiet,clearance_seconds=(f.cleared-f.start)/60,
                requested=f.requested,supplied=f.supplied,consumed=f.spent,remaining=remaining,surviving=members(f.colony),
                final_impact=f.last_refresh,protection_expired=tick,native_impacts=f.impacts})
        -- End the explicit admission probe before the still-supplied cannon can
        -- begin a second combat episode and refresh this measured deadline.
        f.turret.destroy()
        if admitted then
            local id=next(admitted.roots)
            if id then bloom.state().members[id].entity.die(game.forces.player) end
        end
        f.complete=true
    end
    return f.complete or false
end
return model
