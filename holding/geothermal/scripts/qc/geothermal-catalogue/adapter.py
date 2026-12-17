"""Private startup matrix and real lab/scripted completion of the optional branch."""
import json
from adapters import read, write


def stage(repo, main, helper, profile):
    source = repo / "scripts/qc/geothermal-catalogue"
    common = read(repo / "scripts/qc/geothermal/data.lua")
    marker = 'data:extend{{type="mod-data",name="esir-qc-geothermal",data={checks=checks}}}'
    assert common.count(marker) == 1
    write(helper / "data-final-fixes.lua", common.replace(marker, read(source / "data.lua") + "\n" + marker))
    write(helper / "native-suite.lua", read(source / "runtime.lua"))
    selected = {"ei-no-triggers": profile["no_triggers"], "ei-tech-tree-flatten": profile["flatten"], "ei-no-tech-scaling": profile["no_scaling"]}
    selected.update(profile.get("companion_settings", {}))
    lines = []
    for name, value in sorted(selected.items()):
        kind = "bool-setting" if isinstance(value, bool) else "string-setting"
        literal = json.dumps(value)
        lines.append(f'local p=assert(data.raw[{json.dumps(kind)}][{json.dumps(name)}]);p.hidden=true;p.default_value={literal}')
        lines.append(f'p.forced_value={literal}' if isinstance(value, bool) else f'p.allowed_values={{{literal}}}')
    write(helper / "settings-updates.lua", "\n".join(lines) + "\n")
    return {"parameters": {"startup": selected}, "evidence": "Final research/menu catalogue plus native lab and scripted completion under the selected startup settings"}
