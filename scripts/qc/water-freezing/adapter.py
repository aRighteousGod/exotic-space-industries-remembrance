"""Stage only the water-freezing data and native crafting fixture."""
from adapters import read, write


def stage(repo, main, helper, profile):
    source = repo / "scripts/qc/water-freezing"
    write(helper / "data-final-fixes.lua", read(source / "data.lua"))
    write(helper / "native-suite.lua", read(source / "runtime.lua"))
    return {"evidence": "Final recipe fields, native crafting, gas-output blocking, research flags and save/reload"}
