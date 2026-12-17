"""Pack the extended plasma atlases and measure continuity on the exported pixels."""
import argparse
import hashlib
import json
import struct
import subprocess
import time
from pathlib import Path

import imageio_ffmpeg
import numpy as np
from PIL import Image

from spectral_motion import ASSETS, PERIOD
from stage import glow, png_frames, premul


def read_strip(path, cell, slots):
    blob = path.read_bytes()
    assert struct.unpack_from(">IIBB", blob, 16) == (cell * slots, cell, 16, 6)
    offset, tags = 8, []
    while offset < len(blob):
        size, tag = struct.unpack_from(">I4s", blob, offset)
        if tag in png_frames.COLOR_CHUNKS:
            tags.append((tag, blob[offset+8:offset+8+size]))
        offset += size + 12
    decoded = subprocess.check_output([imageio_ffmpeg.get_ffmpeg_exe(), "-loglevel", "error",
        "-threads", "1", "-i", str(path), "-frames:v", "1", "-f", "rawvideo",
        "-threads", "1", "-pix_fmt", "rgba64be", "pipe:1"])
    pixels = np.frombuffer(decoded, ">u2").reshape(cell, cell * slots, 4)
    with Image.open(path) as original:
        assert np.array_equal((pixels >> 8).astype(np.uint8), np.asarray(original.convert("RGBA")))
    return pixels, tags


def save_png(path, pixels, tags):
    h, w = pixels.shape[:2]
    png_frames.write_frame(path, pixels.astype(">u2").view(np.uint8).reshape(h, w, 8), 16, tags)


def write_animation(target, asset, cell):
    from hit_glow import export_page, standalone_single
    light=export_page(target/(asset+".png"),target/(asset+"-glow.png"),cell,16)
    standalone_single(target/(asset+".lua"),light,asset.endswith("-flight"))


def pack(root, asset):
    folder = root / "render" / asset
    report = json.loads((folder / "render.json").read_text())
    assert report["quality"]["profile"] == "final"
    assert [(s["start"], s["length"]) for s in report["strips"]] == [
        (i, min(16, PERIOD+1-i)) for i in range(0, PERIOD+1, 16)]
    family, kind = asset.rsplit("-", 1)
    target = root / "final" / family
    target.mkdir(parents=True, exist_ok=True)
    cell = report["cell"]
    atlas = np.empty((cell*12, cell*16, 4), dtype=np.uint16)
    previous = first = None
    deltas, margins, alpha_mass, hashes = [], [], [], set()
    for entry in report["strips"]:
        path = folder / ("strip-%03d.png" % entry["start"])
        assert hashlib.sha256(path.read_bytes()).hexdigest() == entry["sha256"]
        strip, tags = read_strip(path, cell, entry["length"])
        for slot in range(entry["length"]):
            tick = entry["start"] + slot
            pixels = glow(strip[:, slot*cell:(slot+1)*cell].astype(np.float32) / 65535)
            rgb8 = Image.fromarray((pixels >> 8).astype(np.uint8))
            current = premul(rgb8)
            if tick == PERIOD:
                continuation = float(np.abs(first - current).mean())
                break
            row, column = divmod(tick, 16)
            atlas[row*cell:(row+1)*cell, column*cell:(column+1)*cell] = pixels
            if first is None:
                first = current
            else:
                deltas.append(float(np.abs(previous - current).mean()))
            previous = current
            alpha = pixels[:, :, 3]
            alpha_mass.append(float(alpha.sum(dtype=np.float64) / 65535))
            y, x = np.nonzero(alpha > 128)
            if x.size:
                margins.append(int(min(x.min(), y.min(), cell-1-x.max(), cell-1-y.max())))
            hashes.add(hashlib.sha256(pixels.tobytes()).digest())
    atlas_path = target / (asset + ".png")
    save_png(atlas_path, atlas, tags)
    seam = float(np.abs(first - previous).mean())
    qa = {"frames": PERIOD, "cell": cell, "grid": [16, 12], "quality": "final",
          "sha256": hashlib.sha256(atlas_path.read_bytes()).hexdigest(), "distinct": len(hashes),
          "margin_px": min(margins), "seam_delta": seam, "p95_delta": float(np.percentile(deltas, 95)),
          "first_continuation_delta": continuation, "first_last_alpha_mass": [alpha_mass[0], alpha_mass[-1]],
          "peak_alpha_mass": max(alpha_mass), "peak_frame": int(np.argmax(alpha_mass))}
    (target / (asset + ".qa.json")).write_text(json.dumps(qa, indent=2))
    assert len(hashes) >= 165 and qa["margin_px"] >= 2, qa
    if kind == "impact":
        assert alpha_mass[-1] == 0 and max(alpha_mass)>0, qa
    else:
        assert continuation < .002 and seam < qa["p95_delta"] * 1.8, qa
    write_animation(target, asset, cell)
    print(asset, "packed", qa["distinct"], "distinct poses, margin", qa["margin_px"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--asset", choices=ASSETS, action="append")
    parser.add_argument("--wait", action="store_true")
    args = parser.parse_args()
    for name in args.asset or ASSETS:
        receipt = args.root / "render" / name / "render.json"
        if args.wait:
            while True:
                try:
                    if len(json.loads(receipt.read_text())["strips"]) == 13:
                        break
                except (FileNotFoundError, json.JSONDecodeError):
                    pass
                time.sleep(4)
        pack(args.root, name)
