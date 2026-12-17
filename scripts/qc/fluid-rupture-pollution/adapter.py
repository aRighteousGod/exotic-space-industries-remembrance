"""Stage focused pollution assertions only in the managed private source copy."""
from adapters import append_main, read, replace, write


def stage(repo, main, helper, profile):
    source = repo / "scripts/qc/fluid-rupture-pollution"
    write(helper / "data-final-fixes.lua", read(source / "data.lua"))
    write(helper / "rupture-checks.lua", read(source / "runtime.lua"))
    path = main / "scripts/control/fluid-safety.lua"
    write(path, replace(read(path), "return model", "model.pollution_qc = {context=resolve_breach_context, spec=build_aftermath_spec}\nreturn model"))
    append_main(main, '''local checks=require("__esir-qc-native-tests__.rupture-checks")
local effects=require("scripts/control/fluid-rupture-effects")
local safety=require("scripts/control/fluid-safety")
local scheduler=require("scripts/control/flammable-rupture-scheduler")
remote.add_interface("esir-native-tests", {step=function(tick)
    return checks.step(tick,effects,safety,scheduler)
end})
''')
    return {"evidence": "Final identity, actual native deaths and fluid-safety breaches, controlled thermal producer and underground effects, next-tick statistics and saved paid emissions"}
