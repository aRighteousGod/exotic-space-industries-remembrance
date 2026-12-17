"""Open an isolated graph review; write review-approved.json only after inspecting the graph.

The owned client is hidden at launch. Computer Use may activate it for review.
The managed run closes after approval or timeout, retaining the last native image.
"""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
from adapters import read, write
from runner import managed, native_path, source_hash, write_json


def main():
    record = managed("stage", {"engine":None, "quality":"enabled", "base_only":False,
        "scenario":"fluid-rupture-pollution/graph-review", "scratch_estimate_bytes":8*1024**3,
        "reproduction":"python -B scripts/qc/fluid-rupture-pollution/review.py"})
    evidence = Path(record["evidence"])
    output = Path(record["write_data"]) / "script-output/fluid-rupture-pollution"
    helper = Path(record["mutable"]["esir-qc-native-tests"])
    gameplay = Path(record["mutable"]["exotic-space-industries-remembrance"])
    process = None
    result = {"overall_status":"failed", "evidence_kind":"rendered-native-gui"}
    try:
        info = json.loads(read(helper / "info.json"))
        mods = json.loads(read(Path(record["mods"]) / "mod-list.json"))["mods"]
        info["dependencies"] = ["base = 2.1.24"] + ["? "+m["name"] for m in mods if m["enabled"] and m["name"] not in ("base",info["name"])]
        write_json(helper / "info.json", info)
        source = ROOT / "scripts/qc/fluid-rupture-pollution"
        write(helper / "control.lua", read(source / "review.lua"))
        write(helper / "data-final-fixes.lua", read(source / "data.lua"))
        digest, files = source_hash({"main":gameplay,"helper":helper})
        write_json(evidence / "review-inputs.json", {"sha256":digest,"files":files})
        config = Path(record["config"])
        with config.open("a", encoding="utf-8") as stream:
            stream.write("\n[general]\nlocale=en\n[interface]\nui-scale-mode=manual-pixels\ncustom-ui-scale=1\n")
        command = [record["engine"], "--config", native_path(config), "--mod-directory", native_path(record["mods"]),
            "--disable-audio", "--disable-migration-window", "--graphics-quality", "medium", "--window-size", "1600x1000",
            "--load-scenario", "esir-qc-native-tests/native"]
        startup = subprocess.STARTUPINFO()
        startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow = 0
        with (evidence / "review.log").open("w", encoding="utf-8") as log:
            environment = dict(os.environ, SteamAppId="427520", SteamGameId="427520")
            process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, startupinfo=startup, env=environment)
            approval = evidence / "review-approved.json"
            print(json.dumps({"run_id":record["run_id"],"pid":process.pid,"output":str(output),"approval":str(approval)}), flush=True)
            deadline = time.monotonic()+600
            while process.poll() is None and time.monotonic() < deadline and not approval.exists():
                time.sleep(1)
            assert approval.exists(), "Graphical review did not complete before client exit/timeout"
            result.update(json.loads(approval.read_text(encoding="utf-8")))
            result["native"] = json.loads((output / "ready.json").read_text(encoding="utf-8"))
            assert result["native"]["passed"] and (output / "graph.png").is_file()
            assert source_hash({"main":gameplay,"helper":helper})[0] == digest
            result["overall_status"] = "ok"
    except Exception as error:
        result["error"] = str(error)
        raise
    finally:
        if process and process.poll() is None:
            process.terminate()
            process.wait(timeout=30)
        if output.exists():
            shutil.copytree(output, evidence / "rendered", dirs_exist_ok=True)
        write_json(evidence / "review-result.json", result)
        closed = managed("finish", {"run_id":record["run_id"],"overall_status":result["overall_status"],"result":result})
        print(json.dumps({"run_id":record["run_id"],"result":result,"cleanup":closed.get("cleanup_status")}), flush=True)


if __name__ == "__main__":
    main()
