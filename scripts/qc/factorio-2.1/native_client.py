"""Run an isolated hidden graphical client until a fresh fixture marker is written.

Never reads installed account profiles. Retains logs, screenshots and autosaves.
Only terminates the child launched by this invocation.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import time
import zipfile
from managed_paths import context, engine_path


def native_window_geometry(pid):
    """Read only this child window's physical client bounds, independently of Lua."""
    if os.name != "nt":
        return []
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SetThreadDpiAwarenessContext.argtypes = [ctypes.c_void_p]
    user32.SetThreadDpiAwarenessContext(ctypes.c_void_p(-4))
    user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    user32.GetClientRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    user32.GetDpiForWindow.argtypes = [wintypes.HWND]
    rows = []
    callback_type = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)

    def inspect(window, _):
        owner = wintypes.DWORD()
        user32.GetWindowThreadProcessId(window, ctypes.byref(owner))
        if owner.value == pid:
            rectangle = wintypes.RECT()
            user32.GetClientRect(window, ctypes.byref(rectangle))
            rows.append(dict(width=rectangle.right-rectangle.left, height=rectangle.bottom-rectangle.top,
                             dpi=user32.GetDpiForWindow(window)))
        return True

    user32.EnumWindows(callback_type(inspect), 0)
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--engine")
    parser.add_argument("--locale", default="en")
    parser.add_argument("--save", required=True)
    parser.add_argument("--marker", required=True)
    parser.add_argument("--phase", required=True)
    parser.add_argument("--checkpoint")
    parser.add_argument("--pass-key", default="passed", choices=("passed", "all_pass"))
    parser.add_argument("--timeout", type=int, default=240)
    parser.add_argument("--width", type=int, default=1600)
    parser.add_argument("--height", type=int, default=1000)
    parser.add_argument("--ui-scale", type=float, default=1)
    parser.add_argument("--graphics-quality", choices=("high", "medium"), default="high")
    parser.add_argument("--benchmark-ticks", type=int, default=0,
                        help="Opt-in clean-exit graphics benchmark with retained performance CSV")
    parser.add_argument("--warm-marker", help="Benchmark readiness JSON inside private script-output")
    parser.add_argument("--witness-marker", help="Additional identity-bound completion JSON inside private script-output")
    parser.add_argument("--visible", action="store_true", help="Show this isolated client for actual GUI simulation checks")
    args = parser.parse_args()
    assert args.width >= 800 and args.height >= 600 and 0.5 <= args.ui_scale <= 2
    assert args.benchmark_ticks >= 0 and bool(args.benchmark_ticks) == bool(args.warm_marker)
    if args.warm_marker:
        assert Path(args.warm_marker).name == args.warm_marker
    if args.witness_marker:
        assert Path(args.witness_marker).name == args.witness_marker
    window_size = str(args.width) + "x" + str(args.height)
    root = Path(os.path.abspath(args.run))
    record = context(root)
    engine, version = engine_path(args.engine)
    mods = Path(record['mod_view_root'])
    user = Path(record['scratch_root']) / "client"
    user.mkdir(exist_ok=True)
    config = root / "client.ini"
    config.write_text(f"[path]\nread-data={(engine.parents[2] / 'data').as_posix()}\nwrite-data={user.as_posix()}\n"
        "[general]\ncheck-updates=false\nlocale=" + args.locale + "\n[graphics]\nfull-screen=false\nwindow-size=" + window_size + "\n"
        "halt-rendering-when-minimized=false\nmax-sprite-loading-threads=2\nvideo-memory-usage=low\ncache-sprite-atlas=false\n"
        "[interface]\nui-scale-mode=manual-pixels\ncustom-ui-scale=" + str(args.ui_scale) + "\n", encoding="utf-8")
    output = root / (args.phase + ".client.log")
    marker = user / "script-output" / args.marker
    checkpoint = user / "saves" / args.checkpoint if args.checkpoint else None
    started = time.time()
    clock_started = last_poll = time.monotonic()
    max_poll_gap = 0.
    warm_observed = terminal_observed = None
    benchmark_window = []
    perf = root / (args.phase + ".performance.csv")
    assert not args.benchmark_ticks or not perf.exists(), "Performance evidence must be fresh"
    source_hashes = {}
    for directory in mods.iterdir():
        if directory.is_dir() and (directory / "info.json").is_file():
            for path in [directory / "info.json", *directory.rglob("*.lua")]:
                source_hashes[str(path.relative_to(mods))] = hashlib.sha256(path.read_bytes()).hexdigest()
    manifest = root / (args.phase + ".source-manifest.json")
    manifest.write_text(json.dumps(source_hashes, indent=2), encoding="utf-8")
    startup = subprocess.STARTUPINFO()
    startup.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startup.wShowWindow = 1 if args.visible else 0
    with output.open("w", encoding="utf-8") as log:
        command = [str(engine), "--config", str(config), "--mod-directory", str(mods),
            "--disable-audio", "--disable-migration-window", "--graphics-quality", args.graphics_quality, "--window-size", window_size,
            "--benchmark-graphics" if args.benchmark_ticks else "--load-game", os.path.abspath(args.save)]
        if args.benchmark_ticks:
            command += ["--benchmark-ticks", str(args.benchmark_ticks), "--benchmark-runs", "1", "--output-perf-stats", str(perf)]
        process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT,
            startupinfo=startup)
        last_poll = time.monotonic()
        try:
            while time.time() - started < args.timeout:
                now = time.monotonic()
                max_poll_gap = max(max_poll_gap,now-last_poll)
                last_poll = now
                current = output.read_text(encoding="utf-8", errors="replace")
                exit_code = process.poll()
                # Missing media opens a native error dialog before map loading; a hidden
                # client cannot dismiss it and must fail without accepting stale markers.
                if ((exit_code is not None and (not args.benchmark_ticks or exit_code != 0)) or "non-recoverable error" in current
                        or "Exception at tick" in current
                        or "Error AtlasBuilder.cpp:" in current):
                    raise RuntimeError(current[-6000:])
                if args.warm_marker and warm_observed is None:
                    ready = user / "script-output" / args.warm_marker
                    if ready.exists() and ready.stat().st_mtime >= started:
                        value = json.loads(ready.read_text(encoding="utf-8"))
                        assert value["run_id"] == record["run_id"]
                        warm_observed = dict(elapsed_seconds=now-clock_started, value=value)
                        benchmark_window = native_window_geometry(process.pid)
                if marker.exists() and marker.stat().st_mtime >= started:
                    result = json.loads(marker.read_text(encoding="utf-8"))
                    assert result.get(args.pass_key), result
                    if args.witness_marker:
                        witness = user / "script-output" / args.witness_marker
                        if not witness.exists() or witness.stat().st_mtime < started:
                            time.sleep(.25)
                            continue
                        observed = json.loads(witness.read_text(encoding="utf-8"))
                        assert observed.get("passed"), observed
                        assert observed["run_id"] == record["run_id"]
                        assert observed["input_hash"] == result["input_hash"]
                        shutil.copy2(witness, root / args.witness_marker)
                        result["additional_witness"] = observed
                    if terminal_observed is None:
                        terminal_observed = now-clock_started
                        if args.benchmark_ticks and exit_code is None:
                            benchmark_window = native_window_geometry(process.pid)
                    if args.benchmark_ticks:
                        if exit_code is None:
                            time.sleep(.25)
                            continue
                        assert warm_observed and terminal_observed-warm_observed["elapsed_seconds"] >= 20
                        assert max_poll_gap < 2, "Ambiguous benchmark marker timing after host polling gap"
                        assert warm_observed["value"]["input_hash"] == result["input_hash"]
                        assert perf.is_file() and perf.stat().st_size > 0
                        assert benchmark_window, "No live native viewport observation"
                        result["performance_capture"] = dict(path=str(perf),
                            sha256=hashlib.sha256(perf.read_bytes()).hexdigest(), command=command,
                            benchmark_ticks=args.benchmark_ticks, clean_exit=exit_code,
                            warm_observed=warm_observed, terminal_observed_seconds=terminal_observed,
                            maximum_poll_gap_seconds=max_poll_gap,
                            selection="Complete CSV retained; downstream selects a contiguous warmed gameplay tail, not tick-aligned rows")
                    if checkpoint:
                        if not checkpoint.exists() or checkpoint.stat().st_mtime < started or "Saving finished" not in current:
                            time.sleep(.25)
                            continue
                        try:
                            with zipfile.ZipFile(checkpoint) as saved:
                                assert saved.testzip() is None
                        except (OSError, zipfile.BadZipFile):
                            time.sleep(.25)
                            continue
                        result["checkpoint_sha256"] = hashlib.file_digest(checkpoint.open("rb"), "sha256").hexdigest()
                    time.sleep(2)  # Allow queued native screenshots to finish writing.
                    result.update(elapsed_seconds=round(time.time()-started,3), marker=str(marker), log=str(output),
                        engine=str(engine), engine_version=version, run_id=record['run_id'], locale=args.locale, ui_scale=args.ui_scale,
                        audio=False, manual_input=False, rendered_client=True, graphics_quality=args.graphics_quality, source_manifest=str(manifest),
                        visible_window=args.visible,
                        source_manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest())
                    result["native_window_geometry"] = benchmark_window if args.benchmark_ticks else native_window_geometry(process.pid)
                    images = []
                    for capture in (user / "script-output").rglob("*.png"):
                        if capture.stat().st_mtime < started:
                            continue
                        target = root / (args.phase + ".images") / capture.relative_to(user / "script-output")
                        target.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(capture, target)
                        images.append(dict(path=str(target), sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
                    result["images"] = images
                    (root / (args.phase + ".receipt.json")).write_text(json.dumps(result, indent=2), encoding="utf-8")
                    print(json.dumps(result))
                    return
                if exit_code is not None:
                    raise RuntimeError("Graphics benchmark exited without a fresh complete fixture marker")
                time.sleep(.25)
            raise TimeoutError("Native client fixture timed out: " + str(output))
        finally:
            if process.poll() is None:
                process.terminate()
                try: process.wait(timeout=15)
                except subprocess.TimeoutExpired: process.kill(); process.wait(timeout=15)


if __name__ == "__main__":
    main()
