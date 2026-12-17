"""Replay the native 128-logical-pixel technology layers for export review."""
import csv
from pathlib import Path

from PIL import Image, ImageDraw

repo = Path(__file__).resolve().parents[4]
stage = repo / "output/meshy/geothermal"
rows = list(csv.DictReader((repo / ".codex/esir/art-prompts/geothermal/technology-sources.csv").open(encoding="utf-8")))
canvas = Image.new("RGB", (5 * 260, 4 * 192), (38, 40, 43))
draw = ImageDraw.Draw(canvas)
for index, row in enumerate(rows):
    name = row["name"]
    base = Image.open(stage / f"technologies/{name}/geothermal-{name}.preview.png").convert("RGBA").resize((128, 128), Image.Resampling.LANCZOS)
    symbol = Image.open(stage / f"symbol-{row['symbol']}.png").convert("RGBA").crop((0, 0, 128, 128)).resize((56, 56), Image.Resampling.LANCZOS)
    base.alpha_composite(symbol, (72, 72))
    x, y = index % 5 * 260, index // 5 * 192
    canvas.paste(base, (x + 12, y + 12), base)
    small = base.resize((64, 64), Image.Resampling.LANCZOS)
    canvas.paste(small, (x + 164, y + 44), small)
    label = name.replace("-", " ")
    words = label.split(); lines = [""]
    for word in words:
        if len(lines[-1]) + len(word) > 29:
            lines.append("")
        lines[-1] += (" " if lines[-1] else "") + word
    draw.text((x + 12, y + 148), "\n".join(lines), fill=(235, 235, 235), spacing=4)
output = stage / "research-review.png"
canvas.save(output)
print(output)
