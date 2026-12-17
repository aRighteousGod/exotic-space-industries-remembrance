"""Measure native progression and operation with explicitly accounted fixture imports."""
import json
from adapters import read, write, append_main


def stage(repo, main, helper, profile):
    if profile.get("route"):
        write(helper / "data-final-fixes.lua", read(repo / "scripts/qc/geothermal-operating/data.lua"))
        append_main(main, "local operating_route=" + json.dumps(profile["route"]) + "\n" + read(repo / "scripts/qc/geothermal-operating/routes.lua"))
        return {"evidence": "Connected native later-age plant; researched prerequisites, completed bore depth, construction and startup imports are identified preparation"}
    write(main / "scripts/control/qc-geothermal-cycle.lua", read(repo / "scripts/qc/geothermal-operating/cycle.lua"))
    cycle = 'require("scripts/control/qc-geothermal-cycle")' if profile.get("cycle") else "nil"
    append_main(main, "local cycle=" + cycle + "\n" + read(repo / "scripts/qc/geothermal-operating/runtime.lua"))
    return {"evidence": "Native survey, drilling, commissioning and electricity; construction and external supplies are identified preparation"}
