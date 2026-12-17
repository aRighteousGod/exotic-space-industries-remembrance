"""Render each qualified NeXus cache on the shared GPU, one family at a time."""
import argparse
import json
import os
import time
from pathlib import Path

from batch import HERE, REPO, blender_job
from spectral_motion import ASSETS


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--asset", choices=ASSETS, action="append")
    parser.add_argument("--blender", default="C:/Program Files/Blender Foundation/Blender 5.3/blender.exe")
    args = parser.parse_args()
    root = args.root.resolve()
    target = root / "render"
    cache = target / "optix-cache"
    cache.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, OPTIX_CACHE_PATH=str(cache))
    while not (root / "native/complete.json").is_file():
        error = root / "native/error.json"
        if error.exists():
            raise RuntimeError(error.read_text())
        time.sleep(3)
    for asset in args.asset or ASSETS:
        report = target / asset / "render.json"
        if report.exists() and len(json.loads(report.read_text())["strips"]) == 13:
            continue
        print("Rendering", asset, flush=True)
        command = [args.blender, "--background", "--factory-startup", "--disable-autoexec",
                   str(REPO / "factorioRenderingPreset_v4.blend"), "--threads", "8",
                   "--python-exit-code", "1", "--python", str(HERE / "spectral_render.py"), "--",
                   "--root", str(root), "--asset", asset, "--quality", "final"]
        blender_job(command, target / (asset + ".log"), env)
    print("Render batch complete", flush=True)


if __name__ == "__main__":
    main()
