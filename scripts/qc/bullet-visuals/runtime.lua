local support=require("support")
local families=require("bullet-families")
local physics=require("physics")
local checks={}
local resumed
local function has_projectile(node)
    if type(node)~="table" then return false end
    if node.type=="projectile" then return true end
    for _,child in pairs(node) do if has_projectile(child) then return true end end
    return false
end
local function check(name,value,detail)
    checks[#checks+1]={name=name,passed=not not value,detail=detail and tostring(detail)}
    assert(value,name)
end
local function begin(tick)
    local s=storage.bullet_visuals
    for _,e in pairs(s.surface.find_entities()) do if e.type~="resource" then e.destroy() end end
    local index=s.index
    local family=families[(index-1)%#families+1]
    local mode=math.floor((index-1)/#families)+1
    local quality=mode>2 and "rare" or "normal"
    s.force.set_ammo_damage_modifier("bullet",mode>2 and 0.5 or 0)
    local target=assert(s.surface.create_entity{name="esir-bullet-qc-target",position={10,0},force="enemy"})
    local weapon,ammo
    if mode==1 or mode==4 or mode==5 then
        weapon=assert(s.surface.create_entity{name="character",position={0,0},force=s.force})
        if mode==5 then
            local car=assert(s.surface.create_entity{name="car",position={0,0},force=s.force,quality=quality})
            car.set_driver(weapon);s.vehicle=car
            ammo=car.get_inventory(defines.inventory.car_ammo)[1]
        else
            weapon.get_inventory(defines.inventory.character_guns)[1].set_stack{name=mode==1 and "submachine-gun" or "ei-minigun",quality=quality}
            ammo=weapon.get_inventory(defines.inventory.character_ammo)[1]
        end
        weapon.shooting_state={state=defines.shooting.shooting_enemies,position=target.position}
    else
        weapon=assert(s.surface.create_entity{name=mode==2 and "gun-turret" or "ei-gatling-turret",position={0,0},force=s.force,quality=quality})
        weapon.orientation=0.25;weapon.shooting_target=target
        ammo=weapon.get_inventory(defines.inventory.turret_ammo)[1]
    end
    ammo.set_stack{name=family.ammo,count=1,quality=quality};ammo.ammo=3
    s.case={family=family.key,mode=mode,quality=quality,target=target,weapon=weapon,ammo=ammo,
        start=tick,health=target.health,projectiles=0,tracers=0,
        expected_flight=has_projectile(prototypes.item[family.ammo].get_ammo_type("turret"))}
end
local function poll(tick)
    local s=storage.bullet_visuals
    if support.phase()~="candidate" then
        if not resumed then
            check("saved-completed-matrix",s and s.complete and #s.rows==#families*5)
            check("partial-magazine-persists",s.saved_ammo.valid_for_read and s.saved_ammo.ammo==2)
            check("in-flight-prototype-persists",s.saved_projectile and s.saved_projectile.valid)
            check("effective-fidelity",settings.startup["ei-bullet-visual-fidelity"].value==support.config.parameters.fidelity)
            check("effective-ballistic-toggle",settings.startup["ei-ballistic-divergence"].value==support.config.parameters.ballistic)
            resumed=tick
        end
        if tick-resumed<180 then return {complete=false} end
        check("saved-flight-delivers-payload",s.saved_target.health<s.saved_health)
        return {complete=true,checks=checks,metrics={firing_cases=#s.rows}}
    end
    if not s then
        -- Functional checkpoints advance the same native ticks faster. Rendering
        -- and timing have separate fixtures and retain normal game speed.
        if support.config.checkpoint then game.speed=16 end
        for _,row in ipairs(prototypes.mod_data["esir-qc-bullet-visuals"].data.checks) do checks[#checks+1]=row end
        local surface=game.create_surface("bullet-visuals-qc",{width=128,height=128,autoplace_controls={},autoplace_settings={entity={treat_missing_as_default=false}}})
        surface.request_to_generate_chunks({0,0},2);surface.force_generate_chunk_requests()
        local tiles={};for x=-30,40 do for y=-12,12 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
        surface.set_tiles(tiles)
        -- Native test scenarios have a connected test player; put that player
        -- in range for the production only_when_visible tracer condition.
        for _,player in pairs(game.connected_players) do
            player.set_controller{type=defines.controllers.spectator};player.teleport({0,0},surface)
        end
        s={surface=surface,force=game.create_force("bullet-visual-qc"),index=1,rows={}}
        storage.bullet_visuals=s;begin(tick);return {complete=false}
    end
    if s.matrix_complete then
        if not physics.poll(s,tick,check) then return {complete=false} end
        local chest=s.surface.create_entity{name="steel-chest",position={-10,0},force=s.force}
        s.saved_ammo=chest.get_inventory(defines.inventory.chest)[1]
        s.saved_ammo.set_stack{name="piercing-rounds-magazine",count=1};s.saved_ammo.ammo=2
        s.saved_target=assert(s.surface.create_entity{name="esir-bullet-qc-target",position={-10,8},force="enemy"})
        s.saved_health=s.saved_target.health
        s.saved_projectile=assert(s.surface.create_entity{name="ei-bullet-visual-piercing-1-1-1",position={-20,8},
            force=s.force,source={-20,8},target={-10,8},speed=.1,max_range=32})
        s.complete=true
        return {complete=true,checks=checks,metrics={firing_cases=#s.rows,physics_pairs=#families*3,rows=s.rows}}
    end
    local c=s.case
    if c.mode==3 then c.weapon.energy=1000000000 end
    for _,p in pairs(s.surface.find_entities_filtered{type="projectile"}) do
        if p.name:find("^ei%-ballistic%-divergence%-") or p.name:find("^ei%-bullet%-visual%-") then c.projectiles=c.projectiles+1 end
    end
    c.tracers=c.tracers+#s.surface.find_entities_filtered{name="ei-bullet-tracer-"..c.family}
    if tick-c.start>=180 then
        local label=c.family.."-weapon-"..c.mode
        check("native-firing-"..label,c.target.health<c.health,c.health-c.target.health)
        check("native-consumption-"..label,not c.ammo.valid_for_read or c.ammo.ammo<3)
        if c.expected_flight then check("native-flight-"..label,c.projectiles>0,c.projectiles)
        elseif support.config.parameters.fidelity~="off" then
            if #game.connected_players>0 then check("instant-tracer-"..label,c.tracers>0,c.tracers)
            else check("unobserved-tracer-suppressed-"..label,c.tracers==0) end
        end
        s.rows[#s.rows+1]={family=c.family,weapon=c.mode,damage=c.health-c.target.health,projectiles=c.projectiles,tracers=c.tracers}
        s.index=s.index+1
        if s.index<=#families*5 then begin(tick)
        else
            c.weapon.destroy()
            s.matrix_complete=true
        end
    end
    return {complete=false}
end
return {poll=poll}
