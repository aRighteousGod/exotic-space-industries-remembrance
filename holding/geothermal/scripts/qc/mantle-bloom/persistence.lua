-- Serialized cocoons and native identity. Contact times are injected only to
-- prepare a checkpoint; the candidate suite separately measures real deadlines.
local bloom=require("scripts/control/mantle-bloom")
local scheduler=require("lib/runtime-scheduler")
local config=require("lib/geothermal-config")
local model={}
local resumed

local function land(surface,position)
    surface.request_to_generate_chunks(position,2);surface.force_generate_chunk_requests()
    local area={{position.x-24,position.y-24},{position.x+32,position.y+32}}
    for _,entity in ipairs(surface.find_entities_filtered{area=area,type={"tree","simple-entity","resource"}}) do entity.destroy() end
    local tiles={};for x=position.x-24,position.x+32 do for y=position.y-24,position.y+32 do tiles[#tiles+1]={name="refined-concrete",position={x,y}} end end
    surface.set_tiles(tiles)
end

function model.checkpoint(tick,check)
    local surface=game.planets.nauvis.surface;land(surface,{x=-768,y=0})
    local f={surface=surface};storage.esir_native_bloom=f
    f.machine=assert(surface.create_entity{name="assembling-machine-2",position={-760,0},force="player",quality=prototypes.quality.legendary and "legendary" or "normal"})
    f.machine.set_recipe("iron-gear-wheel");f.machine.get_inventory(defines.inventory.crafter_input).insert{name="iron-plate",count=20}
    f.fluid_machine=assert(surface.create_entity{name="ei-geothermal-exchanger",position={-760,12},force="player"})
    f.fluid_machine.set_recipe("ei-geothermal-brine-to-steam");f.fluid_machine.disabled_by_script=true;f.fluid_machine.minable_flag=false
    f.fluid_machine.set_fluid(1,{name="ei-geothermal-hot-brine",amount=50,temperature=300})
    f.colony=assert(bloom.release(surface,{x=-776,y=0},game.forces.player,tick,24e6))
    scheduler.deadline_remove(bloom.state().queue,f.colony.id)
    surface.set_hidden_tile({-776,0},"grass-1")
    f.entries={}
    local original_duration=settings.global["ei-geothermal-rescue-seconds"].value
    for index,entity in ipairs{f.machine,f.fluid_machine} do
        settings.global["ei-geothermal-rescue-seconds"]={value=index==1 and 30 or 600}
        local original_disabled=entity.disabled_by_script;local original_minable=entity.minable_flag
        bloom.contact(entity,f.colony,tick-config.contact_ticks);bloom.contact(entity,f.colony,tick)
        local record=assert(bloom.state().encasements[entity.unit_number])
        check("checkpoint-cocoon-created-"..entity.unit_number,record.cocoon and record.cocoon.valid)
        f.entries[#f.entries+1]={entity=entity,id=entity.unit_number,cocoon_id=record.cocoon.unit_number,deadline=record.deadline,
            encased_at=record.encased_at,rescue_duration=record.rescue_duration,
            original_disabled=original_disabled,original_minable=original_minable,quality=entity.quality.name,recipe=entity.get_recipe().name}
    end
    settings.global["ei-geothermal-rescue-seconds"]={value=original_duration}
    f.contact_machine=assert(surface.create_entity{name="steel-chest",position={-752,24},force="player"})
    bloom.contact(f.contact_machine,f.colony,tick)
    f.contact_record=assert(bloom.state().encasements[f.contact_machine.unit_number])
    f.contact_visual=f.contact_record.contact_visual
    f.contact_visual_id=f.contact_visual.unit_number
    check("checkpoint-contact-helper",f.contact_visual.valid and not f.contact_record.cocoon)
    f.snapshot={id=f.colony.id,biomass=f.colony.biomass,stock=f.colony.stock,heat=f.colony.heat,fluid=f.fluid_machine.get_fluid(1)}
    bloom.sterilize(surface,{x=-744,y=24},tick-60)
    bloom.sterilize(surface,{x=-744,y=24},tick)
    f.sterile_key=surface.index..":-744:24";f.sterile_expiry=tick+config.sterile_ticks
    f.sterile_queued=bloom.state().sterile_queue.nodes[bloom.state().sterile_queue.indices[f.sterile_key]].due
    local original_owners=bloom.qc.get_owners()
    bloom.configure{protected_site_status=function() return nil end}
    bloom.sterilize_area(surface,{x=-740,y=24},tick-20)
    bloom.sterilize_area(surface,{x=-740,y=24},tick)
    bloom.configure(original_owners)
    f.pending_key=surface.index..":-740:24";f.pending_expiry=tick+config.sterile_ticks
    -- Preserve unresolved work across the checkpoint without allowing preparation
    -- ticks to resolve it; the candidate suite exercises ordinary admission time.
    f.pending_due=tick+600
    for key in pairs(bloom.state().pending_ground) do
        scheduler.deadline_put(bloom.state().pending_ground_queue,key,f.pending_due)
    end
    check("checkpoint-biomass-is-conserved",f.colony.biomass==96 and f.colony.stock==24)
    check("checkpoint-native-operation-suspended",f.machine.disabled_by_script and not f.machine.minable_flag)
    return true
end

function model.restore(tick,check)
    local f=assert(storage.esir_native_bloom,"Missing Bloom checkpoint");local s=bloom.state()
    if not resumed then
        resumed=tick;local saved=f.snapshot
        check("saved-renewed-ground-deadline",s.sterilized[f.sterile_key]==f.sterile_expiry
            and s.sterile_queue.indices[f.sterile_key]~=nil)
        check("saved-lazy-ground-queue-deadline",s.sterile_queue.nodes[s.sterile_queue.indices[f.sterile_key]].due==f.sterile_queued)
        -- Isolate synthetic expiry from other tiles and native colony clocks.
        local saved_ledger,saved_queue=s.sterilized,s.sterile_queue
        s.sterilized={[f.sterile_key]=saved_ledger[f.sterile_key]}
        s.sterile_queue=scheduler.ensure_deadline_queue()
        scheduler.deadline_put(s.sterile_queue,f.sterile_key,f.sterile_queued)
        bloom.qc.sterile_step(s,f.sterile_queued)
        check("saved-renewal-requeues-at-old-deadline",s.sterilized[f.sterile_key]==f.sterile_expiry
            and s.sterile_queue.nodes[s.sterile_queue.indices[f.sterile_key]].due==f.sterile_expiry)
        s.sterilized=saved_ledger;s.sterile_queue=saved_queue
        local pending=s.pending_ground[f.pending_key]
        check("saved-pending-ground-deadline",pending and pending.expiry==f.pending_expiry
            and s.pending_ground_queue.nodes[s.pending_ground_queue.indices[f.pending_key]].due==f.pending_due)
        local saved_pending,saved_pending_queue=s.pending_ground,s.pending_ground_queue
        s.pending_ground={[f.pending_key]=pending};s.pending_ground_queue=scheduler.ensure_deadline_queue()
        scheduler.deadline_put(s.pending_ground_queue,f.pending_key,f.pending_due)
        bloom.qc.pending_ground_step(s,f.pending_due)
        check("saved-pending-resolution-keeps-original-expiry",not s.pending_ground[f.pending_key]
            and s.sterilized[f.pending_key]==f.pending_expiry)
        s.pending_ground=saved_pending;s.pending_ground_queue=saved_pending_queue
        s.pending_ground[f.pending_key]=nil;scheduler.deadline_remove(s.pending_ground_queue,f.pending_key)
        check("saved-colony-identity",s.colonies[saved.id]==f.colony)
        check("saved-colony-resource-ledgers",f.colony.biomass==saved.biomass and f.colony.stock==saved.stock and f.colony.heat==saved.heat)
        check("saved-contact-helper-identity",f.contact_visual.valid and f.contact_visual.unit_number==f.contact_visual_id
            and f.contact_record.contact_visual==f.contact_visual and not f.contact_record.cocoon
            and f.contact_visual.force.name=="neutral" and not s.members[f.contact_visual_id])
        f.contact_machine.destroy{raise_destroy=true}
        check("saved-contact-helper-cleanup",not f.contact_visual.valid)
        for _,entry in ipairs(f.entries) do
            local record=s.encasements[entry.id];local entity=entry.entity
            check("saved-native-encasement-"..entry.id,record and record.entity==entity and record.cocoon.unit_number==entry.cocoon_id)
            check("saved-rescue-deadline-"..entry.id,record.deadline==entry.deadline and s.encasement_queue.indices[entry.id]~=nil)
            check("saved-captured-duration-"..entry.id,record.encased_at==entry.encased_at and record.rescue_duration==entry.rescue_duration)
            check("saved-cocoon-presentation-band-"..entry.id,record.presentation_band~=nil
                and record.cocoon.graphics_variation>=(record.presentation_band-1)*4+1
                and record.cocoon.graphics_variation<=record.presentation_band*4)
            check("saved-quality-recipe-"..entry.id,entity.quality.name==entry.quality and entity.get_recipe().name==entry.recipe)
            check("saved-original-flags-"..entry.id,record.original_disabled==entry.original_disabled and record.original_minable==entry.original_minable)
        end
        check("saved-encased-inventory",f.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==20)
        local fluid=f.fluid_machine.get_fluid(1)
        check("saved-encased-local-fluid",fluid.name==saved.fluid.name and fluid.amount==saved.fluid.amount and fluid.temperature==saved.fluid.temperature)
        check("saved-encased-machine-cannot-be-mined",not f.machine.mine{})
        local clone=assert(f.machine.clone{position={-776,24}})
        check("native-encased-clone-unencased-flags",not clone.disabled_by_script and clone.minable_flag and not s.encasements[clone.unit_number])
        clone.destroy{raise_destroy=true}
        local force=game.create_force("bloom-saved-owner");f.machine.force=force
        for _,entry in ipairs(f.entries) do
            s.encasements[entry.id].cocoon.die(game.forces.player)
            check("saved-rescue-restores-owned-flags-"..entry.id,entry.entity.disabled_by_script==entry.original_disabled and entry.entity.minable_flag==entry.original_minable)
        end
        check("native-encasement-force-change-preserved",f.machine.force==force)
        check("saved-rescue-keeps-inventory",f.machine.get_inventory(defines.inventory.crafter_input).get_item_count("iron-plate")==20)
        local tile=f.surface.get_tile(-776,0)
        check("saved-foundation-hidden-terrain",tile.name=="refined-concrete" and tile.hidden_tile=="grass-1")
        bloom.contact(f.machine,f.colony,tick-config.contact_ticks);bloom.contact(f.machine,f.colony,tick)
        check("native-protection-change-fixture",s.encasements[f.machine.unit_number] and not f.machine.minable_flag)
        f.machine.destructible=false
    elseif tick-resumed==120 then
        check("native-new-protection-releases-cocoon",not s.encasements[f.machine.unit_number] and not f.machine.disabled_by_script and f.machine.minable_flag and not f.machine.destructible)
        local surface=game.planets.vulcanus.surface or game.planets.vulcanus.create_surface();land(surface,{x=0,y=0})
        local machine=assert(surface.create_entity{name="assembling-machine-2",position={8,0},force="player"})
        local colony=assert(bloom.release(surface,{x=-8,y=0},game.forces.player,tick,24e6))
        bloom.contact(machine,colony,tick-config.contact_ticks);bloom.contact(machine,colony,tick)
        f.deleted={surface=surface.index,colony=colony.id,machine=machine.unit_number}
        bloom.sterilize(surface,{x=24,y=24},tick)
        f.deleted.sterile_key=surface.index..":24:24"
        local original_owners=bloom.qc.get_owners()
        bloom.configure{protected_site_status=function() return nil end}
        bloom.sterilize_area(surface,{x=16,y=24},tick)
        bloom.configure(original_owners)
        f.deleted.pending_key=surface.index..":16:24"
        check("native-surface-delete-has-pending-ground",s.pending_ground[f.deleted.pending_key]~=nil)
        check("native-encased-surface-delete-admitted",game.delete_surface(surface))
    elseif tick-resumed==180 then
        check("native-surface-delete-retires-encasement",not s.encasements[f.deleted.machine] and not s.colonies[f.deleted.colony])
        local found=false;for _,member in pairs(s.members) do if member.colony==f.deleted.colony then found=true end end
        check("native-surface-delete-retires-members",not found and not game.surfaces[f.deleted.surface])
        check("native-surface-delete-retires-sterile-ground",not s.sterilized[f.deleted.sterile_key]
            and not s.sterile_queue.indices[f.deleted.sterile_key])
        check("native-surface-delete-retires-pending-ground",not s.pending_ground[f.deleted.pending_key]
            and not s.pending_ground_queue.indices[f.deleted.pending_key])
        return true
    end
    return false
end
return model
