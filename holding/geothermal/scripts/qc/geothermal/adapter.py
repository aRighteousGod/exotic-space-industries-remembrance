"""Geothermal fixtures execute against managed private copies and native 2.1.24 state."""
from adapters import read, write, append_main


def stage(repo, main, helper, profile):
    source = repo / "scripts/qc/geothermal"
    write(helper / "data-final-fixes.lua", read(source / "data.lua"))
    write(helper / "native-suite.lua", read(source / "native.lua"))
    write(main / "scripts/control/qc-geothermal-circulation.lua", read(source / "circulation.lua"))
    write(main / "scripts/control/qc-geothermal-conversions.lua", read(source / "conversions.lua"))
    write(main / "scripts/control/qc-geothermal-hazards.lua", read(source / "hazards.lua"))
    write(main / "scripts/control/qc-geothermal-containment.lua", read(source / "containment.lua"))
    write(main / "scripts/control/qc-geothermal-cultivation.lua", read(source / "cultivation.lua"))
    write(main / "scripts/control/qc-geothermal-interface.lua", read(source / "interface.lua"))
    write(main / "scripts/control/qc-geothermal-control-center.lua", read(source / "control-center.lua"))
    write(main / "scripts/control/qc-geothermal-lifecycle.lua", read(source / "lifecycle.lua"))
    write(main / "scripts/control/qc-geothermal-persistence.lua", read(source / "persistence.lua"))
    write(main / "scripts/control/qc-geothermal-balance.lua", read(source / "balance.lua"))
    write(main / "scripts/control/qc-geothermal-ports.lua", read(source / "ports.lua"))
    write(main / "scripts/control/qc-geothermal-power-helpers.lua", read(source / "power-helpers.lua"))
    append_main(main, read(source / "runtime.lua"))
    return {"evidence": "Final catalogue and native spent-fluid/heat-buffer conservation probes"}
