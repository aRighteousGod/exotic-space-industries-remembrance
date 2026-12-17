"""Compose shipping option D rounds into an animated promotional WebP.

Uses the original body/effect proportions and rear attachment anchors. Display
enlargement, slowed sprite playback and illustrative travel belong to this media
only; the output is not a native game capture or a source for shipping sprites.
"""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re

from PIL import Image, ImageDraw, ImageFont


REPO = Path(__file__).resolve().parents[4]
SOURCE = REPO / 'output/bullet-visuals/faceted-option-d-r2'
SHIPPING = REPO / '../salvo-projectile-effects/salvo-projectile-effects/graphics/bullet-visuals'
W, H, FPS, COUNT = 1600, 1360, 24, 144
BODY_SCALE, EFFECT_SCALE = .75, 1.
DETAIL_ZOOM, FLIGHT_ZOOM, SLOW = 6.5, 2., 3.
ORDER = ['firearm', 'piercing', 'uranium', 'compound', 'corrosive', 'cryo',
         'oxyfluoride', 'hexafluoride', 'arc', 'morphium', 'neutron']
CAPTIONS = {
    'firearm': 'BRASS CHISEL / AMBER TRACER',
    'piercing': 'COPPER PENETRATOR / HOT RED TRACE',
    'uranium': 'HEAVY GREEN CORE / AXIAL AFTERIMAGE',
    'compound': 'JOINED FACETS / PAIRED CHIPS',
    'corrosive': 'CHARTREUSE WEDGE / ANGULAR FLECKS',
    'cryo': 'COLD PRISM / CRYSTAL SPLINTERS',
    'oxyfluoride': 'OCHRE BLADE / HOT CINDERS',
    'hexafluoride': 'MINT PRISM / FRACTURED PLATES',
    'arc': 'COBALT DART / ELECTRICAL FORKS',
    'morphium': 'VIOLET SHARD / PHASE DIAMONDS',
    'neutron': 'PALE PENETRATOR / ION FLASHES',
}


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def font(size, mono=False):
    return ImageFont.truetype('C:/Windows/Fonts/' + ('consola.ttf' if mono else 'bahnschrift.ttf'), size)


FONTS = {size: font(size) for size in [14, 16, 23, 36, 58]}
MONO = {size: font(size, True) for size in [11, 12, 13, 14, 16]}


def text(draw, xy, value, size, ink, mono=False):
    draw.text(xy, value, font=(MONO if mono else FONTS)[size], fill=ink)


def transformed(image, multiplier=1., offset_y=0.):
    if multiplier == 1 and offset_y == 0:
        return image
    cx, cy = image.width / 2, image.height / 2
    return image.transform(image.size, Image.Transform.AFFINE,
        (1 / multiplier, 0, cx - cx / multiplier,
         0, 1 / multiplier, cy - (cy + offset_y) / multiplier),
        resample=Image.Resampling.BICUBIC)


def display_sprite(image, scale):
    # Source noses point north. Clockwise rotation makes transit point right.
    image = image.transpose(Image.Transpose.ROTATE_270)
    side = round(image.width * scale)
    image = image.resize((side, side), Image.Resampling.LANCZOS)
    box = image.getchannel('A').getbbox()
    if not box:
        return None
    return image.crop(box), (box[0] - side // 2, box[1] - side // 2)


def paste(frame, sprite, xy, opacity=1.):
    if sprite is None:
        return
    image, offset = sprite
    if opacity < 1:
        image = image.copy()
        image.putalpha(image.getchannel('A').point(lambda value: round(value * max(0, opacity))))
    frame.paste(image, (round(xy[0] + offset[0]), round(xy[1] + offset[1])), image)


def load_sprites():
    manifest_path = SOURCE / 'packed/manifest.json'
    catalogue_path = SOURCE / 'catalogue.json'
    manifest = json.loads(manifest_path.read_text())
    catalogue = json.loads(catalogue_path.read_text())
    assert manifest['separate_body']
    assert manifest['default_body_scale'] == BODY_SCALE
    assert manifest['default_effect_scale'] == EFFECT_SCALE
    assert manifest['scale'] == .5
    assert sha(catalogue_path) == manifest['catalogue_sha256']
    families = {family['key']: family for family in manifest['families']}
    recipes = {family['key']: family for family in catalogue['families']}
    assert set(families) == set(ORDER)
    sequences, sources, bounds = {}, [], {}
    for key in ORDER:
        family = families[key]
        if 'flight_body_anchor' not in family:
            records=(SOURCE/'packed/bullet-visual-assets.lua').read_text()
            section=records.split('{key="'+key+'"',1)[1].split('    body=',1)[0]
            match=re.search(r'flight_body_anchor=([0-9.]+)',section)
            if match:family['flight_body_anchor']=float(match[1])
        assert family['quality'] == 'ultra'
        parts = {}
        for kind in ['body', 'flight', 'residue']:
            sheets = [sheet for sheet in family['sheets'] if sheet['kind'] == kind]
            if not sheets:
                assert kind == 'residue' and not recipes[key]['residue']
                continue
            count = sheets[0]['frames']
            layers = []
            for sheet in sheets:
                path = SHIPPING / sheet['filename']
                assert sha(path) == sheet['sha256'], path
                assert sheet['frames'] == count and not sheet['flip_y']
                atlas = Image.open(path).convert('RGBA')
                columns=sheet.get('line_length',count)
                assert atlas.size == (sheet['width']*columns,sheet['height']*math.ceil(count/columns))
                sources.append({'path': path.relative_to(REPO).as_posix(), 'sha256': sheet['sha256']})
                layers.append((sheet, atlas))
            sequence = []
            for index in range(count):
                picture = Image.new('RGBA', (256, 256))
                for sheet, atlas in layers:
                    width, height = sheet['width'], sheet['height']
                    crop = sheet['crop']
                    assert crop[2] - crop[0] == width and crop[3] - crop[1] == height
                    layer = Image.new('RGBA', picture.size)
                    columns=sheet.get('line_length',count)
                    x,y=index%columns*width,index//columns*height
                    tile = atlas.crop((x,y,x+width,y+height))
                    layer.paste(tile, (crop[0], crop[1]))
                    picture = Image.alpha_composite(picture, layer)
                scale = BODY_SCALE if kind == 'body' else EFFECT_SCALE
                offset = (family.get('flight_body_anchor', 0) * 32 / manifest['scale']
                          * (BODY_SCALE - EFFECT_SCALE)) if kind == 'flight' else 0
                sequence.append(transformed(picture, scale, offset))
            parts[kind] = sequence
        flight = [Image.alpha_composite(im, parts['body'][i % len(parts['body'])])
                  for i, im in enumerate(parts['flight'])]
        for view, zoom in [('detail', DETAIL_ZOOM), ('flight', FLIGHT_ZOOM)]:
            sequences[key, view] = [display_sprite(im, manifest['scale'] * zoom) for im in flight]
        sequences[key, 'residue'] = [display_sprite(im, manifest['scale'] * FLIGHT_ZOOM)
                                     for im in parts.get('residue', [])]
        sprites = sequences[key, 'detail']
        bounds[key] = [min(sprite[1][0] for sprite in sprites), min(sprite[1][1] for sprite in sprites),
                       max(sprite[1][0] + sprite[0].width for sprite in sprites),
                       max(sprite[1][1] + sprite[0].height for sprite in sprites)]
    return recipes, sequences, sources, bounds, manifest_path


def make_board(recipes, bounds):
    base = Image.new('RGB', (W, H), '#101719')
    d = ImageDraw.Draw(base)
    for x in range(0, W, 40):
        d.line((x, 0, x, H), fill='#141c1f')
    for y in range(0, H, 40):
        d.line((0, y, W, y), fill='#141c1f')
    text(d, (48, 27), 'EXOTIC SPACE INDUSTRIES / REMEMBRANCE', 14, '#caa676', True)
    text(d, (44, 55), 'FLIGHT SIGNATURES', 58, '#ede9dd')
    text(d, (48, 125), 'BRASS. FACET. SIGNAL.', 16, '#89999d', True)
    text(d, (1323, 57), '11', 58, '#caa676')
    text(d, (1401, 66), 'DISTINCT', 14, '#b9c3c2', True)
    text(d, (1401, 87), 'FAMILIES', 14, '#b9c3c2', True)
    d.line((48, 159, 1552, 159), fill='#64716f')
    d.line((48, 159, 308, 159), fill='#caa676', width=3)
    cards = []
    for index in range(12):
        row, col = divmod(index, 4)
        x, y = 48 + col * 380, 182 + row * 372
        pale = (row + col) % 2 == 0 and index < 11
        bg = (222, 219, 207) if pale else (27, 38, 42)
        edge = (173, 173, 161) if pale else (57, 73, 76)
        ink = (39, 52, 55) if pale else (223, 230, 226)
        muted = (106, 116, 112) if pale else (114, 137, 140)
        d.rectangle((x, y, x + 363, y + 355), fill=bg, outline=edge)
        if index == 11:
            text(d, (x + 23, y + 25), 'BALLISTIC ARCHIVE / 011', 13, '#caa676', True)
            for line, word in enumerate(['GIVE', 'VELOCITY', 'A SIGNATURE.']):
                text(d, (x + 22, y + 110 + line * 40), word, 36, '#e6e4d8')
            d.line((x + 23, y + 304, x + 340, y + 304), fill='#536669')
            text(d, (x + 23, y + 322), 'ESIR / INDUSTRIAL + ANOMALOUS', 11, '#96aaa9', True)
            continue
        key = ORDER[index]
        accent = tuple(round(c * (185 if pale else 255)) for c in recipes[key]['color'])
        d.rectangle((x + 15, y + 18, x + 18, y + 42), fill=accent)
        text(d, (x + 31, y + 15), key.upper(), 23, ink)
        text(d, (x + 18, y + 49), CAPTIONS[key], 11, muted, True)
        d.line((x + 18, y + 70, x + 345, y + 70), fill=edge)
        text(d, (x + 18, y + 80), f'DETAIL / {DETAIL_ZOOM:g}x', 11, muted, True)
        d.line((x + 18, y + 270, x + 345, y + 270), fill=edge)
        text(d, (x + 18, y + 277), f'FLIGHT / {FLIGHT_ZOOM:g}x', 11, muted, True)
        d.line((x + 317, y + 282, x + 342, y + 282), fill=muted)
        d.line((x + 338, y + 279, x + 342, y + 282, x + 338, y + 285), fill=muted)
        text(d, (x + 18, y + 337), f'{index + 1:02d} / BALLISTIC STUDY', 11, muted, True)
        left, top, right, bottom = bounds[key]
        # Center the whole body/wake silhouette, retaining its origin internally.
        cx, cy = x + 182 - (left + right) / 2, y + 180 - (top + bottom) / 2
        assert right - left <= 320 and bottom - top <= 164, (key, bounds[key])
        cards.append({'key': key, 'x': x, 'y': y, 'cx': cx, 'cy': cy,
                      'phase': index * 8, 'bounds': bounds[key]})
    text(d, (48, 1315), 'ULTRA / ELEVEN ROUNDS / DISTINCT TRAILS', 14, '#bfc9c5', True)
    text(d, (855, 1315), f'DETAIL {DETAIL_ZOOM:g}x / FLIGHT {FLIGHT_ZOOM:g}x / {SLOW:g}x SLOW MOTION', 14, '#899c9d', True)
    return base, cards


def compose(t, base, cards, sequences):
    frame = base.copy()
    for card in cards:
        key = card['key']
        tick = t * 60 / SLOW + card['phase']
        pose = math.floor(tick) % len(sequences[key, 'detail'])
        paste(frame, sequences[key, 'detail'][pose], (card['cx'], card['cy']))
        # Clip only the traveling demonstration to its own strip. The separate
        # detail view always retains the complete uncropped sprite silhouette.
        strip_box = (card['x'] + 18, card['y'] + 290, card['x'] + 345, card['y'] + 335)
        strip = frame.crop(strip_box)
        # One new round every 40 display ticks: three complete passes per loop.
        for shot in range(math.floor(tick / 40) - 1, math.floor(tick / 40) + 1):
            age = tick - shot * 40
            if not 0 <= age <= 60:
                continue
            for emission in range(0, math.floor(age) + 1, 8):
                decay = age - emission
                residue = sequences[key, 'residue']
                if residue and decay < 12:
                    paste(strip, residue[math.floor(decay)], (-64 + emission * 12, 22),
                          opacity=min(1., (12 - decay) / 10))
            paste(strip, sequences[key, 'flight'][math.floor(age) % len(sequences[key, 'flight'])], (-64 + age * 12, 22))
        frame.paste(strip, strip_box[:2])
    return frame


def run(output, poster_only=False, bounded=False):
    output.mkdir(parents=True, exist_ok=True)
    recipes, sequences, sources, bounds, manifest_path = load_sprites()
    # Travel enters and leaves horizontally; preserve the complete vertical
    # silhouette inside the 45-pixel demonstration strip at every native pose.
    for key in ORDER:
        for kind in ['flight','residue']:
            for sprite in sequences[key,kind]:
                if sprite:
                    image,offset=sprite
                    assert offset[1]>=-22 and offset[1]+image.height<=23, (key,kind,offset,image.size)
    base, cards = make_board(recipes, bounds)
    compose(.55, base, cards, sequences).save(output / 'poster.png')
    if poster_only:
        print(json.dumps({'poster': str(output / 'poster.png'), 'families': len(cards), 'detail_bounds': bounds}))
        return
    count=192 if bounded else COUNT
    # A brief archive-card pause separates demonstrations with independent loop
    # lengths. It is an editorial restart, never a retiming of shipping sprites.
    frames = [base.copy() if bounded and (i<6 or i>=count-6) else
              compose(max(0,i-6) / FPS if bounded else i/FPS,base,cards,sequences) for i in range(count)]
    if not bounded:
        assert frames[0].tobytes() == compose(count / FPS, base, cards, sequences).tobytes(), 'Loop discontinuity'
    else:
        assert frames[0].tobytes()==frames[-1].tobytes()
        restart=Image.new('RGB',(W*3,H*2))
        for cell,index in enumerate([count-7,count-6,count-1,0,5,6]):
            restart.paste(frames[index],(cell%3*W,cell//3*H))
        restart.resize((1920,1088),Image.Resampling.LANCZOS).save(output/'restart-review.png')
    durations = [round((i + 1) * 1000 / FPS) - round(i * 1000 / FPS) for i in range(count)]
    destination = output / 'ESIR-Flight-Signatures.webp'
    attempts = []
    for lossless, quality in [(True, 100), (False, 92), (False, 86), (False, 78)]:
        frames[0].save(destination, save_all=True, append_images=frames[1:], duration=durations,
                      loop=0, lossless=lossless, quality=quality, method=6, minimize_size=True, allow_mixed=False)
        attempts.append({'lossless': lossless, 'quality': quality, 'bytes': destination.stat().st_size})
        if destination.stat().st_size <= 10_000_000:
            break
    assert destination.stat().st_size <= 10_000_000
    decoded_durations, hashes = [], set()
    regions = {key: set() for key in ORDER}
    with Image.open(destination) as check:
        assert check.is_animated and check.n_frames > 1 and check.info['loop'] == 0
        assert check.size == (W, H)
        for index in range(check.n_frames):
            check.seek(index)
            check.load()
            decoded_durations.append(check.info['duration'])
            decoded = check.convert('RGB')
            hashes.add(hashlib.sha256(decoded.tobytes()).hexdigest())
            for card in cards:
                region = decoded.crop((card['x'] + 18, card['y'] + 97, card['x'] + 345, card['y'] + 335))
                regions[card['key']].add(hashlib.sha256(region.tobytes()).hexdigest())
            if index == check.n_frames // 2:
                decoded.save(output / 'encoded-sample.png')
        frame_count = check.n_frames
    assert sum(decoded_durations) == round(count/FPS*1000)
    assert min(map(len, regions.values())) > 24
    assert all(sha(REPO / source['path']) == source['sha256'] for source in sources)
    report = {
        'passed': True, 'file': destination.name, 'bytes': destination.stat().st_size,
        'dimensions': [W, H], 'duration_ms': sum(decoded_durations), 'loop': 0,
        'encoded_frames': frame_count, 'unique_frames': len(hashes),
        'families': ORDER, 'unique_family_frames': {key: len(value) for key, value in regions.items()},
        'body_scale': BODY_SCALE, 'effect_scale': EFFECT_SCALE,
        'detail_zoom': DETAIL_ZOOM, 'flight_zoom': FLIGHT_ZOOM, 'slow_motion': SLOW,
        'native_game_capture': False, 'travel_illustrative': True,
        'seamless_composition_verified': not bounded, 'sources_unchanged': True,
        'restart_mode':'archive-card pause' if bounded else 'continuous composition loop',
        'native_loop_frames':{key:len(sequences[key,'detail']) for key in ORDER},
        'source_manifest': manifest_path.relative_to(REPO).as_posix(), 'source_manifest_sha256': sha(manifest_path),
        'source_files': sources, 'attempts': attempts, 'sha256': sha(destination),
    }
    (output / 'receipt.json').write_text(json.dumps(report, indent=2) + '\n')
    print(json.dumps({key: report[key] for key in ['passed', 'bytes', 'dimensions', 'duration_ms',
                                                  'encoded_frames', 'unique_frames', 'unique_family_frames', 'attempts']}), flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--poster-only', action='store_true')
    parser.add_argument('--source', type=Path, default=SOURCE)
    parser.add_argument('--sprites', type=Path, default=SHIPPING)
    args = parser.parse_args()
    SOURCE, SHIPPING = args.source.resolve(), args.sprites.resolve()
    revision=json.loads((SOURCE/'packed/manifest.json').read_text()).get('presentation_revision')
    if revision in {'vivid-r1','nexus-native-r1'}:
        CAPTIONS.update(arc='VIOLENT CORONA / BRANCHING DISCHARGE',
            oxyfluoride='WHITE-HOT COMBUSTION / CINDERS',hexafluoride='MINT CHEMICAL CURLS / SHARP FRAGMENTS',
            corrosive='REACTIVE VAPOR / CAUSTIC BILLOWS',neutron='PULSED IONIZATION / PAIRED STREAKS',
            morphium='ORBITING FACETS / VIOLET CHIPS',cryo='TRAILING ICE / TUMBLING SPLINTERS')
    if revision=='nexus-native-r1':
        DETAIL_ZOOM,FLIGHT_ZOOM=4.5,1.25
        CAPTIONS.update(compound='SHOULDERED PENETRATOR / PAIRED CHIPS',
            arc='ROOTED DISCHARGE / FRACTURED LEADERS',
            oxyfluoride='ALTERNATING COMBUSTION / LATE CINDERS',
            hexafluoride='CURLING CHEMICAL VAPOR / MINT FLAKES',
            corrosive='ROLLING CAUSTIC VAPOR / OLIVE BILLOWS',
            neutron='ENERGY CORE / IONIZATION PACKETS',
            morphium='OPPOSED SHEAR / VIOLET FACETS',
            cryo='SHATTERED ICE / SPLINTERS AND PLATES')
    run(args.output.resolve(), args.poster_only,bounded=revision=='nexus-native-r1')
