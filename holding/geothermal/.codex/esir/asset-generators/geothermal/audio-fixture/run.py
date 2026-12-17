"""Private, audio-enabled native review of existing geothermal sound media."""
import argparse
import configparser
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[4]
sys.path.insert(0,str(ROOT/"scripts/qc/native-tests"))
import runner


def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2)+"\n",encoding="utf-8")


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def inputs(record):
    helper=Path(record["mutable"]["esir-qc-native-tests"])
    _,files=runner.source_hash({"main":record["mutable"]["exotic-space-industries-remembrance"],"helper":helper})
    files.pop("helper/audio-config.lua",None)  # This file carries the aggregate below.
    for name,path in record["sound_paths"].items():
        files["sounds/"+name]=digest(path)
    for name in ("run.py","control.lua","data-final-fixes.lua","scenes.lua","death-checks.lua"):
        files["fixture/"+name]=digest(HERE/name)
    files["client-config"]=digest(record["config"])
    files["effective-selection"]=runner.phase_inputs(record,"geothermal-audio-fixture")[0]
    return hashlib.sha256(json.dumps(files,sort_keys=True).encode()).hexdigest(),files


def verify(record):
    actual,_=inputs(record)
    assert actual==record["input_hash"],"Staged audio inputs changed; stage a new context"
    config=Path(record["mutable"]["esir-qc-native-tests"])/"audio-config.lua"
    assert digest(config)==record["helper_config_sha256"],"Helper identity changed"


def verify_normalized_inputs(record,selection):
    assert runner.phase_inputs(record,"geothermal-audio-fixture")[1]==selection,"Effective selection changed"
    _,files=inputs(record)
    files["client-config"]=record["source_manifest"]["client-config"]
    files["effective-selection"]=record["source_manifest"]["effective-selection"]
    assert files==record["source_manifest"],"Staged source or sound inputs changed"
    helper=Path(record["mutable"]["esir-qc-native-tests"])/"audio-config.lua"
    assert digest(helper)==record["helper_config_sha256"]


def collapse_candidate(path,expected_sha256):
    """Validate before allocating a managed run; retain the exact listening input."""
    assert (path is None)==(expected_sha256 is None),"Candidate path and SHA-256 must be supplied together"
    if path is None:
        return None
    path=Path(path).resolve(strict=True)
    assert path.is_file() and path.suffix.lower()==".ogg","Require a staged Ogg file"
    expected_sha256=expected_sha256.lower()
    assert len(expected_sha256)==64 and all(c in "0123456789abcdef" for c in expected_sha256),"Invalid SHA-256"
    assert digest(path)==expected_sha256,"Collapse candidate hash mismatch"
    assert path.read_bytes().startswith(b"OggS"),"Candidate is not an Ogg stream"
    return {"source":str(path),"sha256":expected_sha256,
        "filename":"__esir-qc-native-tests__/sounds/mantle-collapse.ogg"}


def stage(candidate=None,defer_rumble=False):
    profile=runner.read_json(ROOT/".codex/esir/factorio-development.json")
    record=runner.managed("stage",{"quality":"enabled","base_only":False,"test_dependencies":[],
        "engine":str(ROOT/profile["engine_path"]),"scenario":"geothermal-audio-review",
        "reproduction":"python -B "+str(HERE/"run.py")+" stage"})
    evidence=Path(record["evidence"])
    context=evidence/"audio-context.json"
    write(context,record)
    try:
        subprocess.run(["powershell","-NoProfile","-Command",
            ". ./scripts/esir-housekeeping.ps1; Set-EsirArtifactRunState -RepoRoot $PWD.Path -RunId "+
            record["run_id"]+" -Action pin -Reason 'Native geothermal audio listening inputs' | Out-Null"],
            cwd=ROOT,check=True,capture_output=True)
        helper=Path(record["mutable"]["esir-qc-native-tests"])
        for name in ("control.lua","data-final-fixes.lua","scenes.lua","death-checks.lua"):
            shutil.copy2(HERE/name,helper/name)
        selected=runner.read_json(Path(record["mods"])/"mod-list.json")["mods"]
        record["expected_mods"]={row["name"]:row["enabled"] for row in selected}
        info=runner.read_json(helper/"info.json")
        info["dependencies"]=["base = 2.1.24"]+["? "+row["name"] for row in selected
            if row["enabled"] and row["name"] not in ("base",info["name"])]
        write(helper/"info.json",info)
        packs=[path for path in Path(record["mods"]).iterdir() if (path/"info.json").is_file()
            and runner.read_json(path/"info.json")["name"]=="exotic-space-industries-remembrance-graphics-7"]
        assert len(packs)==1,"Require one resolved Graphics 7 directory"
        record["sound_paths"]={name:str(packs[0]/"sounds/geothermal"/(name+".ogg"))
            for name in ("geological-rumble","mantle-pulse","mantle-collapse")}
        record["defer_rumble"]=bool(defer_rumble)
        record["collapse_candidate"]=candidate
        if candidate:
            target=helper/"sounds/mantle-collapse.ogg"
            target.parent.mkdir(exist_ok=True)
            with target.open("xb") as stream:
                stream.write(Path(candidate["source"]).read_bytes())
            assert digest(target)==candidate["sha256"],"Candidate changed during staging"
        ini=configparser.ConfigParser(strict=False)
        ini.read(record["config"],encoding="utf-8-sig")
        ini["path"]={"read-data":(Path(record["engine"]).parents[2]/"data").as_posix(),
            "write-data":Path(record["write_data"]).as_posix()}
        ini["sound"]={"master-volume":"0.65","environment-sounds-volume":"1","enemies-volume":"1",
            "game-effects-volume":"1","music-volume":"0","world-ambient-volume":"0"}
        with Path(record["config"]).open("w",encoding="utf-8") as stream:
            ini.write(stream,space_around_delimiters=False)
        shutil.copy2(record["config"],evidence/"audio-config-before-test.ini")
        record["input_hash"],record["source_manifest"]=inputs(record)
        record["selection_before"]=runner.phase_inputs(record,"geothermal-audio-fixture")[1]
        record["identity"]={"run_id":record["run_id"],"input_hash":record["input_hash"],
            "suite":"geothermal-audio-review","profile":"quality-enabled","phase":"audio",
            "engine_version":"2.1.24"}
        config=helper/"audio-config.lua"
        config.write_text("return "+runner.lua(dict(record["identity"],expected_mods=record["expected_mods"],
            defer_rumble=record["defer_rumble"],collapse_filename=candidate["filename"] if candidate else None))+"\n",encoding="utf-8")
        record["helper_config_sha256"]=digest(config)
        record["save"]=str(Path(record["scratch"])/"geothermal-audio-review.zip")
        write(context,record)
        print(json.dumps({"run_id":record["run_id"],"context":str(context),"audio_listening":"pending"}),flush=True)
    except Exception as error:
        write(evidence/"audio-stage-error.json",{"error":str(error)})
        runner.managed("finish",{"run_id":record["run_id"],"overall_status":"failed","result":{"error":str(error)}})
        raise


def audit_prototypes(record):
    audit=runner.read_json(Path(record["write_data"])/"script-output/geothermal-audio-prototypes.json")
    candidate=record.get("collapse_candidate")
    collapse_filename=candidate["filename"] if candidate else "__exotic-space-industries-remembrance-graphics-7__/sounds/geothermal/mantle-collapse.ogg"
    assert audit["review"]["defer_rumble"]==record.get("defer_rumble",False)
    assert audit["review"]["collapse_filename"]==collapse_filename
    for name,sound in audit["ambient"].items():
        assert sound["name"]=="ei-geothermal-"+name
        assert sound["filename"]=="__exotic-space-industries-remembrance-graphics-7__/sounds/geothermal/"+name+".ogg"
        assert sound["volume"]==0.45 and sound["category"]=="environment"
        assert sound["audible_distance_modifier"]==0.65
        assert sound["aggregation"]=={"max_count":2,"remove":True,"count_already_playing":True,"priority":"closest"}
    assert set(audit["ambient"])=={"geological-rumble","mantle-pulse"}
    assert set(audit["deaths"])=={"root","node","siphon","brood-loom","furnace","cocoon","blight","scavenger","carrier"}
    for row in audit["deaths"].values():
        assert row["sound"]=={"filename":collapse_filename,
            "volume":0.45,"category":"enemy"},row
    assert audit["factory"]["working_sound"]
    assert all(row["type"]=="item" for row in audit["factory"]["ingredients"])
    assert len(audit["scenes"])==31
    organs={"ei-mantle-bloom-"+name for name in ("root","node","siphon","brood-loom","furnace","cocoon","blight")}
    assert {row["name"] for row in audit["scenes"] if row["name"] in organs and row["minable"] is False}==organs
    assert set(audit["hit_graph"]["roots"])=={"spark-explosion","wall-damaged-explosion","rock-damaged-explosion","enemy-damaged-explosion"}
    assert not audit["hit_graph"]["unresolved"],audit["hit_graph"]["unresolved"]
    for name in ("scavenger","carrier"):
        assert audit["deaths"][name]["body_sound"],"Native unit death layer disappeared"
    groups={}
    for row in audit["scenes"]:
        fields=dict(row["sounds"])
        fields["death_mix"]={"body":fields.get("dying_sound"),"explosion":row.get("death_sound")}
        fields["hit_effect"]=row.get("damaged_trigger_effect")
        for field,value in fields.items():
            if value is None:
                continue
            key=(field,json.dumps(value,sort_keys=True,separators=(",",":")))
            group=groups.setdefault(key,{"field":field,"definition":value,"bodies":[],"listening":"unverified",
                "coverage_kind":"effects-requiring-classification" if field=="hit_effect" else
                    "sound" if field.endswith("_sound") or field in ("attack","cyclic_attack","death_mix") else "metadata"})
            group["bodies"].append(row["name"])
    families={"canonical_bodies":31,"families":list(groups.values()),
        "boundary":"Equivalent final definitions allow representative listening; this audit is not listening acceptance.",
        "representative_native_cases":["ei-geothermal-purge-turret","ei-geothermal-exchanger",
            "ei-geothermal-binary-turbine","ei-mantle-bloom-scavenger","ei-mantle-bloom-carrier"]}
    write(Path(record["evidence"])/"audio-family-coverage.json",families)
    return {"ambient_prototypes":2,"death_routes":9,"canonical_scenes":31,"sound_field_families":len(groups),
        "collapse_candidate":candidate,"interactive_rumble_deferred":record.get("defer_rumble",False),
        "native_unit_death_layers":2,"factory_working_sound":True,
        "audible_voice_count_verified":False}


def test(record):
    verify(record)
    evidence=Path(record["evidence"])
    marker=Path(record["write_data"])/"script-output/geothermal-audio-native.json"
    assert not marker.exists(),"Use a fresh staged context; preserve previous test evidence"
    common=[record["engine"],"--config",runner.native_path(record["config"]),
        "--mod-directory",runner.native_path(record["mods"]),"--disable-audio","--disable-migration-window"]
    result=runner.run_process([*common,"--test-scenario","esir-qc-native-tests/native",
        "--test-arg","geothermal-audio-review","--test-ticks","9520"],evidence/"audio-native.log",600)
    write(evidence/"audio-native-process.json",result)
    assert not result["timed_out"] and not result["fatal"] and result["exit_code"]==0,result
    runner.verify_engine_log(record,result["log"])
    runner.validate_selection(record,record["selection_before"],record["identity"],result,evidence,"audio-test")
    record["selection_after_test"]=runner.phase_inputs(record,"geothermal-audio-fixture")[1]
    verify_normalized_inputs(record,record["selection_after_test"])
    shutil.copy2(record["config"],evidence/"audio-config-after-test.ini")
    assert marker.is_file() and marker.stat().st_mtime>=result["started"]
    report=runner.read_json(marker)
    assert report["complete"] and report["passed"] and len(report["results"])==13,report
    assert report["death_checks"] and all(row["passed"] for row in report["death_checks"]),report["death_checks"]
    assert report["run_id"]==record["run_id"] and report["input_hash"]==record["input_hash"]
    assert report["engine_version"]=="2.1.24"
    enabled={name for name,enabled in record["expected_mods"].items() if enabled}
    assert set(report["active_mods"])-{"core"}==enabled,"Effective active mods changed"
    identity_path=Path(record["write_data"])/"script-output/geothermal-audio-session-identity.json"
    session_identity=runner.read_json(identity_path)
    assert session_identity["run_id"]==record["run_id"] and session_identity["input_hash"]==record["input_hash"]
    assert session_identity["active_mods"]==report["active_mods"]
    report["session_identity"]=session_identity
    write(evidence/"audio-test-identity.json",session_identity)
    for row in report["results"]:
        expected={"0.5":True} if row["case"]==4 else {} if row["case"] in (5,6) or row.get("scene") else {"1":True}
        actual=row["request_gains"]
        assert actual==expected or (not expected and actual==[]),(row,expected)
        if row.get("scene"):
            metrics=row["scene_metrics"]
            if row["scene"]=="ei-geothermal-sterile-barrier":
                assert metrics["repair_events"]>0 and metrics["mined_events"]==1,row
                assert metrics["repair_health_end"]>metrics["repair_health_start"],row
                assert metrics["water_hits"]==1,row
            elif row["scene"].startswith("ei-mantle-bloom-"):
                assert metrics["damage"]>0 and metrics["movement"]>0.1 and metrics["deaths"]==1,row
            else:
                assert metrics["starts"]==2 and metrics["stops"]==1,row
                assert metrics["idle_samples"]>=60 and metrics["idle_product_changes"]==0,row
                assert metrics["idle_generation_peak"]==0 and metrics["idle_shooting_samples"]==0,row
                if row["scene"].endswith("purge-turret"):
                    assert metrics["damage_after_restart"]>0,row
                elif row["scene"].endswith("exchanger"):
                    assert metrics["products"]>0 and metrics["craft_advances_after_restart"]>0,row
                else:
                    assert metrics["generation_peak"]>0 and metrics["generation_after_restart"]>0,row
    report["prototype_audit"]=audit_prototypes(record)
    created=runner.run_process([*common,"--create",record["save"]],evidence/"audio-create.log",360)
    write(evidence/"audio-create-process.json",created)
    assert not created["timed_out"] and not created["fatal"] and created["exit_code"]==0,created
    runner.verify_engine_log(record,created["log"])
    runner.validate_selection(record,record["selection_after_test"],record["identity"],created,evidence,"audio-create")
    verify_normalized_inputs(record,record["selection_after_test"])
    assert identity_path.stat().st_mtime>=created["started"],"No fresh seed identity"
    assert runner.read_json(identity_path)==session_identity,"Seed settings/mods differ from tested fixture"
    assert Path(record["save"]).is_file()
    report["save_sha256"]=digest(record["save"])
    # Native startup may normalize its private ini; retain both versions explicitly.
    record["post_test_config_sha256"]=digest(record["config"])
    shutil.copy2(record["config"],evidence/"audio-config-after-create.ini")
    write(evidence/"audio-context.json",record)
    write(evidence/"audio-native-verified.json",report)
    runner.managed("validate",{"run_id":record["run_id"]})
    print(json.dumps({"passed":True,"cases":12,"audio_listening":"pending"}),flush=True)


def live_client(record):
    path=Path(record["evidence"])/"audio-client.json"
    if not path.exists():
        return False
    prior=runner.read_json(path)
    probe=subprocess.run(["powershell","-NoProfile","-Command",
        "Get-Process -Id "+str(int(prior["pid"]))+" -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName"],
        capture_output=True,text=True)
    return probe.stdout.strip()=="factorio"


def launch(record):
    evidence=Path(record["evidence"])
    verified=runner.read_json(evidence/"audio-native-verified.json")
    assert verified["passed"] and verified["input_hash"]==record["input_hash"]
    assert digest(record["save"])==verified["save_sha256"]
    # Native audio/UI options may change during listening. Exact path/selection
    # custody remains fixed and every full launch/close config is preserved.
    verify_normalized_inputs(record,record["selection_after_test"])
    assert not live_client(record),"This listening client is already open"
    runner.managed("validate",{"run_id":record["run_id"]})
    attempt=len(list(evidence.glob("audio-client-launch-*.json")))+1
    receipt=evidence/("audio-client-launch-"+str(attempt)+".json")
    assert not receipt.exists(),"Listening launch record already exists"
    launch_config=evidence/("audio-client-config-"+str(attempt)+".ini")
    shutil.copy2(record["config"],launch_config)
    config_sha256=digest(launch_config)
    command=[record["engine"],"--config",runner.native_path(record["config"]),"--mod-directory",runner.native_path(record["mods"]),
        "--load-game",runner.native_path(record["save"]),"--disable-migration-window","--window-size","1440x900",
        "--graphics-quality","medium","--video-memory-usage","low"]
    log=evidence/("audio-client-"+str(attempt)+".log")
    launched_utc=time.time();launched_monotonic=time.monotonic()
    transcript=Path(record["write_data"])/"script-output/geothermal-audio-controls.jsonl"
    with transcript.open("a",encoding="utf-8") as stream:
        stream.write(json.dumps({"event":"launch-boundary","attempt":attempt,"run_id":record["run_id"],
            "input_hash":record["input_hash"],"utc_seconds":launched_utc,"config_sha256":config_sha256})+"\n")
    with log.open("x",encoding="utf-8") as stream:
        process=subprocess.Popen(command,cwd=ROOT,env=dict(os.environ,SteamAppId="427520",SteamGameId="427520"),
            stdout=stream,stderr=subprocess.STDOUT)
    client={"pid":process.pid,"command":command,"audio_enabled":True,"log":str(log),"attempt":attempt,
        "launched_utc_seconds":launched_utc,"launched_monotonic_seconds":launched_monotonic,
        "config_sha256":config_sha256}
    write(receipt,client)
    write(evidence/"audio-client.json",client)
    print(json.dumps({"pid":process.pid,"audio_enabled":True,"listening":"pending"}),flush=True)


def close(record):
    assert not live_client(record),"Quit the listening client before closing its managed run"
    verify_normalized_inputs(record,record.get("selection_after_test",record["selection_before"]))
    evidence=Path(record["evidence"])
    shutil.copy2(record["config"],evidence/"audio-config-at-close.ini")
    client=evidence/"audio-client.json"
    if client.exists():
        launch_record=runner.read_json(client)
        write(evidence/"audio-client-close.json",{"closed_utc_seconds":time.time(),
            "last_launch_to_close_seconds":time.monotonic()-launch_record["launched_monotonic_seconds"],
            "duration_is_listening_evidence":False,"config_sha256":digest(record["config"])})
    verified=evidence/"audio-native-verified.json"
    passed=verified.is_file() and runner.read_json(verified)["passed"]
    print(json.dumps(runner.managed("finish",{"run_id":record["run_id"],"overall_status":"ok" if passed else "failed",
        "result":{"native_fixture_verified":bool(passed),"human_listening":"pending","pinned_for_review":True}})))


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action",choices=("stage","test","launch","close"))
    parser.add_argument("--context",type=Path)
    parser.add_argument("--collapse-candidate",type=Path)
    parser.add_argument("--collapse-sha256")
    parser.add_argument("--defer-rumble",action="store_true")
    args=parser.parse_args()
    if args.action=="stage":
        assert args.context is None,"stage creates a new context"
        stage(collapse_candidate(args.collapse_candidate,args.collapse_sha256),args.defer_rumble)
    else:
        assert args.collapse_candidate is None and args.collapse_sha256 is None and not args.defer_rumble,"Review options are fixed at stage"
        assert args.context,"--context is required"
        globals()[args.action](runner.read_json(args.context))
