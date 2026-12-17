--==============================================================================
-- ESIR FILE MAP
-- owns: PARALLAX consumer scheduling, legacy radar handoff and admin reporting
-- loaded_by: control.lua
-- cadence: host-selected on_tick; one fleet call using the current entity allowance
-- storage_roots: storage.ei.parallax_monitor
-- remote_interfaces: consumes parallax-radar
--==============================================================================
-- blueprint: .codex/esir/blueprints/sweeping-radar.md#contract
local scheduler=require("lib/runtime-scheduler")
local transfer=require("__parallax-radar__.lib.transfer")
local adapter={}
local function call(method,...) return remote.call("parallax-radar",method,script.mod_name,...) end

local function report(tick)
    local s=call("status")
    scheduler.set_module_status("sweeping-radar",{radars=s.radars,jobs=s.jobs,
        observations=s.observations or 0,generated=s.generated or 0},tick)
    local monitor=storage.ei.parallax_monitor or {}
    storage.ei.parallax_monitor=monitor
    local job=s.rebuild
    if job and monitor.generation~=job.generation then
        if monitor.id then scheduler.finish_rebuild(monitor.id,"superseded",tick) end
        monitor.id=nil;monitor.generation=job.generation
    end
    local details=job and {reason=job.reason,phase="geometry",completed=job.completed,total=job.total,unit="radars",
        state=job.waiting>=job.total-job.completed and "waiting" or "running",eta_blocked=job.waiting>0,
        waiting_reason=job.waiting>0 and "radar-state" or false}
    monitor.id=scheduler.report_rebuild("sweeping-radar","reconstruction","all",monitor.id,details,tick)
end

-- blueprint-ref: .codex/esir/blueprints/sweeping-radar.md#lifecycle
function adapter.rebuild(tick,reason)
    -- A newly added overhaul may initialize before the existing companion receives its configuration change.
    if not call("is_registered") then return end
    storage.ei=storage.ei or {}
    local legacy=storage.ei.sweeping_radar
    local payload
    if legacy then
        for index,viewer in pairs(legacy.gui and legacy.gui.viewers or {}) do
            for _,list in ipairs{viewer.renders or {},viewer.beam_renders or {}} do
                for _,object in ipairs(list) do if object.valid then object.destroy() end end
            end
            local player=game.get_player(index)
            if player and player.gui.screen.ei_sweeping_radar_gui then player.gui.screen.ei_sweeping_radar_gui.destroy() end
        end
        legacy.gui=nil
        if legacy.rebuild and legacy.rebuild.id then scheduler.finish_rebuild(legacy.rebuild.id,"superseded",tick) end
        payload=transfer.encode(legacy)
    end
    assert(call("initialize",payload,reason),"PARALLAX radar adoption failed")
    storage.ei.sweeping_radar=nil
    report(tick)
end

function adapter.has_tick_work()
    return call("has_work") or (storage.ei.parallax_monitor and storage.ei.parallax_monitor.id~=nil)
end
-- blueprint-ref: .codex/esir/blueprints/sweeping-radar.md#tick-flow
function adapter.updater(event,allowance)
    call("step",event.tick,allowance)
    report(event.tick)
end
-- blueprint-ref: .codex/esir/blueprints/sweeping-radar.md#admin-repair
function adapter.repair_runtime_state(reason,tick)
    local ok=call("repair",reason,tick)
    report(tick)
    return ok
end
return adapter
