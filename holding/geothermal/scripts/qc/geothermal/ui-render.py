"""Managed native geothermal GUI captures; layout review is a separate verdict."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/"scripts/qc/native-tests"))
import runner

def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2),encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--engine",type=Path,required=True)
    parser.add_argument("--baseline",type=Path)
    parser.add_argument("--locale",default="en")
    parser.add_argument("--width",type=int,default=1280)
    parser.add_argument("--height",type=int,default=720)
    parser.add_argument("--scale",type=float,default=1)
    parser.add_argument("--interactive",action="store_true",help="Hold a visible private fixture for native mouse and keyboard acceptance")
    parser.add_argument("--handoff",action="store_true",help="Capture native machine navigation and return controls")
    parser.add_argument("--abc",action="store_true",help="Capture changed hazard, rescue and balance controls")
    parser.add_argument("--hazard-overview",action="store_true",help="Capture dense personal threat markers without an occluding native window")
    parser.add_argument("--world",action="store_true",help="Capture alpha threat sprites on six terrains by day/night and two zooms")
    parser.add_argument("--launcher",action="store_true",help="Capture the top-left launcher and the center with its personal toggle on/off")
    args=parser.parse_args()
    assert not args.handoff or not (args.baseline or args.interactive)
    assert sum(bool(x) for x in (args.handoff,args.abc,args.hazard_overview,args.world,args.launcher,args.baseline,args.interactive))<=1
    before=runner.source_inputs.snapshot(ROOT)
    # Preserve the configured entry path so staging and launch receipts name the
    # engine requested by the caller, including a repository engine junction.
    engine=args.engine.absolute()
    record=runner.managed("stage",{"quality":"enabled","base_only":False,"test_dependencies":[],
        "scenario":"geothermal-ui","engine":str(engine),"reproduction":subprocess.list2cmdline(["python",*sys.argv])})
    evidence=Path(record["evidence"]);main_mod=Path(record["mutable"]["exotic-space-industries-remembrance"])
    helper=Path(record["mutable"]["esir-qc-native-tests"])
    result={"passed":False,"run_id":record["run_id"],"scope":"rendered geothermal UI","baseline":bool(args.baseline)}
    try:
        assert Path(record["engine"]).absolute()==engine,"Managed staging changed the requested engine entry path"
        if args.baseline:
            # Only this runner's private mutable source is replaced. The immutable
            # archive and real checkout are never edited or moved.
            assert main_mod.resolve()!=ROOT/"exotic-space-industries-remembrance"
            assert main_mod.resolve().is_relative_to((ROOT/".factorio-qc").resolve())
            with zipfile.ZipFile(args.baseline) as archive:
                names=archive.namelist()
                assert all(not Path(n).is_absolute() and ".." not in Path(n).parts for n in names)
                assert "info.json" in names
                for path in main_mod.rglob("*"):
                    # Binary media can still be hard-linked in a mutable view.
                    # Unlink every old leaf before extraction, including files
                    # present in the archive, so writes cannot touch the source.
                    if path.is_file(): path.unlink()
                archive.extractall(main_mod)
            result["baseline_sha256"]=hashlib.sha256(args.baseline.read_bytes()).hexdigest()
        record.update(mod_view_root=runner.native_path(record["mods"]),write_data_root=record["write_data"],scratch_root=record["scratch"])
        write(evidence/"context.json",record)
        selected={row["name"]:row["enabled"] for row in runner.read_json(Path(record["mods"])/"mod-list.json")["mods"]}
        info=runner.read_json(helper/"info.json")
        info["dependencies"]=["base = 2.1.24"]+["? "+name for name,enabled in sorted(selected.items()) if enabled and name not in ("base",info["name"])]
        write(helper/"info.json",info)
        shutil.copy2(ROOT/"scripts/qc/geothermal/ui-capture.lua",main_mod/"scripts/control/qc-geothermal-ui-capture.lua")
        for name in ("hazards","world"):
            shutil.copy2(ROOT/f"scripts/qc/geothermal/ui-{name}.lua",main_mod/f"scripts/control/qc-geothermal-ui-{name}.lua")
        with (main_mod/"control.lua").open("a",encoding="utf-8") as file: file.write('\nrequire("scripts/control/qc-geothermal-ui-capture")\n')
        if args.interactive:
            shutil.copy2(ROOT/"scripts/qc/geothermal/ui-input.lua",main_mod/"scripts/control/qc-geothermal-ui-input.lua")
            with (main_mod/"control.lua").open("a",encoding="utf-8") as file: file.write('\nrequire("scripts/control/qc-geothermal-ui-input")\n')
        (helper/"control.lua").write_text('''local config=require("fixture-config")
script.on_init(function()
    local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
    for name,prototype in pairs(prototypes.mod_setting) do defaults[prototype.setting_type][name]=prototype.default_value end
    helpers.write_file("native-setting-defaults.json",helpers.table_to_json{run_id=config.run_id,suite=config.suite,
        profile=config.profile,phase=config.phase,input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
    if remote.interfaces.freeplay then remote.call("freeplay","set_skip_intro",true);remote.call("freeplay","set_disable_crashsite",true) end
end)
script.on_event(defines.events.on_tick,function(event) remote.call("esir-geothermal-ui-capture","step",event.tick) end)
script.on_event(defines.events.on_player_created,function(event) game.tick_paused=false end)
''',encoding="utf-8")
        fixture={"run_id":record["run_id"],"expected_mods":selected,"input_hash":"pending","suite":"geothermal-ui",
            "profile":args.locale,"phase":"candidate","engine_version":"2.1.24","parameters":{"baseline":bool(args.baseline),"interactive":args.interactive,"handoff":args.handoff,"abc":args.abc,"hazard_overview":args.hazard_overview,"world":args.world,"launcher":args.launcher}}
        (helper/"fixture-config.lua").write_text("return "+runner.lua(fixture),encoding="utf-8")
        identity=runner.source_hash({"main":main_mod,"helper":helper})[0];fixture["input_hash"]=identity
        (helper/"fixture-config.lua").write_text("return "+runner.lua(fixture),encoding="utf-8")
        frozen,inputs=runner.source_hash({"main":main_mod,"helper":helper});write(evidence/"ui-inputs.json",{"identity":identity,"frozen":frozen,"files":inputs})
        seed=Path(record["scratch"])/"ui-seed.zip";selection=runner.phase_inputs(record,identity)[1]
        created=runner.run_process([record["engine"],"--config",runner.native_path(record["config"]),"--mod-directory",runner.native_path(record["mods"]),
            "--disable-audio","--create",seed,"--map-gen-seed","741926"],evidence/"create.log",600)
        assert created["exit_code"]==0 and not created["fatal"] and not created["timed_out"]
        runner.verify_engine_log(record,created["log"]);runner.validate_selection(record,selection,fixture,created,evidence,"ui-seed")
        driver=ROOT/"scripts/qc/factorio-2.1/native_client.py"
        if args.interactive:
            # A retained private derivative changes startup visibility and its
            # input-mode receipt. All
            # mouse/keyboard input comes through the Computer Use skill, and the
            # fixture records native events rather than calling GUI handlers.
            source=driver.read_text(encoding="utf-8")
            assert source.count("startup.wShowWindow = 0")==1
            assert source.count("audio=False, manual_input=False")==1
            driver=evidence/"visible-client.py"
            source=source.replace("startup.wShowWindow = 0","startup.wShowWindow = 1").replace("audio=False, manual_input=False","audio=False, manual_input=True")
            driver.write_text("import sys\nsys.path.insert(0,"+repr(str(ROOT/"scripts/qc/factorio-2.1"))+")\n"+source,encoding="utf-8")
        with (evidence/"client-driver.log").open("w",encoding="utf-8") as log:
            # Match the native suite's graphical launch environment. Without the
            # app identifiers a Steam build may restart outside the driver's ownership.
            environment=os.environ.copy();environment.update(SteamAppId="427520",SteamGameId="427520")
            subprocess.run([sys.executable,"-B",str(driver),"--run",str(evidence),"--engine",record["engine"],
                "--save",str(seed),"--marker","geothermal-ui.json","--phase","geothermal-ui","--timeout","1800" if args.interactive else "600","--locale",args.locale,
                "--width",str(args.width),"--height",str(args.height),"--ui-scale",str(args.scale)],stdout=log,stderr=subprocess.STDOUT,check=True,env=environment)
        receipt=runner.read_json(evidence/"geothermal-ui.receipt.json")
        assert receipt["input_hash"]==identity and receipt["actual_locale"]==args.locale and abs(receipt["actual_scale"]-args.scale)<0.02
        assert receipt["resolution"]=={"width":args.width,"height":args.height},"Native Lua display differs from requested matrix row"
        assert any(row["width"]==args.width and row["height"]==args.height for row in receipt["native_window_geometry"]),"Native client bounds differ from requested matrix row"
        assert len(receipt["images"])==(1 if args.interactive or args.hazard_overview else 3 if args.launcher else 4 if args.baseline else 8 if args.handoff else 12 if args.abc else 24 if args.world else 22)
        assert runner.source_hash({"main":main_mod,"helper":helper})[0]==frozen
        assert not runner.source_inputs.changes(before,runner.source_inputs.snapshot(ROOT))
        runner.managed("validate",{"run_id":record["run_id"]})
        result.update(passed=True,display={"width":args.width,"height":args.height,"scale":args.scale,"locale":args.locale},manual_input=args.interactive)
        result["translation_passed"]=receipt.get("translation_passed")
        if args.interactive: result["native_input"]=receipt["input"]
    except Exception as error:
        result["error"]=str(error) or type(error).__name__
    finally:
        retained=ROOT/"output/geothermal-ui/captures"/record["run_id"]
        result["captures"]=[]
        image_root=evidence/"geothermal-ui.images/geothermal-ui"
        if not image_root.exists(): image_root=Path(record["scratch"])/"client/script-output/geothermal-ui"
        for source in sorted(image_root.glob("*.png")):
            retained.mkdir(parents=True,exist_ok=True);target=retained/source.name;shutil.copy2(source,target)
            result["captures"].append({"path":str(target),"sha256":hashlib.sha256(target.read_bytes()).hexdigest()})
        write(evidence/"ui-result.json",result)
        runner.managed("finish",{"run_id":record["run_id"],"overall_status":"ok" if result["passed"] else "failed","result":result})
        print(json.dumps(result))
    if not result["passed"]: raise SystemExit(1)

if __name__=="__main__": main()
