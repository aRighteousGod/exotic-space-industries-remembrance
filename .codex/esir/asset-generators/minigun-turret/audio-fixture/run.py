"""Stage, validate and open a pinned private ESIR audio comparison fixture."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import configparser
import socket

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
sys.path.insert(0, str(HERE.parent))
import runner
import build_audio_v2

CASES = json.loads((HERE / "cases.json").read_text(encoding="utf-8"))
NATIVE_CASES = [{"choice": i, "count": count} for count in CASES["counts"]
                for i in range(1, len(CASES["variants"]) + 1)]
NATIVE_CASES += [{"choice": i, "count": count, "transitions": True} for count in CASES["counts"]
                 for i, spec in enumerate(CASES["variants"], 1) if spec.get("transitions")]
NATIVE_TICKS = sum(sum(p["ticks"] for p in CASES["transitions"]) if case.get("transitions")
                   else CASES["fire_ticks"] + CASES["quiet_ticks"] for case in NATIVE_CASES)


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def pin(record):
    command = (". ./scripts/esir-housekeeping.ps1; Set-EsirArtifactRunState -RepoRoot $PWD.Path "
               "-RunId " + record["run_id"] + " -Action pin -Reason 'Interactive minigun audio comparison retained for audition' | Out-Null")
    subprocess.run(["powershell", "-NoProfile", "-Command", command], cwd=ROOT, check=True, capture_output=True)


def stage():
    profile = runner.read_json(ROOT / ".codex/esir/factorio-development.json")
    record = runner.managed("stage", {"quality": "enabled", "base_only": False, "test_dependencies": [],
        "engine": str(ROOT / profile["engine_path"]),
        "scenario": "minigun-audio-review", "reproduction": "python " + str(HERE / "run.py") + " stage"})
    evidence = Path(record["evidence"])
    write(evidence / "audio-context.json", record)
    # Retain this interactive input view before completion can compact it.
    pin(record)
    prepare(record)


def prepare(record, reuse_audio=False):
    evidence = Path(record["evidence"])
    # Optional private dependency installation, kept inside this managed run.
    sys.path.insert(0, str(evidence / "python"))
    helper = Path(record["mutable"]["esir-qc-native-tests"])
    audio = helper / "audio"
    masters = evidence / "audio"
    if reuse_audio:
        assert record.get("audio_hashes"), "Existing audio identity is required"
        for name, digest in record["audio_hashes"].items():
            assert hashlib.sha256((audio / name).read_bytes()).hexdigest() == digest, name
    else:
        build_audio_v2.build(masters)
        audio.mkdir(exist_ok=True)
        for source in masters.glob("reimagined-*.ogg"):
            shutil.copy2(source, audio / source.name)
        previous = ROOT / "output/minigun-audio-review-20261111/original-remaster.ogg"
        assert previous.is_file(), "Remaster draft from this conversation is required"
        shutil.copy2(previous, audio / "remaster.ogg")
    for filename in ("control.lua", "data-final-fixes.lua"):
        shutil.copy2(HERE / filename, helper / filename)
    selected = runner.read_json(Path(record["mods"]) / "mod-list.json")["mods"]
    info = runner.read_json(helper / "info.json")
    info["dependencies"] = ["base = 2.1.24"] + ["? " + row["name"] for row in selected if row["enabled"] and row["name"] not in ("base", info["name"])]
    write(helper / "info.json", info)
    digest, files = runner.source_hash({"main": record["mutable"]["exotic-space-industries-remembrance"], "helper": helper})
    audio_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in audio.iterdir() if p.is_file()}
    generator_hashes = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in
                        [HERE.parent / "build_audio_v2.py", HERE / "cases.json"]}
    digest = hashlib.sha256((digest + json.dumps([audio_hashes, generator_hashes, CASES], sort_keys=True)).encode()).hexdigest()
    (helper / "audio-config.lua").write_text("return " + runner.lua({"run_id": record["run_id"], "input_hash": digest,
        "cases": CASES, "native_cases": NATIVE_CASES}) + "\n", encoding="utf-8")
    record["input_hash"] = digest
    record["audio"] = str(audio)
    record["save"] = str(Path(record["scratch"]) / "audio-review.zip")
    record["source_manifest"] = files
    record["audio_hashes"] = audio_hashes
    record["generator_hashes"] = generator_hashes
    record["cases"] = CASES
    record["native_cases"] = NATIVE_CASES
    record["native_ticks"] = NATIVE_TICKS
    ini = configparser.ConfigParser(strict=False)
    ini.read(record["config"], encoding="utf-8-sig")
    ini["path"] = {"read-data": (Path(record["engine"]).parents[2] / "data").as_posix(),
                   "write-data": Path(record["write_data"]).as_posix()}
    ini["sound"] = {"music-volume": "0", "world-ambient-volume": "0", "environment-sounds-volume": "0",
                    "master-volume": "0.65", "weapons-volume": "0.8", "game-effects-volume": "1"}
    with Path(record["config"]).open("w", encoding="utf-8") as file:
        ini.write(file, space_around_delimiters=False)
    write(evidence / "audio-context.json", record)
    for command in ("test", "launch", "close"):
        # Exact reviewed paths, no shell-built executable command string.
        path = evidence / (command + ".ps1")
        path.write_text("& python '" + str(HERE / "run.py").replace("'", "''") + "' " + command +
                        " --context '" + str(evidence / "audio-context.json").replace("'", "''") + "'\n", encoding="utf-8")
    print(json.dumps({"context": str(evidence / "audio-context.json"), "run_id": record["run_id"], "audio": str(audio)}), flush=True)


def audit_prototypes(record):
    audit = runner.read_json(Path(record["write_data"]) / "script-output/audio-review-prototypes.json")
    original = audit["original"]
    for name in ("remaster", "reimagined"):
        candidate = json.loads(json.dumps(audit[name]))
        assert "cyclic_sound" not in candidate, "Restored fixture must use per-shot audio"
        if name == "reimagined":
            assert all(v["volume"] == .56 for v in candidate["sound"]["variations"])
            assert candidate["sound"]["aggregation"] == {
                "max_count": 6, "priority": "newest", "remove": True,
                "count_already_playing": True, "progress_threshold": 1}
            candidate["sound"]["aggregation"] = original["sound"]["aggregation"]
        candidate["sound"]["variations"] = original["sound"]["variations"]
        assert candidate == original, name + " changed an attack setting outside the selected sound profile"
        assert audit["presentation"][name]["inherited"], name + " changed inherited presentation"
    assert len(audit["reimagined"]["sound"]["variations"]) == 4
    assert audit["original"]["cooldown"] == .25
    assert audit["vanilla"]["cooldown"] == 6
    return {"attack_fields_outside_selected_sound_profile_match": True, "presentation_inherited": True,
            "cyclic_variants": 0, "reimagined_variations": 4,
            "reimagined_volume": .56, "reimagined_max_count": 6, "reimagined_priority": "newest", "reimagined_remove": True,
            "minigun_cooldown": .25, "vanilla_cooldown": 6}


def test(record):
    evidence = Path(record["evidence"])
    common = [record["engine"], "--config", runner.native_path(record["config"]),
              "--mod-directory", runner.native_path(record["mods"]), "--disable-audio", "--disable-migration-window"]
    report_path = Path(record["write_data"]) / "script-output/audio-review-native.json"
    if report_path.exists():
        report_path.unlink()  # Task-owned completion marker must be fresh.
    result = runner.run_process([*common, "--test-scenario", "esir-qc-native-tests/native", "--test-arg", "audio-review",
                                 "--test-ticks", str(NATIVE_TICKS + 120)], evidence / "audio-native.log", 600)
    write(evidence / "audio-process.json", result)
    assert not result["timed_out"] and not result["fatal"] and result["exit_code"] == 0, result
    runner.verify_engine_log(record, result["log"])
    assert report_path.is_file() and report_path.stat().st_mtime >= result["started"], "No fresh completion report"
    report = runner.read_json(report_path)
    expected = sum(len(CASES["transitions"]) if c.get("transitions") else 2 for c in NATIVE_CASES)
    assert report["complete"] and report["passed"] and len(report["results"]) == expected, report
    assert report["run_id"] == record["run_id"] and report["input_hash"] == record["input_hash"]
    assert report["engine_version"] == record["engine_version"]
    report["prototype_checks"] = audit_prototypes(record)
    steady = {(row["variant"], row["count"]): row["steady_shots"] for row in report["results"]
              if row["phase"] == "Steady fire"}
    for count in CASES["counts"]:
        baseline = steady[("ei-gatling-turret", count)]
        assert baseline > 0
        for spec in CASES["variants"][2:]:
            assert steady[(spec["name"], count)] == baseline, (spec, count, steady)
    report["cadence_matches_original_at_each_count"] = True
    created = runner.run_process([*common, "--create", record["save"]], evidence / "audio-create.log", 360)
    assert not created["timed_out"] and not created["fatal"] and created["exit_code"] == 0, created
    assert Path(record["save"]).is_file()
    checkpoint = Path(record["write_data"]) / "saves/audio-review-checkpoint.zip"
    server_settings = evidence / "audio-server-settings.json"
    write(server_settings, {"name": "Private audio checkpoint", "description": "Managed audio fixture",
        "visibility": {"public": False, "lan": False},
        "require_user_verification": False, "auto_pause": False, "autosave_interval": 0})
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as port_probe:
        port_probe.bind(("127.0.0.1", 0))
        port = port_probe.getsockname()[1]
    producer = runner.run_process([*common, "--start-server", record["save"],
        "--server-settings", str(server_settings), "--bind", "127.0.0.1", "--port", str(port)],
        evidence / "audio-checkpoint.log", 180, checkpoint)
    assert producer["checkpoint_verified"] and not producer["fatal"], producer
    checkpoint_report = Path(record["write_data"]) / "script-output/audio-review-checkpoint.json"
    assert checkpoint_report.stat().st_mtime >= producer["started"]
    checkpoint_data = runner.read_json(checkpoint_report)
    assert checkpoint_data["passed"] and checkpoint_data["input_hash"] == record["input_hash"]
    assert checkpoint_data["run_id"] == record["run_id"]
    report["checkpoint_producer"] = producer
    reload_path = Path(record["write_data"]) / "script-output/audio-review-reload.json"
    reloaded = runner.run_process([*common, "--test-save", runner.native_path(checkpoint),
        "--test-arg", "audio-review-reload", "--test-ticks", "300"], evidence / "audio-reload.log", 360)
    assert not reloaded["timed_out"] and not reloaded["fatal"] and reloaded["exit_code"] == 0, reloaded
    assert reload_path.is_file() and reload_path.stat().st_mtime >= reloaded["started"]
    reload_report = runner.read_json(reload_path)
    assert reload_report["complete"] and reload_report["passed"]
    assert reload_report["run_id"] == record["run_id"] and reload_report["input_hash"] == record["input_hash"]
    assert reload_report["engine_version"] == record["engine_version"]
    report["reload"] = reload_report
    report["checkpoint_sha256"] = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
    write(evidence / "audio-native-verified.json", report)
    runner.managed("validate", {"run_id": record["run_id"]})
    print(json.dumps(report), flush=True)


def launch(record):
    assert Path(record["save"]).is_file(), "Run test before launch"
    evidence = Path(record["evidence"])
    previous = evidence / "audio-client.json"
    if previous.exists():
        pid = runner.read_json(previous)["pid"]
        # Do not start two clients against one writable fixture view.
        check = subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-Process -Id {int(pid)} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName"], capture_output=True, text=True)
        if check.stdout.strip() == "factorio":
            raise RuntimeError("Fixture client is already open: " + str(pid))
    environment = dict(os.environ, SteamAppId="427520", SteamGameId="427520")
    command = [record["engine"], "--config", runner.native_path(record["config"]),
               "--mod-directory", runner.native_path(record["mods"]), "--load-game", runner.native_path(record["save"]),
               "--disable-migration-window", "--window-size", "1440x900", "--graphics-quality", "medium", "--video-memory-usage", "low"]
    with (evidence / "audio-client.log").open("w", encoding="utf-8") as log:
        process = subprocess.Popen(command, cwd=ROOT, env=environment, stdout=log, stderr=subprocess.STDOUT)
    write(previous, {"pid": process.pid, "audio_enabled": True, "command": command})
    print(json.dumps({"pid": process.pid, "context": str(evidence / "audio-context.json"), "audio_enabled": True}))


def close(record):
    client = Path(record["evidence"]) / "audio-client.json"
    if client.exists():
        pid = int(runner.read_json(client)["pid"])
        check = subprocess.run(["powershell", "-NoProfile", "-Command", f"Get-Process -Id {pid} -ErrorAction SilentlyContinue | Select-Object -ExpandProperty ProcessName"], capture_output=True, text=True)
        if check.stdout.strip() == "factorio":
            print(json.dumps({"closeout": "deferred", "reason": "Quit the listening client before closing; its live mod view must remain intact."}))
            return
    verified = runner.read_json(Path(record["evidence"]) / "audio-native-verified.json")
    print(json.dumps(runner.managed("finish", {"run_id": record["run_id"], "overall_status": "ok", "result": {
        "native_firing_verified": verified["passed"], "human_audio_review": "pending", "pinned_for_replay": True}})))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("action", choices=("stage", "prepare", "test", "launch", "close"))
    parser.add_argument("--context", type=Path)
    parser.add_argument("--reuse-audio", action="store_true", help="Prepare updated fixture code without regenerating verified audio")
    args = parser.parse_args()
    assert not args.reuse_audio or args.action == "prepare", "--reuse-audio requires prepare"
    if args.action == "stage":
        stage()
    else:
        assert args.context, "--context is required"
        if args.action == "prepare":
            prepare(runner.read_json(args.context), reuse_audio=args.reuse_audio)
        else:
            globals()[args.action](runner.read_json(args.context))
