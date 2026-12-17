"""Capture real cargo and repair jobs from the shipping prototypes in a private ESIR run."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
STAGE = ROOT / "output/meshy/steam-bots"
sys.path.insert(0, str(ROOT / "scripts/qc/native-tests"))
from runner import managed, native_path, write_json


def reveal_client(pid):
    import ctypes
    from ctypes import wintypes
    ui = ctypes.WinDLL("user32", use_last_error=True)
    found = []
    callback = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    @callback
    def locate(window, _):
        owner = wintypes.DWORD()
        ui.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            title = ctypes.create_unicode_buffer(256)
            ui.GetWindowTextW(window, title, len(title))
            bounds = wintypes.RECT()
            ui.GetClientRect(window, ctypes.byref(bounds))
            if title.value.startswith("Factorio") and bounds.right >= 640:
                found.append((window, title.value))
        return True
    ui.EnumWindows(locate, 0)
    if not found:
        raise RuntimeError(f"Cannot locate the flight-yard game window for process {pid}")
    window, title = found[0]
    ui.ShowWindow(wintypes.HWND(window), 9)
    ui.SetForegroundWindow(wintypes.HWND(window))
    if not ui.IsWindowVisible(wintypes.HWND(window)):
        raise RuntimeError("Flight-yard window did not become visible")
    return title


def yard_client(record, out, environment, result, save, capture):
    write = Path(record["write_data"])
    (write / "saves").mkdir(exist_ok=True)
    helper = Path(record["mutable"]["esir-qc-native-tests"])
    marker_name = "recording-live.json" if capture else "steam-bot-live.json"
    reopened = not capture or save.name == "_autosave-steam-bot-flight-yard.zip"
    (helper / "yard-session.lua").write_text(
        'return {reopened=' + str(reopened).lower() + ', marker="' + marker_name + '"}\n', encoding="utf-8")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 0 if capture else 1
    command = [record["engine"], "--config", native_path(record["config"]), "--mod-directory", native_path(record["mods"]),
               "--disable-migration-window", "--graphics-quality", "high", "--window-size", "1600x900",
               "--video-memory-usage", "low", "--load-game", str(save)]
    log_path = out / ("recording.log" if capture else "game.log")
    outputs = write / "script-output"
    live = outputs / marker_name
    timing = outputs / "steam-bot-fixed.json"
    frames = outputs / "steam-bot-fixed"
    snapshot = write / "saves/_autosave-steam-bot-flight-yard.zip"
    with log_path.open("w", encoding="utf-8") as log:
        game = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, env=environment, startupinfo=startup)
        try:
            result["game_pid"] = game.pid
            write_json(out / ("capture-launch.json" if capture else "launch.json"), result)
            deadline = time.monotonic() + 540
            while time.monotonic() < deadline:
                tail = log_path.read_text(errors="replace")[-5500:]
                if game.poll() is not None or any(s in tail for s in ("Error AtlasBuilder.cpp", "Error while running", "Error Util.cpp")):
                    raise RuntimeError("Flight-yard client exited or reported an error: " + tail)
                if not capture and live.exists():
                    result.update(status="open", window=reveal_client(game.pid), checkpoint=str(save),
                                  **json.loads(live.read_text(encoding="utf-8")))
                    write_json(out / "ready.json", result)
                    game.wait()
                    result["status"] = "ok"
                    return
                if capture and timing.exists() and len(list(frames.glob("*.png"))) == 144 and zipfile.is_zipfile(snapshot):
                    with zipfile.ZipFile(snapshot) as archive:
                        if archive.testzip() is not None:
                            raise RuntimeError("Invalid flight-yard save")
                    shutil.copy2(snapshot, out / snapshot.name)
                    shutil.copy2(timing, out / timing.name)
                    shutil.copytree(frames, out / "fixed-frames")
                    if live.exists():
                        shutil.copy2(live, out / live.name)
                    return
                time.sleep(1)
            raise TimeoutError("Timed out waiting for the flight-yard witness: " + str(log_path))
        finally:
            if game.poll() is None:
                game.terminate()
                game.wait(timeout=20)


def flight_yard(record, profile, out, environment, result, checkpoint=None):
    if checkpoint is None or not (checkpoint.parent / "steam-bot-fixed.json").is_file():
        yard_client(record, out, environment, result, checkpoint or ROOT / profile["smoke_save"], True)
        with (out / "film-export.log").open("w", encoding="utf-8") as log:
            subprocess.run([sys.executable, "-B", str(HERE / "films.py"), str(out / "fixed-frames")],
                           stdout=log, stderr=subprocess.STDOUT, check=True)
        checkpoint = out / "_autosave-steam-bot-flight-yard.zip"
    yard_client(record, out, environment, result, checkpoint, False)


def main(showcase=False, checkpoint=None, prepared=None):
    profile = json.loads((ROOT / ".codex/esir/factorio-development.json").read_text())
    sheets = json.loads((STAGE / "atlas-verification.json").read_text())["sheets"]
    for entry in sheets:
        shipping = ROOT / "exotic-space-industries-remembrance-graphics-6/graphics/entities/steam-bots" / Path(entry["file"]).name
        if hashlib.sha256(shipping.read_bytes()).hexdigest() != entry["sha256"]:
            raise ValueError(f"Shipping hash differs from reviewed atlas: {shipping}")
    cmd = "python -B .codex/esir/asset-generators/steam-bots/native_review.py" + (" --flight-yard" if showcase else "")
    if checkpoint:
        checkpoint = checkpoint.resolve(strict=True)
        cmd += ' --open-checkpoint "' + str(checkpoint) + '"'
    scenario = "flight-yard" if showcase else "graphical-review"
    if prepared:
        context = prepared.resolve(strict=True)
        if context.parent.parent != STAGE / "flight-yard" or context.name != "context.json" or (context.parent / "launch.json").exists():
            raise ValueError("Expected an unlaunched, prepared flight-yard profile")
        record = json.loads(context.read_text(encoding="utf-8"))
        if record["run_id"] != context.parent.name:
            raise ValueError("Prepared profile identity mismatch")
        managed("validate", {"run_id": record["run_id"]})
    else:
        record = managed("stage", {"scenario": "steam-bots/" + scenario, "engine": None,
            "base_only": False, "quality": "enabled", "test_dependencies": [], "reproduction": cmd})
    evidence = Path(record["evidence"])
    out = STAGE / ("flight-yard" if showcase else "native") / record["run_id"]
    result = {"status": "failed", "run_id": record["run_id"], "sheets": sheets}
    try:
        out.mkdir(parents=True, exist_ok=bool(prepared))
        helper = Path(record["mutable"]["esir-qc-native-tests"])
        shutil.copyfile(HERE / ("flight-yard.lua" if showcase else "review-control.lua"), helper / "control.lua")
        if showcase:
            shutil.copyfile(HERE / "yard-media.lua", helper / "yard-media.lua")
            (helper / "yard-session.lua").write_text("return {reopened=" + ("true" if checkpoint else "false") + "}\n")
        shutil.copyfile(HERE / "review-data.lua", helper / "data-final-fixes.lua")
        # Keep the engine's composed package/sprite paths under its Windows
        # path limit. The managed helper verifies each short alias's identity.
        write_json(out / "context.json", {**record, "mod_view_root": native_path(record["mods"]),
                   "write_data_root": record["write_data"], "scratch_root": native_path(record["scratch"])})
        environment = dict(os.environ, SteamAppId="427520", SteamGameId="427520")
        if showcase:
            flight_yard(record, profile, out, environment, result, checkpoint)
            return
        subprocess.run([sys.executable, "-B", str(ROOT / "scripts/qc/factorio-2.1/native_client.py"),
                        "--run", str(out), "--save", str(ROOT / profile["smoke_save"]),
                        "--marker", "steam-bots-review.json", "--phase", "steam-bots",
                        "--width", "1152", "--height", "720", "--timeout", "360"],
                       check=True, env=environment)
        receipt = json.loads((out / "steam-bots.receipt.json").read_text())
        if len(receipt["captures"]) != 12 or len(receipt["images"]) != 36 or receipt["delivered"] < 1:
            raise ValueError("Incomplete loaded flight and sustained repair capture")
        managed("validate", {"run_id": record["run_id"]})
        result.update(status="ok", receipt=str(out / "steam-bots.receipt.json"))
    finally:
        write_json(evidence / "steam-bot-review.json", result)
        managed("finish", {"run_id": record["run_id"], "overall_status": result["status"], "result": result})


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--flight-yard", action="store_true", help="Open an ongoing 48-robot native scene")
    parser.add_argument("--open-checkpoint", type=Path, help="Open an existing flight-yard save without recapturing media")
    parser.add_argument("--prepared", type=Path, help="Reuse an unlaunched private flight-yard context")
    args = parser.parse_args()
    main(args.flight_yard or args.open_checkpoint is not None, args.open_checkpoint, args.prepared)
