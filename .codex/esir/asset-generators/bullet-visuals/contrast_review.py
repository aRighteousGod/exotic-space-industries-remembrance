"""Compare unchanged exported pixels on light/dark backgrounds at game sprite scale.

Composites are illustrative review media, never shipping sprite inputs.
"""
from pathlib import Path
import argparse
import json
from PIL import Image, ImageDraw


BACKGROUNDS = {'sand': (218, 201, 159), 'concrete': (178, 180, 176),
               'snow': (239, 242, 241), 'dark': (28, 35, 31)}


def composite(root, key, index):
    presentation = json.loads((root/'renders-r2'/key/'presentation.json').read_text())
    frame = Image.new('RGBA', (128, 128))
    for row in presentation['mapping']:
        if row['kind'] == 'flight' and row['index'] == index:
            path = root/'renders-r2'/key/'Object'/f"{row['frame']:04d}.png"
            frame = Image.alpha_composite(frame, Image.open(path).convert('RGBA'))
    scale = json.loads((root/'packed/manifest.json').read_text())['scale']
    frame = frame.rotate(70, resample=Image.Resampling.BICUBIC)
    size = round(128*scale)
    return frame.resize((size, size), Image.Resampling.LANCZOS)


def run(before, after):
    manifest = json.loads((after/'packed/manifest.json').read_text())
    frames = []
    for index in range(8):
        sheet = Image.new('RGB', (1160, 64+128*len(manifest['families'])), (38, 42, 45))
        draw = ImageDraw.Draw(sheet)
        draw.text((12, 12), 'ULTRA BULLET CONTRAST / actual sprite pixel scale / illustrative compositing', fill='white')
        for col, (name, background) in enumerate(BACKGROUNDS.items()):
            x = 136+col*256
            draw.text((x+6, 34), name.upper()+' / previous      revised', fill='white')
        for row, family in enumerate(manifest['families']):
            y = 64+row*128
            draw.text((10, y+55), family['key'].upper(), fill='white')
            old, new = composite(before, family['key'], index), composite(after, family['key'], index)
            for col, background in enumerate(BACKGROUNDS.values()):
                x = 136+col*256
                draw.rectangle((x, y, x+255, y+127), fill=background)
                for offset, sprite in ((0, old), (128, new)):
                    sheet.paste(sprite, (x+offset+(128-sprite.width)//2, y+(128-sprite.height)//2), sprite)
                draw.line((x+128, y, x+128, y+127), fill=(130, 135, 130))
        frames.append(sheet)
    output = after/'review'
    frames[0].save(output/'contrast.png')
    frames[0].save(output/'contrast.webp', save_all=True, append_images=frames[1:], duration=100, loop=0, lossless=True)
    (output/'contrast.html').write_text(
        '<!doctype html><meta charset="utf-8"><title>Ultra bullet contrast</title>'
        '<style>body{background:#262a2d;color:#fff;font:16px system-ui;margin:24px}img{max-width:100%}</style>'
        '<h1>Bullet visibility pass</h1><p>Previous / revised on sand, concrete, snow and dark terrain colors. '
        'Shown at actual sprite pixel scale, animated 6x slower. These composites do not simulate native lighting.</p>'
        '<img src="contrast.webp"><p><a href="contrast.png">Still comparison</a> · <a href="index.html">Family gallery</a></p>', encoding='utf-8')
    print(json.dumps({'families':len(manifest['families']), 'review':str(output/'contrast.html')}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--before', required=True, type=Path)
    parser.add_argument('--after', required=True, type=Path)
    args = parser.parse_args()
    run(args.before, args.after)
