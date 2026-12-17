"""Repeat the existing benchmark, changing only the untimed subscription witness for the experimental build."""
from types import SimpleNamespace
from zipfile import ZipFile
from build import WORK,OUT,BASE,NAME,OUTPUT,PACK
from particle_benchmark import benchmark,digest,PROBE

fixture=WORK/"bench-input"
fixture.mkdir(exist_ok=True)
with ZipFile(OUTPUT/"particle-benchmark-fixture.zip") as z:z.extractall(fixture)
mod=fixture/"mods"/(PROBE+"_0.1.0")
info=mod/"info.json"
info.write_text(info.read_text().replace(" = 0.2.1"," >= 0.2.1"))
control=mod/"control.lua"
text=control.read_text()
assert text.count("and peak.ticking,")==1
control.write_text(text.replace("peak.actors==6","peak.actors==(script.active_mods[\"esir-plasma-effect-assets\"]==\"0.2.1\" and 6 or 0)").replace(
    "and peak.ticking,",'and peak.ticking==(script.active_mods["esir-plasma-effect-assets"]=="0.2.1"),'))
inst=mod/"instrument-control.lua"
text=inst.read_text()
marker="local births=0"
assert text.count(marker)==1
text=text.replace('    remote.add_interface','''    local emitted=0
    if script.active_mods["esir-plasma-effect-assets"]=="0.2.2" then
        local wave=require("__esir-plasma-effect-assets__.lib.ground_shockwave")
        local emit=wave.emit
        wave.emit=function(surface,state,...)
            local before=state.births
            emit(surface,state,...)
            emitted=emitted+state.births-before
        end
    end
    remote.add_interface''')
inst.write_text(text.replace(marker,'''local seen={}
        for _,q in pairs(storage.queues or {}) do
            for _,list in pairs(q.due) do for _,shot in ipairs(list) do seen[shot]=true end end
        end
        if next(seen) then a={}; for shot in pairs(seen) do a[#a+1]=shot end end
        '''+marker).replace("births=births,","births=emitted>0 and emitted or births,"))
candidate=OUT/(NAME+".zip")
benchmark(SimpleNamespace(work=WORK/("bench-"+digest(candidate)[:12]),output=OUT,fixture=fixture,reference=BASE,candidate=candidate))
