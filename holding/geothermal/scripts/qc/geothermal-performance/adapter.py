"""Measure the feature dispatcher without changing its gameplay limits."""
from adapters import read, write, append_main


def stage(repo, main, helper, profile):
    path = main / "scripts/control/mantle-bloom.lua"
    source = read(path)
    assert source.endswith("return model\n")
    write(path, source.removesuffix("return model\n") + "model.qc={spawn=spawn,grow=grow,ground=allowed_ground,protected=function(surface,position) return owners.protected_site and owners.protected_site(surface,position) or false end}\nreturn model\n")
    append_main(main, read(repo / "scripts/qc/geothermal-performance/runtime.lua"))
    return {"parameters": {"budget": profile["budget"]},
            "evidence": "LuaProfiler dispatcher timings with native well pairs, bounded queues, dashboards and seeded mature colonies; external fixture supplies excluded"}
