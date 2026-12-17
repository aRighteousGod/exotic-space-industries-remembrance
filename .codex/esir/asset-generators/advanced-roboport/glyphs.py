"""Draw the fixed 64 px roof indicators and their transparent emissive passes."""
from pathlib import Path

from PIL import Image, ImageDraw


def indicator(name, color, strokes):
    plate = Image.new("RGBA", (64, 64))
    draw = ImageDraw.Draw(plate)
    draw.polygon([(12, 3), (51, 3), (61, 13), (61, 50), (51, 60), (12, 60),
                  (2, 50), (2, 13)], fill="#151e22", outline="#a0a6a8", width=3)
    draw.line([(9, 49), (15, 55), (48, 55), (54, 49)], fill=color, width=2)
    light = Image.new("RGBA", (64, 64))
    glyph = ImageDraw.Draw(light)
    for points in strokes:
        glyph.line(points, fill=color, width=5, joint="curve")
    output = Path(__file__).resolve().parents[4] / "exotic-space-industries-remembrance-graphics-6/graphics/advanced-roboport"
    output.mkdir(parents=True, exist_ok=True)
    Image.alpha_composite(plate, light).save(output / f"{name}.png", optimize=True)
    light.save(output / f"{name}-light.png", optimize=True)


square = [(16, 16), (47, 16), (47, 45), (16, 45), (16, 16)]
indicator("district", "#4ee8ef", [square, [(31, 16), (31, 45)]])
indicator("campus", "#72aaff", [square, [(25, 24), (38, 24), (38, 37), (25, 37), (25, 24)]])
indicator("freight", "#ffbc53", [[(15, 22), (31, 13), (48, 22), (48, 38),
          (31, 48), (15, 38), (15, 22), (31, 31), (48, 22)], [(31, 31), (31, 46)]])
indicator("construction", "#8bf587", [[(16, 46), (16, 17), (49, 17), (49, 22)],
          [(16, 33), (31, 18)], [(41, 17), (41, 34), (35, 34)]])
indicator("dispatch", "#ff784d", [[(31, 46), (31, 34), (16, 18)], [(15, 28), (15, 16), (27, 16)],
          [(31, 34), (47, 18)], [(36, 16), (48, 16), (48, 28)]])
indicator("charging", "#de91ff", [[(36, 12), (20, 33), (32, 33), (27, 49), (45, 26), (32, 26), (36, 12)]])
indicator("outpost", "#edf5f5", [[(21, 46), (31, 28), (42, 46)], [(31, 39), (31, 15)],
          [(23, 17), (31, 23), (40, 17)], [(15, 46), (47, 46)]])
