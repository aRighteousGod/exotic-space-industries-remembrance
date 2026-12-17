"""Pack preset passes in the exact direction/state order consumed by the robots."""
import hashlib
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw


HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
STAGE = ROOT / "output/meshy/steam-bots"
EXPORTER = ROOT / ".codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py"
CELL = 96
# The preset renders 144 px with overscan. The camera projection is identical for
# both bots and every pose. Move the fixed crop for each pass, never each frame.
ORIGINS = {"Object": (24, 6), "Shadow": (46, 24)}


def cells(role, layer):
    poses = 4 if role == "logistic" else 6
    directory = STAGE / f"{role}-frames" / layer
    expected = [directory / f"{frame:04}.png" for frame in range(1, 16 * poses + 1)]
    if set(directory.glob("*.png")) != set(expected):
        raise ValueError(f"Incomplete or extra frames in {directory}")
    left, top = ORIGINS[layer]
    frames = []
    margins = []
    for path in expected:
        with Image.open(path) as source:
            if source.size != (144, 144):
                raise ValueError(f"Invalid frame size in {path}")
            picture = source.convert("RGBA")
        bounds = picture.getchannel("A").getbbox()
        if not bounds:
            raise ValueError(f"Empty {path}")
        margin = min(bounds[0]-left, bounds[1]-top, left+CELL-bounds[2], top+CELL-bounds[3])
        if margin < 2:
            raise ValueError(f"{path} has only {margin}px crop margin")
        margins.append(margin)
        frames.append(picture.crop((left, top, left+CELL, top+CELL)))
    return frames, min(margins)


def export_pair(role, name, phases, columns, pass_frames):
    working = name.endswith("-working")
    states = 4 if role == "logistic" else 6
    indices = ([direction * states + phase for direction in range(16) for phase in phases]
               if working else [direction * states + phase for phase in phases for direction in range(16)])
    rows = len(indices) // columns
    bundle = STAGE / "bundles" / name
    bundle.mkdir(parents=True, exist_ok=True)
    for layer, filename in [("Object", "object_0.png"), ("Shadow", "object_shadow_0.png")]:
        atlas = Image.new("RGBA", (columns*CELL, rows*CELL))
        for slot, frame in enumerate(indices):
            atlas.paste(pass_frames[layer][frame], (slot % columns * CELL, slot // columns * CELL))
        atlas.save(bundle / filename)
    export = STAGE / "factorio-export" / name
    subprocess.run([sys.executable, "-B", str(EXPORTER), "render-bundle",
                    "--asset-name", name, "--bundle", str(bundle), "--output-dir", str(export),
                    "--frame-width", "96", "--frame-height", "96", "--line-length", str(columns),
                    "--frame-count", str(len(phases)) if working else "1", "--direction-count", "16",
                    "--target-prototype-name", f"rp-steam-{role}-bot", "--target-prototype-type", f"{role}-robot",
                    "--target-field", "working" if working else "idle", "--scale", "0.5",
                    "--light-layer", "none"], check=True)
    entries = []
    for suffix, source in [("", "object_0.png"), ("_shadow", "object_shadow_0.png")]:
        final = export / f"{name}{suffix}.png"
        with Image.open(final) as atlas, Image.open(bundle / source) as original:
            if atlas.size != original.size or atlas.convert("RGBA").tobytes() != original.convert("RGBA").tobytes():
                raise ValueError(f"Exporter changed the packed pixels in {final}")
        entries.append({"file": str(final.relative_to(STAGE)), "sha256": hashlib.sha256(final.read_bytes()).hexdigest(),
                        "columns": columns, "rows": rows})
    return entries


def contact_sheet(groups):
    image = Image.new("RGB", (780, 472), (46, 49, 52))
    draw = ImageDraw.Draw(image)
    draw.text((12, 8), "Steam bots | Regular game size and enlarged detail", fill="white")
    for index, (label, frames) in enumerate(groups):
        y = 36 + index * 104
        draw.text((12, y), label, fill="white")
        for column, frame in enumerate(frames):
            for scale, offset in [(0.5, 12), (1.5, 132)]:
                size = int(CELL * scale)
                sprite = frame.resize((size, size), Image.Resampling.LANCZOS)
                x = offset + column * (54 if scale == 0.5 else 146)
                if scale == 0.5:
                    x = 12 + (column % 2) * 54
                    pos_y = y + 12 + column // 2 * 40
                else:
                    pos_y = y - 12
                image.paste(sprite, (x, pos_y), sprite)
    image.save(STAGE / "steam-bots-review.png")


def motion_review(logistic, construction):
    """Show the selected states at game size and enlarged, using final cells."""
    frames = []
    for tick in range(64):
        heading = tick // 4
        phase = tick % 4
        panel = Image.new("RGB", (576, 224), (54, 60, 63))
        draw = ImageDraw.Draw(panel)
        for col, (label, body) in enumerate([
            ("Logistic / loaded travel", logistic[4*heading+3]),
            ("Construction / travel", construction[6*heading+1]),
            ("Construction / working", construction[6*heading+2+phase]),
        ]):
            draw.text((8 + col*192, 8), label, fill="white")
            for size, y in [(144, 22), (48, 166)]:
                tile = body.resize((size, size), Image.Resampling.LANCZOS)
                panel.paste(tile, (col*192 + (192-size)//2, y), tile)
        frames.append(panel)
    frames[0].save(STAGE / "steam-bots-motion.webp", save_all=True, append_images=frames[1:],
                   lossless=True, duration=120, loop=0)


def main():
    report = {"cells": {}, "sheets": [], "quality": {}, "distinct_pose_pairs": {}}
    groups, bodies = [], {}
    for role, count in [("logistic", 4), ("construction", 6)]:
        manifest = json.loads((STAGE / f"{role}-frames/factorio-preset-render-manifest.json").read_text())
        if manifest["preflight_only"] or not manifest["preflight"]["passed"] or not manifest["scene"]["render_seconds"]:
            raise ValueError(f"Missing completed render for {role}")
        report["quality"][role] = {"profile": manifest["quality"], "seconds": manifest["scene"]["render_seconds"],
                                    "device": manifest["scene"]["cycles_device"]["selected"]}
        frames = {}
        for layer in ORIGINS:
            frames[layer], margin = cells(role, layer)
            report["cells"][f"{role}/{layer}"] = {"count": len(frames[layer]), "minimum_margin": margin,
                                                 "crop_origin": ORIGINS[layer]}
        body = frames["Object"]
        bodies[role] = body
        transitions = 0
        for direction in range(16):
            for phase in range(1, count):
                previous = body[direction*count+phase-1].getchannel("A")
                current = body[direction*count+phase].getchannel("A")
                if ImageChops.difference(previous, current).getextrema()[1] < 64:
                    raise ValueError(f"Indistinguishable poses in {role}, direction {direction}, phase {phase}")
                transitions += 1
        report["distinct_pose_pairs"][role] = transitions
        flight = list(range(4 if role == "logistic" else 2))
        report["sheets"] += export_pair(role, f"steam-{role}-bot", flight, 16, frames)
        if role == "logistic":
            groups.append(("Logistic | four headings", [body[d*count] for d in [0, 3, 6, 9]]))
            groups.append(("Logistic | hover, travel, loaded hover, loaded travel", body[3*count:4*count]))
        else:
            report["sheets"] += export_pair(role, "steam-construction-bot-working", [2, 3, 4, 5], 4, frames)
            groups.append(("Construction | four headings", [body[d*count] for d in [0, 3, 6, 9]]))
            groups.append(("Construction | reach, close, recoil, reopen", body[5*count+2:6*count]))
    contact_sheet(groups)
    motion_review(bodies["logistic"], bodies["construction"])
    patch = ROOT / "exotic-space-industries-remembrance/scripts/data-updates/rp-steam-roboports.lua"
    wiring = patch.read_text(encoding="utf-8")
    start = wiring.index("-- Atlas rows follow Factorio")
    (STAGE / "steam-bot-prototype-snippet.lua").write_text(wiring[start:], encoding="utf-8")
    (STAGE / "atlas-verification.json").write_text(json.dumps(report, indent=2) + "\n")


if __name__ == "__main__":
    main()
