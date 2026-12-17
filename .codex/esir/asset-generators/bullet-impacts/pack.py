"""Lossless 16-bit impact atlases and explicitly illustrative comparison media."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import os
import subprocess
import sys
import zipfile
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0, str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, pack_frames

BACKGROUNDS = [('Sand', (190, 165, 117)), ('Concrete', (146, 150, 152)),
               ('Near-white', (239, 237, 226)), ('Dark', (28, 33, 39))]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def text(draw, xy, value, size=17, fill='white'):
    font = ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf', size)
    draw.text(xy, value, font=font, fill=fill)


def texture(size, color, seed=8):
    rng = np.random.default_rng(seed)
    noise = rng.normal(0, 3, (size[1], size[0], 1))
    return Image.fromarray(np.clip(np.array(color)+noise, 0, 255).astype(np.uint8))


def custom_frames(root, family):
    folder = root/'renders'/family
    mapping = json.loads((folder/'presentation.json').read_text())['mapping']
    frames = {}
    for tier, count in [('lean', 12), ('standard', 24)]:
        for variant in ('a', 'b'):
            sequence = []
            for i in range(count):
                frame = Image.new('RGBA', (256, 256))
                for role in ('base', 'glow'):
                    entry = next(r for r in mapping if (r['tier'], r['variant'], r['role'], r['index']) == (tier, variant, role, i))
                    frame = Image.alpha_composite(frame, Image.open(folder/'Object'/f'{entry["frame"]:04d}.png').convert('RGBA'))
                sequence.append(frame.resize((128, 128), Image.Resampling.LANCZOS))
            frames[tier, variant] = sequence
    return frames


def original_references(root, engine, cold_mod):
    reference = root/'reference'
    reference.mkdir(exist_ok=True)
    target = reference/'original-prototypes.json'
    cold_source = reference/'cold-biters-explosion.lua'
    cold_texture = reference/'cold-biters-big-explosion.png'
    with zipfile.ZipFile(cold_mod) as archive:
        prefix = archive.namelist()[0].split('/')[0]
        cold_source.write_bytes(archive.read(prefix+'/prototypes/explosion.lua'))
        cold_texture.write_bytes(archive.read(prefix+'/graphics/entity/big-explosion.png'))
    subprocess.run([str(ROOT/'.tools/lua-5.4.8/lua54.exe'), str(HERE/'original_reference.lua'),
                    str(ROOT), str(engine), str(target), str(cold_source)], check=True)
    data = json.loads(target.read_text())
    sources = {cold_mod, cold_source, cold_texture}
    result = {}
    for family in data['families']:
        burst = family['burst']
        animation = burst['animations'][0]
        filename = animation['filename']
        if filename.startswith('__base__/'):
            source = engine/'data/base'/filename.removeprefix('__base__/')
        else:
            assert filename == '__Cold_biters__/graphics/entity/big-explosion.png'
            source = cold_texture
        sources.add(source)
        image = Image.open(source).convert('RGBA')
        width, height, count = animation['width'], animation['height'], animation['frame_count']
        rgba = animation.get('tint', {})
        tint = np.array([rgba.get(k, 1) for k in ('r', 'g', 'b', 'a')])
        sequence = []
        for tick in range(math.ceil(count/animation['animation_speed'])):
            index = min(count-1, math.floor(tick*animation['animation_speed']))
            columns = animation.get('line_length', image.width//width)
            x, y = index % columns*width, index//columns*height
            assert x+width <= image.width and y+height <= image.height
            cropped = image.crop((x, y, x+width, y+height))
            cropped = Image.fromarray((np.array(cropped)*tint).astype(np.uint8))
            # Scale-out interpolation is illustrative; retain the source values in JSON.
            duration = burst.get('scale_out_duration', 0)
            end = burst.get('scale_end', 1)
            fade_scale = 1+(end-1)*min(1, tick/duration) if duration else 1
            scale = animation.get('scale', 1)*fade_scale
            cropped = cropped.resize((max(1, round(width*scale)), max(1, round(height*scale))), Image.Resampling.LANCZOS)
            # Large original donors include a raised shift; retain their whole
            # footprint, then use an atlas rather than an over-wide film strip.
            canvas = Image.new('RGBA', (256, 256))
            dx, dy = animation.get('shift', (0, 0))
            position = (round(128-cropped.width/2+dx*32), round(128-cropped.height/2+dy*32))
            assert min(position) >= 0 and position[0]+cropped.width <= 256 and position[1]+cropped.height <= 256
            canvas.alpha_composite(cropped, position)
            sequence.append(canvas)
        result[family['key']] = sequence
        sheet = Image.new('RGBA', (256*8, 256*math.ceil(len(sequence)/8)))
        for i, frame in enumerate(sequence):
            sheet.paste(frame, (256*(i % 8), 256*(i//8)))
        sheet.save(reference/(family['key']+'-original.png'))
    sources.update([engine/'data/base/prototypes/entity/explosion-animations.lua',
        engine/'data/base/prototypes/entity/explosions.lua',
        ROOT/'exotic-space-industries-remembrance/prototypes/computer-age/exotic-magazine-effects.lua'])
    (reference/'source-receipt.json').write_text(json.dumps({'sources': [{'path': str(p), 'sha256': sha(p)} for p in sorted(sources)],
        'label': 'Original', 'scope': 'Burst texture reference; native smoke, light and randomized placement are not emulated.',
        'donor_scope': 'Official hit/big-explosion animation functions, explicit hit smoke fields, actual Cold Biters cryo donor; not complete engine final data.',
        'source_prototypes': 'original-prototypes.json', 'native_factorio_validation': False}, indent=2)+'\n')
    return result


def pack(root):
    catalogue = json.loads((root/'catalogue.json').read_text())
    output = root/'packed'
    output.mkdir(exist_ok=True)
    record = {'schema_version': 1, 'quality': 'ultra', 'sprite_scale': .5, 'fps': 60,
              'catalogue_sha256': sha(root/'catalogue.json'), 'shipping_promoted': False, 'families': []}
    reused = json.loads((root/'reused-pilot.json').read_text(encoding='utf-8-sig')) if (root/'reused-pilot.json').exists() else None
    for family in catalogue['families']:
        key = family['key']
        folder = root/'renders'/key
        presentation = json.loads((folder/'presentation.json').read_text())
        manifest = json.loads((folder/'factorio-preset-render-manifest.json').read_text())
        assert manifest['quality'] == 'ultra' and manifest['preflight']['passed']
        assert manifest['scene']['resolution'] == [256, 256]
        if reused and key in reused['families']:
            old_catalogue = json.loads((root/'reused-pilot-source/catalogue.json').read_text())
            assert reused['approved'] and presentation['catalogue_sha256'] == reused['catalogue_sha256']
            assert sha(root/'reused-pilot-source/catalogue.json') == reused['catalogue_sha256']
            assert family == next(f for f in old_catalogue['families'] if f['key'] == key)
            assert presentation['source_sha256'] == reused['source_sha256'] == sha(root/'reused-pilot-source/independent.blend')
            provenance = 'approved-pilot'
        else:
            assert presentation['catalogue_sha256'] == record['catalogue_sha256']
            provenance = 'full-r1'
        entry = {'key': key, 'ammo': family['ammo'], 'provenance': provenance, 'sheets': [], 'render_manifest_sha256': sha(folder/'factorio-preset-render-manifest.json')}
        for tier in catalogue['tiers']:
            for variant in catalogue['variants']:
                sources = {}
                bounds = []
                for role in ('base', 'glow'):
                    rows = [r for r in presentation['mapping'] if (r['tier'], r['variant'], r['role']) == (tier['name'], variant['name'], role)]
                    assert [r['index'] for r in rows] == list(range(tier['frames']))
                    sources[role] = [folder/'Object'/f'{r["frame"]:04d}.png' for r in rows]
                    nonempty = False
                    for path in sources[role]:
                        data, depth, _ = read_frame(path)
                        assert depth == 16 and data.shape == (256, 256, 8)
                        yy, xx = np.nonzero(np.any(data[:, :, -2:] != 0, axis=2))
                        if len(xx):
                            nonempty = True
                            bounds.append((int(xx.min()), int(yy.min()), int(xx.max()+1), int(yy.max()+1)))
                    assert nonempty, (key, tier, variant, role)
                    assert not np.any(read_frame(sources[role][-1])[0][:, :, -2:]), 'Terminal frame must be clear'
                rx = math.ceil((max(max(128-b[0], b[2]-128) for b in bounds)+4)/4)*4
                ry = math.ceil((max(max(128-b[1], b[3]-128) for b in bounds)+4)/4)*4
                assert max(rx, ry) < 128
                crop = (128-rx, 128-ry, 128+rx, 128+ry)
                width, height, count = 2*rx, 2*ry, tier['frames']
                for role, paths in sources.items():
                    name = f'{key}-{tier["name"]}-{variant["name"]}-{role}.png'
                    target = output/name
                    pack_frames(paths, target, 6, count//6, crop=crop)
                    pixels, depth, metadata = read_frame(target)
                    for i, path in enumerate(paths):
                        original, d, m = read_frame(path)
                        x, y = i % 6*width, i//6*height
                        assert d == depth and m == metadata
                        assert np.array_equal(pixels[y:y+height, x:x+width], original[crop[1]:crop[3], crop[0]:crop[2]])
                    entry['sheets'].append({'filename': name, 'sha256': sha(target), 'width': width, 'height': height,
                        'frames': count, 'line_length': 6, 'tier': tier['name'], 'variant': variant['name'], 'role': role,
                        'depth': depth, 'crop': crop, 'lossless_verified': True, 'input_sha256': [sha(p) for p in paths]})
        record['families'].append(entry)
    (output/'manifest.json').write_text(json.dumps(record, indent=2)+'\n')
    write_lua(root, record)
    return record


def write_lua(root, record):
    lines = ['--==============================================================================',
        '-- ESIR FILE MAP', '-- owns: eleven magazine impact atlas families',
        '-- loaded_by: lib/bullet-impact-effects.lua', '-- cadence: data stage only; generated by bullet-impacts/pack.py',
        '--==============================================================================',
        '-- blueprint: .codex/esir/blueprints/combat-doctrines.md#contract',
        '-- blueprint-ref: .codex/esir/blueprints/combat-doctrines.md#magazine-impacts',
        'local root = "__salvo-projectile-effects__/graphics/bullet-impacts/"', '',
        '---@class BulletImpactFamily', '---@field key string', '---@field ammo string',
        '---@field tiers table<string, data.AnimationVariations>',
        '---@type BulletImpactFamily[]', 'return {']
    for family in record['families']:
        lines.append('    {key="'+family['key']+'", ammo="'+family['ammo']+'", tiers={')
        for tier in ('lean', 'standard'):
            lines.append('        '+tier+'={')
            for variant in ('a', 'b'):
                lines.append('            {layers={')
                for role in ('base', 'glow'):
                    sheet = next(s for s in family['sheets'] if (s['tier'], s['variant'], s['role']) == (tier, variant, role))
                    lines.append('                {filename=root.."'+sheet['filename']+'", width='+str(sheet['width'])+
                        ', height='+str(sheet['height'])+', frame_count='+str(sheet['frames'])+
                        ', line_length=6, animation_speed=1, scale=0.5, priority="high", flags={"no-crop"}'+
                        (', draw_as_glow=true' if role == 'glow' else '')+'},')
                lines.append('            }},')
            lines.append('        },')
        lines.append('    }},')
    lines.append('}')
    (root/'bullet-impact-assets.lua').write_text('\n'.join(lines)+'\n', encoding='utf-8')


def review(root, record, engine, cold_mod):
    out = root/'review'
    out.mkdir(exist_ok=True)
    original = original_references(root, engine, cold_mod)
    frames = {f['key']: custom_frames(root, f['key']) for f in record['families']}
    # Real-size and 3x enlarged strips on all four backgrounds, for both variants.
    board = Image.new('RGB', (1260, 110+710*len(record['families'])), (18, 23, 29))
    draw = ImageDraw.Draw(board)
    text(draw, (24, 15), 'BULLET IMPACTS / Ultra / Original + Custom Lean + Custom Standard', 24)
    text(draw, (24, 53), 'Still samples: Original burst reference; custom variants A / B. Small = 1x, large = 3x. Offline illustration.', 16)
    styles = [('Original', None), ('Custom Lean', 'lean'), ('Custom Standard', 'standard')]
    for fi, family in enumerate(record['families']):
        key = family['key']
        y0 = 90+fi*710
        text(draw, (24, y0), key.upper(), 21)
        for si, (label, tier) in enumerate(styles):
            x0 = si*420
            text(draw, (x0+18, y0+32), label, 17)
            for bi, (bgname, bg) in enumerate(BACKGROUNDS):
                cell = texture((398, 156), bg, bi)
                d = ImageDraw.Draw(cell)
                ink = (224, 230, 235) if bi == 3 else (38, 42, 46)
                text(d, (8, 80), bgname, 13, ink)
                for vi, variant in enumerate(('a', 'b')):
                    sequence = frames[key][tier, variant] if tier else original[key]
                    index = (round((len(sequence)-1)*.24) if tier else 0)
                    frame = sequence[index]
                    cell.paste(frame, (102+vi*145-frame.width//2, 96-frame.height//2), frame)
                    enlarged = frame.resize((frame.width*3, frame.height*3), Image.Resampling.NEAREST)
                    cell.paste(enlarged, (173+vi*145-enlarged.width//2, 96-enlarged.height//2), enlarged)
                board.paste(cell, (x0+10, y0+66+bi*160))
    board.save(out/'comparison.png')
    # Short enlarged sequences for inspection without a browser. Timing is 4x slower.
    for family in record['families']:
        key = family['key']
        timeline = Image.new('RGB', (1320, 654), (18, 23, 29))
        td = ImageDraw.Draw(timeline)
        text(td, (18, 12), key.upper()+' / Custom motion samples / 3x / left to right in time', 21)
        for row, (tier, variant) in enumerate((('lean', 'a'), ('lean', 'b'), ('standard', 'a'), ('standard', 'b'))):
            y = 52+row*150
            text(td, (14, y), tier.upper()+' / '+variant.upper(), 16)
            sequence = frames[key][tier, variant]
            for column, phase in enumerate((0, .17, .35, .55, .78, .94)):
                index = min(len(sequence)-2, round(phase*(len(sequence)-1)))
                cell = texture((212, 118), BACKGROUNDS[2][1], column)
                frame = sequence[index].resize((384, 384), Image.Resampling.NEAREST)
                cell.paste(frame, (106-192, 59-192), frame)
                cd = ImageDraw.Draw(cell)
                text(cd, (7, 4), str(index+1)+' / '+str(len(sequence)), 12, (50, 55, 60))
                timeline.paste(cell, (column*220+4, y+27))
        timeline.save(out/(key+'-timeline.png'))
        motion = []
        ticks = max(66, len(original[key])+24)
        for tick in range(ticks):
            canvas = Image.new('RGB', (1080, 440), (18, 23, 29))
            d = ImageDraw.Draw(canvas)
            text(d, (18, 12), key.upper()+' / 4x slower / variants A and B / offline illustration', 21)
            for si, (label, tier) in enumerate(styles):
                x = si*360
                text(d, (x+16, 50), label, 18)
                for bi, (bgname, bg) in enumerate((BACKGROUNDS[2], BACKGROUNDS[3])):
                    cell = texture((344, 160), bg, bi)
                    for vi, variant in enumerate(('a', 'b')):
                        sequence = frames[key][tier, variant] if tier else original[key]
                        if tick < len(sequence):
                            source_frame = sequence[tick]
                            frame = source_frame.resize((source_frame.width*3, source_frame.height*3), Image.Resampling.NEAREST)
                            cell.paste(frame, (86+vi*172-frame.width//2, 96-frame.height//2), frame)
                    canvas.paste(cell, (x+8, 82+bi*174))
            motion.append(canvas)
        motion[0].save(out/(key+'.webp'), save_all=True, append_images=motion[1:], duration=67, loop=0, lossless=True)
    viewer = {'families': record['families'], 'original_counts': {k: len(v) for k, v in original.items()},
              'original_frame_size': 256, 'original_line_length': 8,
              'backgrounds': BACKGROUNDS, 'boundary': 'Offline illustration; Original shows burst texture only. Native smoke, lighting and random placement are not emulated.'}
    html = (HERE/'viewer.template.html').read_text(encoding='utf-8').replace('__PILOT_DATA__', json.dumps(viewer))
    html = html.replace('__TIMELINES__', ''.join('<img loading="lazy" src="'+f['key']+'-timeline.png" alt="'+f['key']+' motion samples">' for f in record['families']))
    html = html.replace('__ANIMATIONS__', ''.join('<article><h2>'+f['key'].capitalize()+'</h2><img loading="lazy" src="'+f['key']+'.webp" alt="'+f['key']+' Original, Lean and Standard animation"></article>' for f in record['families']))
    (out/'index.html').write_text(html, encoding='utf-8')
    (out/'review-data.json').write_text(json.dumps(viewer, indent=2)+'\n')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', required=True, type=Path)
    parser.add_argument('--engine', default=str(ROOT/'.factorio-qc/engine-2.1.25'), type=Path)
    parser.add_argument('--cold-mod', default=str(Path(os.environ['APPDATA'])/'Factorio/mods/Cold_biters_2.3.0.zip'), type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    record = pack(root)
    review(root, record, args.engine.resolve(), args.cold_mod.resolve())
    print(json.dumps({'families': len(record['families']), 'sheets': sum(len(f['sheets']) for f in record['families']), 'lossless': True}))
