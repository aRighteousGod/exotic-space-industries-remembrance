-- Native lifetime checks for derived contact art; no handler emulation or new cadence.
local bloom=require("scripts/control/mantle-bloom")
local scheduler=require("lib/runtime-scheduler")
local config=require("lib/geothermal-config")
local model={}

function model.begin(surface,tick,check)
    surface.request_to_generate_chunks({3000,0},3);surface.force_generate_chunk_requests()
    -- These lifetime probes run for a full rescue quarter. Remove unrelated
    -- native enemy combat from the isolated pad, as the natural-growth case does.
    local enemy_area={{2808,-192},{3272,232}}
    for _,entity in ipairs(surface.find_entities_filtered{area=enemy_area,force="enemy"}) do entity.destroy() end
    check("contact-fixture-no-ambient-enemies",surface.count_entities_filtered{area=enemy_area,force="enemy"}==0)
    for _,entity in ipairs(surface.find_entities_filtered{area={{2976,-24},{3080,40}}}) do entity.destroy{raise_destroy=true} end
    local tiles={};for x=2976,3080 do for y=-24,40 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
    local colony=assert(bloom.release(surface,{x=3000,y=0},game.forces.player,tick,0))
    scheduler.deadline_remove(bloom.state().queue,colony.id)
    local f={start=tick,colony=colony,entries={}}
    local s=bloom.state();local stock=colony.stock
    for index,name in ipairs{"steel-chest","stone-furnace","assembling-machine-2","ei-geothermal-exchanger","ei-geothermal-abyssal-boring-rig"} do
        local entity=assert(surface.create_entity{name=name,position={3010+index*12,0},force="player"})
        bloom.contact(entity,colony,tick)
        local record=assert(s.encasements[entity.unit_number]);local visual=record.contact_visual
        f.entries[index]={entity=entity,record=record,visual=visual,id=entity.unit_number}
        check("contact-neutral-helper-band-"..index,visual and visual.valid and visual.force.name=="neutral"
            and not visual.destructible and not visual.minable_flag and visual.graphics_variation==index)
        check("contact-exact-machine-centre-"..index,visual and visual.valid
            and visual.position.x==entity.position.x and visual.position.y==entity.position.y)
        check("contact-helper-outside-colony-"..index,visual and not s.members[visual.unit_number]
            and not bloom.can_encase(visual) and not record.cocoon and entity.minable_flag)
    end
    check("contact-art-no-resource-cost",colony.stock==stock and colony.biomass==96 and colony.heat==0)
    local entry=f.entries[1];local record=entry.record
    record.started=tick-config.contact_ticks -- Explicit fixture preparation, not elapsed-contact evidence.
    colony.stock=0
    bloom.contact(entry.entity,colony,tick)
    check("contact-kept-after-rejected-cocoon",record.contact_visual==entry.visual and entry.visual.valid
        and not record.cocoon and record.started==tick-config.contact_ticks and not record.deadline and colony.stock==0)
    colony.stock=stock;colony.heat=200000 -- Explicit cocoon fixture feedstock; art itself still costs zero.
    for index,current in ipairs(f.entries) do
        current.record.started=tick-config.contact_ticks
        bloom.contact(current.entity,colony,tick)
        check("contact-replaced-after-cocoon-"..index,not current.visual.valid and not current.record.contact_visual
            and current.record.cocoon.valid and current.record.cocoon.graphics_variation==(index-1)*4+1)
        local cocoon=current.record.cocoon
        check("cocoon-exact-machine-centre-"..index,cocoon.valid
            and cocoon.position.x==current.entity.position.x and cocoon.position.y==current.entity.position.y)
        current.record.cocoon.die(game.forces.player)
        check("contact-rescue-keeps-machine-"..index,current.entity.valid and current.entity.minable_flag)
        bloom.contact(current.entity,colony,tick)
        current.record=assert(s.encasements[current.id]);current.visual=current.record.contact_visual
    end
    check("contact-only-real-cocoons-spend-stock",colony.stock==stock-20 and colony.heat==0)
    entry=f.entries[2];local old=entry.visual;local started=entry.record.started
    old.destroy();bloom.contact(entry.entity,colony,tick)
    entry.visual=entry.record.contact_visual
    check("contact-repairs-external-helper-loss",entry.visual and entry.visual.valid and entry.record.started==started)
    local clone=entry.visual.clone{position={3050,24}}
    check("contact-clone-is-retired",not clone or not clone.valid)
    local moved=entry.entity.teleport({3036,20})
    bloom.contact(entry.entity,colony,tick)
    check("contact-follows-native-teleport",moved and entry.visual.position.x==entry.entity.position.x
        and entry.visual.position.y==entry.entity.position.y and entry.record.started==started)
    local force=game.create_force("bloom-contact-owner")
    entry.entity.force=force;bloom.contact(entry.entity,colony,tick)
    check("contact-force-change-stays-decorative",entry.visual.force.name=="neutral" and entry.record.started==started)
    entry=f.entries[1];entry.entity.destroy{raise_destroy=true}
    check("contact-raised-removal-cleans-helper",not entry.visual.valid and not s.encasements[entry.id])
    entry=f.entries[2];entry.entity.destroy()
    f.silent=entry
    -- Entry three has no colony body within contact range; its native queue visit
    -- must retire both the uninterrupted-contact record and the helper.
    f.lost=f.entries[3]
    entry=f.entries[4]
    -- The ecology owner deliberately protects unregistered custom surfaces.
    -- Use a supported planet, as the existing saved-surface deletion case does.
    local destination=game.planets.vulcanus.surface or game.planets.vulcanus.create_surface()
    destination.request_to_generate_chunks({0,0},1);destination.force_generate_chunk_requests()
    for _,entity in ipairs(destination.find_entities_filtered{area={{-16,-16},{16,16}}}) do entity.destroy() end
    local ground={};for x=-16,16 do for y=-16,16 do ground[#ground+1]={name="refined-concrete",position={x,y}} end end
    destination.set_tiles(ground)
    -- Structures cannot teleport between surfaces in 2.1.24. Exercise deletion
    -- with a genuinely surface-local target and colony instead.
    entry.entity.destroy{raise_destroy=true}
    local local_colony=assert(bloom.release(destination,{x=-8,y=0},game.forces.player,tick,0))
    local local_machine=assert(destination.create_entity{name="assembling-machine-2",position={8,0},force="player"})
    bloom.contact(local_machine,local_colony,tick)
    local local_record=assert(s.encasements[local_machine.unit_number])
    entry={entity=local_machine,record=local_record,visual=local_record.contact_visual,id=local_machine.unit_number}
    check("contact-surface-local-helper",entry.visual and entry.visual.valid and entry.visual.surface==destination)
    f.deleted=entry
    check("contact-surface-delete-admitted",game.delete_surface(destination))
    colony.heat=1000000 -- Explicit support for the isolated node and legacy-cocoon probes.
    assert(bloom.qc.spawn(colony,"node",{x=3064,y=24},8,tick,true))
    f.queued=assert(surface.create_entity{name="assembling-machine-2",position={3064,20},force="player"})
    bloom.contact(f.queued,colony,tick)
    f.queued_record=assert(s.encasements[f.queued.unit_number]);f.queued_started=f.queued_record.started
    f.queued_record.contact_visual.destroy() -- The normal deadline queue must repair this one.
    f.large=f.entries[5].entity;f.entries[5].record.started=tick-config.contact_ticks
    bloom.contact(f.large,colony,tick)
    f.legacy=assert(s.encasements[f.large.unit_number]);assert(f.legacy.cocoon)
    f.legacy_id=f.legacy.cocoon.unit_number;f.large_id=f.large.unit_number
    f.legacy_deadline=f.legacy.deadline;f.legacy.presentation_band=nil
    local shifted={x=f.large.position.x+.5,y=f.large.position.y+.5}
    local moved_legacy=f.legacy.cocoon.teleport(shifted,nil,false,false) -- Explicitly prepare displaced artwork.
    check("contact-legacy-centre-repair-precondition",moved_legacy
        and f.legacy.cocoon.position.x==shifted.x and f.legacy.cocoon.position.y==shifted.y,
        {moved=moved_legacy,expected=shifted,actual=f.legacy.cocoon.position})
    -- An even target needs an off-grid destination for the odd cocoon body.
    f.even=assert(surface.create_entity{name="stone-furnace",position={3052,20},force="player"})
    bloom.contact(f.even,colony,tick)
    local even=assert(s.encasements[f.even.unit_number]);even.started=tick-config.contact_ticks
    bloom.contact(f.even,colony,tick);assert(even.cocoon)
    f.even_record=even;f.even_deadline=even.deadline;f.even_cocoon_id=even.cocoon.unit_number
    local even_shift={x=f.even.position.x+.5,y=f.even.position.y+.5}
    local even_moved=even.cocoon.teleport(even_shift,nil,false,false)
    check("contact-legacy-even-centre-precondition",even_moved and even.cocoon.position.x==even_shift.x
        and even.cocoon.position.y==even_shift.y,{moved=even_moved,expected=even_shift,actual=even.cocoon.position})
    return f
end

function model.step(f,tick,check)
    if f.done then return end
    local s=bloom.state()
    if not f.cleanup_checked and tick-f.start>=120 then
        for label,entry in pairs{silent=f.silent,lost=f.lost,surface=f.deleted} do
            check("contact-native-cleanup-"..label,not entry.visual.valid and not s.encasements[entry.id])
        end
        local visual=f.queued_record.contact_visual
        check("contact-native-queue-repair",visual and visual.valid and f.queued_record.started==f.queued_started
            and not f.queued_record.cocoon and f.queued.minable_flag)
        f.queued.destroy{raise_destroy=true}
        check("contact-repaired-helper-cleanup",visual and not visual.valid)
        f.cleanup_checked=true
    end
    if not f.band_checked and tick-f.start>=f.legacy.rescue_duration/4+60 then
        check("contact-legacy-large-band-quarter",f.legacy.presentation_band==5 and f.legacy.cocoon.valid
            and f.legacy.cocoon.graphics_variation==18 and f.legacy.deadline==f.legacy_deadline,
            {target_valid=f.large.valid,cocoon_valid=f.legacy.cocoon.valid,
                target_death=bloom.qc.deaths[f.large_id],cocoon_death=bloom.qc.deaths[f.legacy_id],
                encasement_present=s.encasements[f.large_id]~=nil})
        check("contact-legacy-cocoon-centre-repaired",f.legacy.cocoon.valid and f.large.valid
            and f.legacy.cocoon.unit_number==f.legacy_id
            and f.legacy.cocoon.position.x==f.large.position.x and f.legacy.cocoon.position.y==f.large.position.y
            and f.legacy.deadline==f.legacy_deadline)
        local even=f.even_record.cocoon
        check("contact-legacy-even-centre-repaired",even and even.valid and f.even.valid
            and even.unit_number==f.even_cocoon_id
            and even.position.x==f.even.position.x and even.position.y==f.even.position.y
            and f.even_record.deadline==f.even_deadline)
        if even and even.valid then even.die(game.forces.player) end
        check("contact-legacy-even-rescue",f.even.valid and f.even.minable_flag)
        if f.even.valid then f.even.destroy{raise_destroy=true} end
        if f.legacy.cocoon.valid then f.legacy.cocoon.die(game.forces.player) end
        check("contact-legacy-large-rescue",f.large.valid and f.large.minable_flag)
        if f.large.valid then f.large.destroy{raise_destroy=true} end
        f.band_checked=true
    end
    f.done=f.cleanup_checked and f.band_checked
end
return model
