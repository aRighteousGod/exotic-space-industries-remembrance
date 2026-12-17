"""Review native fixture PNGs, including true 16-bit channel packing fidelity.

Run with host Python (NumPy/Pillow), --output-root pointing at the three completed
verify_render_quality_blender.py variants. Produces comparison media and receipts.
"""
import argparse
import json
from pathlib import Path
import re
import struct
import zlib

import numpy as np
from PIL import Image, ImageDraw


def read_png(path):
    """Decode Blender's non-interlaced RGB/RGBA PNGs without Pillow's 16->8 loss."""
    raw = Path(path).read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    offset, compressed = 8, bytearray()
    while offset < len(raw):
        length = struct.unpack_from(">I", raw, offset)[0]
        kind = raw[offset+4:offset+8]
        data = raw[offset+8:offset+8+length]
        if kind == b"IHDR":
            width, height, depth, color, _, _, interlace = struct.unpack(">IIBBBBB", data)
        elif kind == b"IDAT":
            compressed.extend(data)
        offset += length + 12
    assert color in (2, 6) and depth in (8, 16) and interlace == 0
    channels = 4 if color == 6 else 3
    bpp = channels * (depth // 8)
    stride = width * bpp
    data = zlib.decompress(compressed)
    rows = np.zeros((height, stride), dtype=np.uint8)
    for y in range(height):
        start = y * (stride + 1)
        filt = data[start]
        row = bytearray(data[start+1:start+1+stride])
        previous = rows[y-1] if y else np.zeros(stride, dtype=np.uint8)
        for x in range(stride):
            left = row[x-bpp] if x >= bpp else 0
            above = int(previous[x])
            upper_left = int(previous[x-bpp]) if x >= bpp else 0
            if filt == 0:
                predictor = 0
            elif filt == 1:
                predictor = left
            elif filt == 2:
                predictor = above
            elif filt == 3:
                predictor = (left + above) // 2
            elif filt == 4:
                p = left + above - upper_left
                dl, da, du = abs(p-left), abs(p-above), abs(p-upper_left)
                predictor = left if dl <= da and dl <= du else above if da <= du else upper_left
            else:
                raise ValueError(f"Unknown PNG filter {filt}")
            row[x] = (row[x] + predictor) & 255
        rows[y] = np.frombuffer(row, dtype=np.uint8)
    pixels = np.frombuffer(rows.tobytes(), dtype=">u2" if depth == 16 else np.uint8).reshape(height, width, channels).astype(np.int32)
    return pixels, depth


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output-root", type=Path, required=True)
    args = parser.parse_args()
    root = args.output_root
    variants = ("baseline", "final", "ultra")
    passes = {"Object": "object_0.png", "Shadow": "object_shadow_0.png", "Light A": "object_lightA_0.png", "ColorMask": "object_mask_0.png", "WaterReflection": "WaterReflection.png"}
    report, signatures, frames, pass_images = {}, [], {}, {}
    for variant in variants:
        folder = root / variant
        verification = json.loads((folder / "fixture-verification.json").read_text())
        signatures.append(verification["signature"])
        manifest = json.loads((folder / "factorio-preset-render-manifest.json").read_text())
        metrics = {}
        pass_images[variant] = {}
        for kind, sheet_name in passes.items():
            paths = sorted((folder / kind).glob("*.png"))
            assert len(paths) == 5, (variant, kind, len(paths))
            arrays = [read_png(p)[0] for p in paths]
            source_depth = read_png(paths[0])[1]
            # Water reflection has an authored preset-specific resize after rendering.
            expected_size = (168, 168) if kind == "WaterReflection" else (128, 128)
            assert all(a.shape[:2] == expected_size for a in arrays), (variant, kind, [a.shape for a in arrays])
            sheet, depth = read_png(folder / ".Sheets" / sheet_name)
            expected = arrays[0] if kind == "WaterReflection" else np.concatenate(arrays, axis=1)
            assert sheet.shape == expected.shape, (variant, kind, sheet.shape, expected.shape)
            maximum = int(np.abs(sheet - expected).max()) if depth == source_depth else None
            if variant != "baseline":
                assert depth == 16, (variant, kind, depth)
                assert maximum is not None and maximum <= 1, (variant, kind, "packing error", maximum)
            if source_depth == 8:
                arrays = [a * 257 for a in arrays]
            alpha = arrays[0][:, :, 3]
            occupied = alpha > 1966
            opaque = alpha > 60000
            rgb = arrays[0][:, :, :3]
            pass_images[variant][kind] = Image.fromarray((arrays[0] / 257).clip(0, 255).astype(np.uint8))
            visible = [a[:, :, :3] / 65535.0 * (a[:, :, 3:4] / 65535.0) for a in (arrays[0], arrays[-1])]
            visible_delta = np.abs(visible[0] - visible[1])
            metrics[kind] = {"sheet_depth": depth, "packing_max_channel_error": maximum,
                             "loop_max_channel_delta": int(np.abs(arrays[0] - arrays[-1]).max()),
                             "loop_visible_mean_delta": float(visible_delta.mean()),
                             "loop_visible_p99_delta": float(np.quantile(visible_delta, .99)),
                             "occupied_pixels": int(occupied.sum()),
                             "opaque_clipped_rgb_fraction": float((rgb[opaque] >= 65500).mean()) if opaque.any() else 0}
            if kind == "Object":
                frames[variant] = [Image.fromarray((a / 257).clip(0, 255).astype(np.uint8)) for a in arrays]
                assert occupied.any(), variant
                assert not occupied[0].any() and not occupied[-1].any() and not occupied[:, 0].any() and not occupied[:, -1].any()
            if kind in ("ColorMask", "Light A"):
                assert np.any(rgb[occupied] > 5000), (variant, kind, "fixture pass is empty or black")
        timings = manifest["scene"].get("render_seconds")
        log = (root / (variant + ".log")).read_text(errors="replace")
        saves = re.findall(r"(\d+):(\d+\.\d+)\s+render\s+\| Saved:", log)
        report[variant] = {"render_seconds": timings, "last_saved_log_seconds": (60 * int(saves[-1][0]) + float(saves[-1][1])) if saves else None,
                           "passes": metrics, "resources": manifest["scene"]["render_resources"]}
    assert signatures[0] == signatures[1] == signatures[2], "Camera, view, lights or selected passes drifted"
    contact = Image.new("RGB", (1080, 3 * 290), (35, 35, 35))
    draw = ImageDraw.Draw(contact)
    for row, variant in enumerate(variants):
        y = row * 290
        draw.text((12, y+5), variant + " | native / 2x on dark / 2x on light / other directions", fill="white")
        im = frames[variant][0]
        contact.paste(im, (12, y+40), im)
        enlarged = im.resize((256, 256), Image.Resampling.NEAREST)
        contact.paste(enlarged, (160, y+30), enlarged)
        contact.paste((225, 225, 225), (430, y+30, 686, y+286))
        contact.paste(enlarged, (430, y+30), enlarged)
        for index in range(1, 4):
            x = 690 + (index-1) * 128
            contact.paste(frames[variant][index], (x, y+80), frames[variant][index])
    contact.save(root / "comparison.png")
    layers = Image.new("RGB", (5 * 190, 3 * 220), (65, 65, 65))
    draw = ImageDraw.Draw(layers)
    for row, variant in enumerate(variants):
        for col, kind in enumerate(passes):
            draw.text((col*190+6, row*220+6), variant + " / " + kind, fill="white")
            im = pass_images[variant][kind]
            layers.paste(im, (col*190+6, row*220+34), im)
    layers.save(root / "pass-comparison.png")
    animation = []
    for index in range(4):
        canvas = Image.new("RGB", (420, 154), (35, 35, 35))
        draw = ImageDraw.Draw(canvas)
        for i, variant in enumerate(variants):
            draw.text((i*140+4, 3), variant, fill="white")
            canvas.paste(frames[variant][index], (i*140+4, 24), frames[variant][index])
        animation.append(canvas)
    animation[0].save(root / "loop-comparison.gif", save_all=True, append_images=animation[1:], duration=300, loop=0)
    report["passed"] = True
    (root / "comparison-results.json").write_text(json.dumps(report, indent=2))
    (root / "comparison.html").write_text('<!doctype html><meta charset="utf-8"><title>ESIR render quality</title><style>body{background:#222;color:#eee;font:16px system-ui}img{max-width:100%}</style><h1>ESIR render quality comparison</h1><p>128px delivered frames; the preset reflection retains its authored 168px resize. All three use the same camera, lighting and fixture.</p><img src="comparison.png"><p><img src="loop-comparison.gif"></p><img src="pass-comparison.png"><p><a href="comparison-results.json">Settings, timings and pixel checks</a></p>')
    print(json.dumps({"passed": True, "render_seconds": {v: report[v]["render_seconds"] for v in variants}}))


if __name__ == "__main__":
    main()
