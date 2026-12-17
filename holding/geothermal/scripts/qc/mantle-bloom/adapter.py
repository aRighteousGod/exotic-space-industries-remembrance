"""Native Bloom fixtures are injected only into the managed private main copy."""
from adapters import read, write, append_main


def stage(repo, main, helper, profile):
    # Private observation surface for bounded native state probes. The shipped
    # module never exposes its growth/admission internals through remote APIs.
    module = main / "scripts/control/mantle-bloom.lua"
    source = read(module)
    source = source.removesuffix("return model\n") + '''
local qc_deaths={}
local qc_impacts={}
local qc_removed=model.on_removed
model.on_removed=function(event)
    if event.name==defines.events.on_entity_died and event.entity and event.entity.valid and event.entity.unit_number then
        local cause=event.cause and event.cause.valid and event.cause
        qc_deaths[event.entity.unit_number]={tick=event.tick,cause=cause and cause.name,force=cause and cause.force.name,
            cause_id=cause and cause.unit_number}
    end
    return qc_removed(event)
end
local original_impact=model.on_ground_impact
model.on_ground_impact=function(event)
    if event.target_position then
        qc_impacts[#qc_impacts+1]={tick=event.tick,surface_index=event.surface_index,position=event.target_position}
    end
    return original_impact(event)
end
model.qc={spawn=spawn,grow=grow,step=step,organ_step=organ_step,feed=feed,connectivity_step=connectivity_step,
    sterile_step=sterile_step,pending_ground_step=pending_ground_step,allowed_ground=allowed_ground,
    deaths=qc_deaths,ground_impacts=qc_impacts,get_owners=function() return owners end}
return model
'''
    write(module, source)
    terrain = main / "scripts/control/terrain-evolution.lua"
    terrain_source = read(terrain)
    terrain_source = terrain_source.replace("local function query(root,budget,surface,filter)",
        "local qc_ground_queries=0\nlocal function query(root,budget,surface,filter)")
    terrain_source = terrain_source.replace("return surface.find_entities_filtered(filter)",
        "qc_ground_queries=qc_ground_queries+1\n    return surface.find_entities_filtered(filter)")
    terrain_source = terrain_source.removesuffix("return model\n") + \
        "model.qc_ground_queries=function() return qc_ground_queries end\nreturn model\n"
    write(terrain, terrain_source)
    write(main / "scripts/control/qc-bloom-colonies.lua", read(repo / "scripts/qc/mantle-bloom/colonies.lua"))
    write(main / "scripts/control/qc-bloom-persistence.lua", read(repo / "scripts/qc/mantle-bloom/persistence.lua"))
    write(main / "scripts/control/qc-bloom-protection.lua", read(repo / "scripts/qc/mantle-bloom/protection.lua"))
    write(main / "scripts/control/qc-bloom-natural-growth.lua", read(repo / "scripts/qc/mantle-bloom/natural-growth.lua"))
    write(main / "scripts/control/qc-bloom-settings.lua", read(repo / "scripts/qc/mantle-bloom/settings.lua"))
    write(main / "scripts/control/qc-bloom-presentation.lua", read(repo / "scripts/qc/mantle-bloom/presentation.lua"))
    write(main / "scripts/control/qc-bloom-sterilization.lua", read(repo / "scripts/qc/mantle-bloom/sterilization.lua"))
    write(main / "scripts/control/qc-bloom-purge-front.lua", read(repo / "scripts/qc/mantle-bloom/purge-front.lua"))
    append_main(main, read(repo / "scripts/qc/mantle-bloom/runtime.lua"))
    return {"evidence": "Native rescue timing and custody, sterilant combat, controlled colony-stage/resource/cap/connectivity probes"}
