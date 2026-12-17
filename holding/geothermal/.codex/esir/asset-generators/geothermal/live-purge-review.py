"""Open a managed private live purge inspection; retain its view until the user exits."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(ROOT/"scripts/qc/native-tests"))
import runner

def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--catalogue",type=Path,required=True)
    parser.add_argument("--status",type=Path,required=True)
    args=parser.parse_args()
    catalogue=runner.read_json(args.catalogue)
    foam=catalogue["purge"]["foam"]
    assert len(foam["additional_splashes"])==2 and foam["oriented_splashes"]
    for group,key in (("implementation","path"),("sources","path"),("files","source")):
        for entry in catalogue[group]:
            assert hashlib.sha256((ROOT/entry[key]).read_bytes()).hexdigest()==entry["sha256"],entry[key]
    profile=runner.read_json(ROOT/".codex/esir/factorio-development.json")
    record=runner.managed("stage",{"quality":"enabled","base_only":False,"test_dependencies":[],
        "scratch_estimate_bytes":8192*1024*1024,"engine":str(ROOT/profile["engine_path"]),
        "scenario":"purge-live-inspection","reproduction":subprocess.list2cmdline(["python",*sys.argv])})
    evidence=Path(record["evidence"])
    write(evidence/"live-context.json",record)
    status={"run_id":record["run_id"],"evidence":str(evidence),"state":"preparing"}
    write(args.status,status)
    process=None
    ready=False
    try:
        helper=Path(record["mutable"]["esir-qc-native-tests"])
        selected=runner.read_json(Path(record["mods"])/"mod-list.json")["mods"]
        info=runner.read_json(helper/"info.json")
        info["dependencies"]=["base = 2.1.24"]+["? "+r["name"] for r in selected
            if r["enabled"] and r["name"] not in ("base",info["name"])]
        write(helper/"info.json",info)
        for entry in catalogue["files"]:
            target=(helper/"graphics"/entry["target"]).resolve()
            assert target.is_relative_to((helper/"graphics").resolve())
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copy2(ROOT/entry["source"],target)
        registrar='require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge")'
        data=(registrar+'.apply(data.raw["fluid-turret"]["ei-geothermal-purge-turret"],'+
            runner.lua(catalogue["purge"])+',"__esir-qc-native-tests__/graphics/")\n'+
            registrar+'.apply_stream(data.raw.stream["ei-geothermal-sterilant-stream"],'+
            runner.lua(foam)+',"__esir-qc-native-tests__/graphics/")\n'+'''
local full=data.raw.explosion["ei-geothermal-foam-splash"]
local soft=data.raw.explosion["ei-geothermal-foam-splash-sustained"]
local stream=data.raw.stream["ei-geothermal-sterilant-stream"]
assert(#full.animations==3 and #soft.animations==3 and full.rotate and soft.rotate)
data:extend{{type="mod-data",name="purge-live-audit",data={variants=#full.animations,
    sustained_variants=#soft.animations,oriented=full.rotate and soft.rotate,
    sustained_probability=stream.action[3].action_delivery.target_effects[1].probability or 1,
    sustained_opacity=soft.animations[1].tint.a,spine_shift=stream.spine_animation.shift,
    spine_scale=stream.spine_animation.scale}}}
''')
        (helper/"data-final-fixes.lua").write_text(data,encoding="utf-8")
        shutil.copy2(HERE/"live-purge-review.lua",helper/"control.lua")
        (helper/"purge-live-config.lua").write_text("return "+runner.lua({"run_id":record["run_id"]})+"\n",encoding="utf-8")
        shutil.copy2(args.catalogue,evidence/"purge-native-catalogue.json")
        frozen,files=runner.source_hash({"main":record["mutable"]["exotic-space-industries-remembrance"],"helper":helper})
        write(evidence/"live-inputs.json",{"hash":frozen,"files":files})
        seed=Path(record["scratch"])/"purge-live.zip"
        created=runner.run_process([record["engine"],"--config",runner.native_path(record["config"]),
            "--mod-directory",runner.native_path(record["mods"]),"--disable-audio","--create",str(seed),
            "--map-gen-seed","741926"],evidence/"create.log",600)
        assert created["exit_code"]==0 and not created["fatal"] and not created["timed_out"],created
        runner.verify_engine_log(record,created["log"])
        client=Path(record["scratch"])/"client"
        client.mkdir(exist_ok=True)
        config=evidence/"live-client.ini"
        config.write_text("[path]\nread-data="+(Path(record["engine"]).parents[2]/"data").as_posix()+
            "\nwrite-data="+client.as_posix()+"\n[general]\ncheck-updates=false\nlocale=en\n"+
            "[graphics]\nfull-screen=false\nwindow-size=1440x900\nmax-sprite-loading-threads=2\n"+
            "video-memory-usage=low\ncache-sprite-atlas=false\nhalt-rendering-when-minimized=false\n"+
            "[interface]\nui-scale-mode=manual-pixels\ncustom-ui-scale=1\n",encoding="utf-8")
        command=[record["engine"],"--config",str(config),"--mod-directory",runner.native_path(record["mods"]),
            "--load-game",runner.native_path(seed),"--disable-migration-window","--window-size","1440x900",
            "--graphics-quality","high"]
        startup=subprocess.STARTUPINFO()
        startup.dwFlags|=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=1
        with (evidence/"live-client.log").open("w",encoding="utf-8") as log:
            process=subprocess.Popen(command,cwd=ROOT,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"),
                stdout=log,stderr=subprocess.STDOUT,startupinfo=startup)
        marker=client/"script-output/purge-live-status.json"
        status.update(state="loading",pid=process.pid,marker=str(marker))
        write(args.status,status);write(evidence/"live-launch.json",dict(status,command=command))
        while process.poll() is None:
            if marker.exists() and not ready:
                try:
                    observation=runner.read_json(marker)
                except json.JSONDecodeError:
                    time.sleep(1);continue
                if observation["damage"]>0 and observation["variants"]==3 and observation["sustained_variants"]==3:
                    ready=True;status.update(state="firing",observation=observation)
                    write(args.status,status);write(evidence/"live-ready.json",observation)
            time.sleep(2)
        runner.managed("validate",{"run_id":record["run_id"]})
        result={"passed":ready and process.returncode==0,"scope":"Live user inspection; not promotion acceptance",
            "native_firing_verified":ready,"impact_variants":3,"human_review":"not recorded","client_exit_code":process.returncode}
        runner.managed("finish",{"run_id":record["run_id"],"overall_status":"ok" if result["passed"] else "failed","result":result})
        status.update(state="closed",result=result);write(args.status,status)
    except Exception as exc:
        status.update(state="error",error=str(exc));write(args.status,status)
        if process is None or process.poll() is not None:
            runner.managed("finish",{"run_id":record["run_id"],"overall_status":"failed","result":{"error":str(exc)}})
        raise

if __name__=="__main__":
    main()
