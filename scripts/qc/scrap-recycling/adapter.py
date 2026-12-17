"""Stage the authored salvage graph and native automatic-reclamation fixture."""
from adapters import read, write


def stage(repo, main, helper, profile):
    source = repo / "scripts/qc/scrap-recycling"
    mode = profile.get("scrap_mode", "complex")
    if mode not in ("original", "complex"):
        raise ValueError("Invalid scrap mode")
    write(helper / "data-final-fixes.lua", read(source / "data.lua"))
    write(helper / "native-suite.lua", read(source / "runtime.lua"))
    write(helper / "baseline.lua", read(source / "baseline.lua"))
    write(helper / "expected.lua", read(source / "expected.lua"))
    write(helper / "utility-runtime.lua", read(source / "utility-runtime.lua"))
    write(helper / "pool-runtime.lua", read(source / "pool-runtime.lua"))
    write(helper / "settings-updates.lua", (
        'local setting=data.raw["string-setting"]["ei-scrap-recycling-mode"]\n'
        f'setting.default_value="{mode}"\nsetting.allowed_values={{"{mode}"}}\n'
        'setting.hidden=true\n'))
    with (helper / "settings-updates.lua").open("a", encoding="utf-8") as stream:
        no_triggers = "false" if profile.get("trigger_research") else "true"
        stream.write(f'data.raw["bool-setting"]["ei-no-triggers"].default_value={no_triggers}\n')
    return {"parameters": {"scrap_mode": mode}, "evidence": "Final graph, recovery arithmetic, automatic crafting and quality inheritance"}
