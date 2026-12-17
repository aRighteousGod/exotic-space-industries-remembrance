"""Managed geothermal acceptance with two local clients and a native server reload.

GUI actions are programmatic on two connected players. The server and clients
must emit identical reports. Only processes started by this driver are stopped.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
import zipfile

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
import runner


def write_json(path, value):
    Path(path).write_text(json.dumps(value, indent=2), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=34441)
    parser.add_argument("--engine", type=Path, help="Exact 2.1.24 standalone executable for distinct local identities")
    parser.add_argument("--plan", action="store_true")
    parser.add_argument("--purge-only", action="store_true", help="Native cannon, overlapping ground treatment and persistence")
    parser.add_argument("--draft-bundle", type=Path, help="Reviewed staged turret catalogue for the purge-only fixture")
    args = parser.parse_args()
    assert args.purge_only == bool(args.draft_bundle), "Purge mode requires one explicit draft bundle"
    if args.plan:
        print(json.dumps({"engine": "2.1.24", "quality": "enabled", "clients": 2,
            "phases": ["first-client", "checkpoint", "rejoined", "complete"],
            "scope": "Private loopback, native cannon debits, overlapping sterilization, late join and save/reload"
                if args.purge_only else "Private loopback, late join, simultaneous GUI, force merge, native save/load, rescue and resumed drilling"}))
        return

    source_before = runner.source_inputs.snapshot(ROOT)
    record = runner.managed("stage", {
        "quality": "enabled", "base_only": False, "test_dependencies": [],
        "scenario": "geothermal-multiplayer", "engine": str(args.engine.resolve()) if args.engine else None,
        "reproduction": subprocess.list2cmdline(["python", *sys.argv]),
    })
    evidence = Path(record["evidence"])
    write_data = Path(record["write_data"])
    helper = Path(record["mutable"]["esir-qc-native-tests"])
    main_mod = Path(record["mutable"]["exotic-space-industries-remembrance"])
    children = []
    streams = []
    reports = []
    result = {"passed": False, "run_id": record["run_id"], "engine": "2.1.24",
        "planned_clients": 2, "actions": "native cannon and ground treatment" if args.purge_only else "programmatic native GUI on connected players"}
    media = []
    identity = None
    started = time.time()
    environment = os.environ.copy()
    environment.update(SteamAppId="427520", SteamGameId="427520")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags = subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0

    def spawn(arguments, label):
        log_path = evidence / (label + ".log")
        stream = log_path.open("w", encoding="utf-8")
        process = subprocess.Popen([record["engine"], *map(str, arguments)],
            stdout=stream, stderr=subprocess.STDOUT, env=environment,
            startupinfo=startup, creationflags=subprocess.CREATE_NO_WINDOW)
        children.append({"process": process, "log": log_path})
        streams.append(stream)
        return process

    def stop(process):
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=15)
        children[:] = [child for child in children if child["process"] is not process]

    def wait_for(predicate, description, timeout=300):
        deadline = time.time() + timeout
        while time.time() < deadline:
            for child in children:
                text = child["log"].read_text(encoding="utf-8", errors="replace")
                fatal = any(marker in text.lower() for marker in runner.FATAL_MARKERS)
                refused = "UserWithThatNameAlreadyInGame" in text or "Connection refused" in text
                if fatal or refused or "desynchronization" in text.lower() or "Desync" in text:
                    raise RuntimeError(f"{description}: native failure\n{text[-3000:]}")
                if child["process"].poll() is not None:
                    raise RuntimeError(f"{description}: owned process exited\n{text[-1800:]}")
            value = predicate()
            if value:
                return value
            time.sleep(0.25)
        raise TimeoutError(description)

    def matching_reports(label, roots):
        paths = [root / "script-output/geothermal-multiplayer" / (label + ".json") for root in roots]
        try:
            if not all(path.is_file() and path.stat().st_mtime >= started for path in paths):
                return False
            values = [json.loads(path.read_text(encoding="utf-8")) for path in paths]
        except (OSError,json.JSONDecodeError):
            return False
        assert all(value == values[0] for value in values), "Server/client reports disagree"
        value = values[0]
        assert value["passed"] and value["engine"] == "2.1.24"
        assert value["run_id"] == record["run_id"] and value["input_hash"] == identity
        assert all(check["passed"] for check in value["checks"])
        shutil.copy2(paths[0], evidence / (label + ".json"))
        reports.append({"label": label, "tick": value["tick"], "connected": value["connected"],
            "checks": len(value["checks"]), "matching_peers": len(roots) - 1})
        return value

    def verify_media():
        for path, expected in media:
            assert path.is_file() and hashlib.sha256(path.read_bytes()).hexdigest() == expected, "Staged purge media changed"

    try:
        (write_data / "saves").mkdir(exist_ok=True)
        selected = {row["name"]: row["enabled"] for row in
                    runner.read_json(Path(record["mods"]) / "mod-list.json")["mods"]}
        info = runner.read_json(helper / "info.json")
        info["dependencies"] = ["base = 2.1.24"] + ["? " + name for name, enabled in
            sorted(selected.items()) if enabled and name not in ("base", info["name"])]
        write_json(helper / "info.json", info)
        runtime = Path(__file__).with_name("purge-multiplayer.lua") if args.purge_only else Path(__file__).with_suffix(".lua")
        shutil.copy2(runtime, main_mod / "scripts/control/qc-geothermal-multiplayer.lua")
        catalogue_sha = None
        if args.purge_only:
            catalogue_path = args.draft_bundle / "native-catalogue.json"
            catalogue = runner.read_json(catalogue_path)
            catalogue_sha = hashlib.sha256(catalogue_path.read_bytes()).hexdigest()
            for entry in [*catalogue['implementation'], *catalogue.get('sources', [])]:
                assert hashlib.sha256((ROOT / entry['path']).read_bytes()).hexdigest() == entry['sha256'], "Purge source changed after export"
            for entry in catalogue['files']:
                source = ROOT / entry['source']
                assert hashlib.sha256(source.read_bytes()).hexdigest() == entry['sha256']
                target = (helper / 'graphics' / entry['target']).resolve()
                assert target.is_relative_to((helper / 'graphics').resolve())
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, target)
                media.append((target, entry['sha256']))
            registrar = 'require("__exotic-space-industries-remembrance__/prototypes/geothermal-purge")'
            (helper / 'data-final-fixes.lua').write_text(
                'local model=' + registrar + '\nmodel.apply(data.raw["fluid-turret"]["ei-geothermal-purge-turret"],'
                + runner.lua(catalogue['purge']) + ',"__esir-qc-native-tests__/graphics/")\n'
                + 'model.apply_stream(data.raw.stream["ei-geothermal-sterilant-stream"],'
                + runner.lua(catalogue['purge']['foam']) + ',"__esir-qc-native-tests__/graphics/")\n'
                + 'data.raw.stream["ei-geothermal-sterilant-stream-visual"].created_effect={type="direct",action_delivery={type="instant",target_effects={{type="script",effect_id="esir-qc-purge-mp-visual"}}}}\n', encoding='utf8')
            shutil.copy2(catalogue_path, evidence / 'purge-native-catalogue.json')
            result['catalogue_sha256'] = catalogue_sha
        with (main_mod / "control.lua").open("a", encoding="utf-8") as file:
            file.write('\nrequire("scripts/control/qc-geothermal-multiplayer")\n')
        (helper / "control.lua").write_text('''local config=require("fixture-config")
script.on_init(function()
    local defaults={startup={},["runtime-global"]={},["runtime-per-user"]={}}
    for name,prototype in pairs(prototypes.mod_setting) do
        defaults[prototype.setting_type][name]=prototype.default_value
    end
    helpers.write_file("native-setting-defaults.json",helpers.table_to_json{
        run_id=config.run_id,suite=config.suite,profile=config.profile,phase=config.phase,
        input_hash=config.input_hash,engine_version=script.active_mods.base,defaults=defaults},false)
    if remote.interfaces.freeplay then
        remote.call("freeplay","set_skip_intro",true)
        remote.call("freeplay","set_disable_crashsite",true)
    end
end)
script.on_event(defines.events.on_tick,function(event)
    remote.call("esir-geothermal-multiplayer","step",event.tick)
end)
''' + ('''
script.on_event(defines.events.on_script_trigger_effect,function(event)
    remote.call("esir-geothermal-multiplayer","observe",event)
end)
''' if args.purge_only else ''), encoding="utf-8")
        fixture = {"run_id": record["run_id"], "expected_mods": selected, "input_hash": "pending",
            "suite": "geothermal-multiplayer", "profile": "quality-enabled",
            "phase": "candidate", "engine_version": "2.1.24", "purge_only": args.purge_only,
            "catalogue_sha256": catalogue_sha}
        (helper / "fixture-config.lua").write_text("return " + runner.lua(fixture) + "\n", encoding="utf-8")
        identity = runner.source_hash({"main": main_mod, "helper": helper})[0]
        fixture["input_hash"] = identity
        (helper / "fixture-config.lua").write_text("return " + runner.lua(fixture) + "\n", encoding="utf-8")
        frozen, inputs = runner.source_hash({"main": main_mod, "helper": helper})
        write_json(evidence / "inputs.json", {"identity": identity, "frozen": frozen,
            "files": inputs, "selection": selected, "source_fingerprint": source_before})

        settings_path = evidence / "server-settings.json"
        write_json(settings_path, {"name": "Private ESIR geothermal QC", "description": "Local two-client fixture",
            "visibility": {"public": False, "lan": False}, "require_user_verification": False,
            "auto_pause": True, "autosave_interval": 0})
        common = ["--mod-directory", runner.native_path(record["mods"]),
            "--disable-audio", "--disable-migration-window"]
        server_arguments = ["--config", runner.native_path(record["config"]), *common,
            "--server-settings", runner.native_path(settings_path), "--bind", "127.0.0.1", "--port", str(args.port)]
        peer_roots, peer_configs = [], []
        for number in (1, 2):
            directory = write_data / f"peer-{number}"
            directory.mkdir()
            peer_roots.append(directory)
            write_json(directory / "player-data.json", {"service-username": f"ESIR.Geothermal.QC.{number}"})
            data_path = Path(record["engine"]).parents[2] / "data"
            config_path = directory / "config.ini"
            config_path.write_text(f"[path]\nread-data={data_path.as_posix()}\nwrite-data={directory.as_posix()}\n"
                "[general]\ncheck-updates=false\nlocale=en\n[graphics]\nfull-screen=false\n"
                "max-sprite-loading-threads=2\nvideo-memory-usage=low\ncache-sprite-atlas=false\n"
                "halt-rendering-when-minimized=false\n", encoding="utf-8")
            peer_configs.append(config_path)

        def captures_finished(expected):
            from PIL import Image
            for peer, label in expected:
                path = peer_roots[peer - 1] / 'script-output/geothermal-multiplayer' / f'{label}-peer-{peer}.png'
                if not path.is_file() or path.stat().st_mtime < started:
                    return False
                try:
                    with Image.open(path) as capture:
                        capture.load()
                        if capture.size != (800, 600):
                            return False
                except (OSError, ValueError):
                    return False
            return True

        def connect(number, phase):
            return spawn(["--config", runner.native_path(peer_configs[number]), *common,
                "--window-size", "800x600", "--mp-connect", f"127.0.0.1:{args.port}"],
                f"{phase}-peer-{number + 1}")

        seed = Path(record["scratch"]) / "geothermal-mp-seed.zip"
        selection_before = runner.phase_inputs(record, identity)[1]
        created = runner.run_process([record["engine"], "--config", runner.native_path(record["config"]),
            *common, "--create", seed, "--map-gen-seed", "741926"], evidence / "create.log", 600)
        assert created["exit_code"] == 0 and not created["fatal"] and not created["timed_out"], "Native seed creation failed"
        runner.verify_engine_log(record, created["log"])
        runner.validate_selection(record, selection_before, fixture, created, evidence, "seed")
        selection_hash = runner.phase_inputs(record, identity)[0]
        server = spawn([*server_arguments, "--start-server", runner.native_path(seed)], "initial-server")
        wait_for(lambda: "Hosting game at" in (evidence / "initial-server.log").read_text(errors="replace"), "initial server startup")
        peer_one = connect(0, "initial")
        wait_for(lambda: matching_reports("first-client", [write_data, peer_roots[0]]), "first connected client")
        peer_two = connect(1, "initial")
        checkpoint_report = wait_for(lambda: matching_reports("checkpoint", [write_data, *peer_roots]), "two-client checkpoint", 420)
        checkpoint = write_data / "saves/geothermal-mp-checkpoint.zip"

        def saved():
            if not checkpoint.is_file() or checkpoint.stat().st_mtime < started:
                return False
            try:
                with zipfile.ZipFile(checkpoint) as archive:
                    complete = archive.testzip() is None
                return complete and "Saving finished" in (evidence / "initial-server.log").read_text(errors="replace")
            except (OSError, zipfile.BadZipFile):
                return False

        wait_for(saved, "native checkpoint publication", 60)
        if args.purge_only:
            # A report/save can finish before a client's queued PNG is written.
            # Preserve that consumer before terminating the initial processes.
            wait_for(lambda: captures_finished([(1, 'first-client'), (1, 'checkpoint'), (2, 'checkpoint')]),
                "initial purge screenshots before reload", 60)
        for child in children:
            runner.verify_engine_log(record, child["log"])
        stop(peer_one)
        stop(peer_two)
        stop(server)
        result["checkpoint_sha256"] = hashlib.sha256(checkpoint.read_bytes()).hexdigest()
        verify_media()
        assert runner.source_hash({"main": main_mod, "helper": helper})[0] == frozen
        assert runner.phase_inputs(record, identity)[0] == selection_hash, "Native mod/settings selection changed"
        server = spawn([*server_arguments, "--start-server", runner.native_path(checkpoint)], "reload-server")
        wait_for(lambda: "Hosting game at" in (evidence / "reload-server.log").read_text(errors="replace"), "reloaded server startup")
        peer_one = connect(0, "reload")
        peer_two = connect(1, "reload")
        rejoined_report = wait_for(lambda: matching_reports("rejoined", [write_data, *peer_roots]), "both clients rejoined", 420)
        if args.purge_only:
            assert rejoined_report['snapshot']['controller_restored'], "Active controller custody was not restored"
            assert all(after>before for before,after in zip(checkpoint_report['snapshot']['visual'],
                rejoined_report['snapshot']['visual'])), "Visual delivery did not resume after reload"
        wait_for(lambda: matching_reports("complete", [write_data, *peer_roots]), "resumed drilling and rescue", 180)
        if args.purge_only:
            expected_captures = [(1, 'first-client')] + [(peer, label)
                for label in ('checkpoint', 'rejoined', 'renewal-firing', 'complete') for peer in (1, 2)]
            wait_for(lambda: captures_finished(expected_captures), "both clients completed purge screenshots", 60)
        for child in children:
            runner.verify_engine_log(record, child["log"])
        assert runner.source_hash({"main": main_mod, "helper": helper})[0] == frozen
        changes = runner.source_inputs.changes(source_before, runner.source_inputs.snapshot(ROOT))
        assert not changes, f"Gameplay source changed during multiplayer: {changes}"
        assert runner.phase_inputs(record, identity)[0] == selection_hash, "Native mod/settings selection changed"
        runner.managed("validate", {"run_id": record["run_id"]})
        verify_media()
        result["passed"] = True
    except Exception as error:
        result["error"] = str(error)
    finally:
        cleanup_errors=[]
        for child in list(children):
            try:
                stop(child["process"])
            except Exception as error:
                cleanup_errors.append({'operation':'stop child','pid':child['process'].pid,'error':str(error)})
        for stream in streams:
            try:
                stream.close()
            except OSError as error:
                cleanup_errors.append({'operation':'close log','error':str(error)})
        if args.purge_only:
            failure_path = write_data / 'script-output/geothermal-multiplayer/failure.json'
            if failure_path.is_file() and failure_path.stat().st_mtime >= started:
                try:
                    failure = json.loads(failure_path.read_text(encoding='utf-8'))
                    assert failure['run_id'] == record['run_id'] and failure['input_hash'] == identity
                    shutil.copy2(failure_path, evidence / 'fixture-failure.json')
                    result.update(passed=False,fixture_failure=failure)
                except (OSError,ValueError,KeyError,AssertionError) as error:
                    cleanup_errors.append({'operation':'retain fixture failure','error':str(error)})
            captures = []
            retained = ROOT / 'output/meshy/geothermal/multiplayer-review' / record['run_id']
            for number in (1, 2):
                for source in sorted((write_data / f'peer-{number}/script-output/geothermal-multiplayer').glob('*.png')):
                    target = retained / f'peer-{number}' / source.name
                    try:
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(source, target)
                        captures.append({'peer': number, 'path': str(target),
                            'sha256': hashlib.sha256(target.read_bytes()).hexdigest()})
                    except OSError as error:
                        cleanup_errors.append({'operation':'retain capture','source':str(source),'error':str(error)})
            result['retained_captures'] = captures
        if cleanup_errors:
            result.update(passed=False,cleanup_errors=cleanup_errors)
        result.update(reports=reports, verified_connected_clients=max((report['connected'] for report in reports),default=0),
            elapsed_seconds=time.time() - started)
        write_json(evidence / "multiplayer-result.json", result)
        status = "ok" if result["passed"] else "failed"
        runner.managed("finish", {"run_id": record["run_id"], "overall_status": status, "result": result})
        print(json.dumps(result))
    if not result["passed"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
