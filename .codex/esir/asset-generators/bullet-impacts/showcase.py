"""Compose the current Ultra impact atlases into a styled animated WebP."""
from pathlib import Path
import hashlib
import json
import math
import argparse
import importlib.util
from PIL import Image, ImageDraw, ImageFont

REPO = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--source', type=Path, default=REPO/'output/bullet-impacts/full-r1')
parser.add_argument('--sprites', type=Path, default=REPO/'../salvo-projectile-effects/salvo-projectile-effects/graphics/bullet-impacts')
parser.add_argument('--catalogue', type=Path, default=REPO/'output/bullet-impacts/full-r1/catalogue.json')
parser.add_argument('--flight-source', type=Path, help='Precede both hits with the matching flight animation.')
args = parser.parse_args()
HERE, SOURCE, SHIPPING = args.output.resolve(), args.source.resolve(), args.sprites.resolve()
HERE.mkdir(parents=True, exist_ok=True)
W, H, FPS, COUNT = 1600, 1120, 24, 120
ZOOM, SLOW = 6.5, 3
ORDER = ['firearm', 'piercing', 'uranium', 'compound', 'corrosive', 'cryo',
         'oxyfluoride', 'hexafluoride', 'arc', 'morphium', 'neutron']
CAPTIONS = {
    'firearm': 'AMBER CONTACT / METAL SPALL',
    'piercing': 'PUNCTURE / STEEL SPLINTERS',
    'uranium': 'HEAVY LUMINOUS FRAGMENTS',
    'compound': 'PAIRED CRYSTALLINE FRACTURE',
    'corrosive': 'CHEMICAL SPATTER / EVAPORATION',
    'cryo': 'ICE PLATES / COLD FRACTURE',
    'oxyfluoride': 'IGNITION / ORANGE CINDERS',
    'hexafluoride': 'BRITTLE PLATES / CHEMICAL WISP',
    'arc': 'SHORT CONTACT FORKS',
    'morphium': 'INWARD FACETS / COLLAPSE',
    'neutron': 'DARK PUNCTURE / ION NEEDLES',
}
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def font(size, mono=False):
    return ImageFont.truetype('C:/Windows/Fonts/'+('consola.ttf' if mono else 'bahnschrift.ttf'), size)
FONTS = {s: font(s) for s in [14, 16, 20, 23, 30, 36, 58]}
MONO = {s: font(s, True) for s in [11, 12, 13, 14, 16]}
def text(draw, xy, value, size, ink, mono=False):
    draw.text(xy, value, font=(MONO if mono else FONTS)[size], fill=ink)

manifest = json.loads((SOURCE/'packed/manifest.json').read_text())
flight_sequences=None
flight_inputs=[]
segment_seconds=4. if args.flight_source else 2.5
COUNT=round(segment_seconds*2*FPS)
if args.flight_source:
    tool=Path(__file__).resolve().parent.parent/'bullet-visuals/showcase.py'
    spec=importlib.util.spec_from_file_location('flight_showcase',tool)
    flight=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(flight)
    flight.SOURCE=args.flight_source.resolve()
    flight.SHIPPING=flight.SOURCE/'packed'
    ZOOM=3.75
    flight.DETAIL_ZOOM=flight.FLIGHT_ZOOM=ZOOM
    _,flight_sequences,flight_inputs,_,_=flight.load_sprites()
catalogue = json.loads(args.catalogue.read_text())
recipes = {f['key']: f for f in catalogue['families']}
families = {f['key']: f for f in manifest['families']}
if families['arc'].get('revision') in {'vivid-r1','nexus-native-r1'}:
    CAPTIONS['arc'] = 'LOCAL CORONA / BRANCHING DISCHARGE'
if families['arc'].get('revision')=='nexus-native-r1':
    CAPTIONS['arc'] = 'CONTACT TREE / ELECTRICAL AFTERSTROKES'
if manifest.get('revision')=='impact-coherence-r1':
    CAPTIONS.update(neutron='IONIZATION SNAP',corrosive='WET RUPTURE / OLIVE VAPOR',
        hexafluoride='MINT VAPOR FOLD',oxyfluoride='ROOTED IGNITION / CINDERS',
        compound='PAIRED SHOULDER FRACTURE',cryo='ICE PLATES / SPLINTERS',
        morphium='OPPOSED SHEAR / COLLAPSE')
assert set(ORDER) == set(families)
sequences, source_files = {}, []
for key in ORDER:
    for variant in ['a', 'b']:
        sheets = [next(s for s in families[key]['sheets'] if
            (s['tier'], s['variant'], s['role']) == ('standard', variant, role)) for role in ['base', 'glow']]
        images = []
        for sheet in sheets:
            path = SHIPPING/sheet['filename']
            assert sha(path) == sheet['sha256']
            source_files.append({'path': path.relative_to(REPO).as_posix(), 'sha256': sheet['sha256']})
            images.append(Image.open(path).convert('RGBA'))
        width, height = sheets[0]['width'], sheets[0]['height']
        sequence = []
        assert sheets[0]['frames']==sheets[1]['frames']
        for frame in range(sheets[0]['frames']):
            x, y = frame % 6*width, frame//6*height
            tile = Image.alpha_composite(*[im.crop((x,y,x+width,y+height)) for im in images])
            # Native export scale is 0.5. Display enlargement affects the preview only.
            tile = tile.resize((round(width*.5*ZOOM), round(height*.5*ZOOM)), Image.Resampling.LANCZOS)
            sequence.append(tile)
        sequences[key, variant] = sequence

base = Image.new('RGB', (W,H), '#101719')
d = ImageDraw.Draw(base)
# Quiet drafting grid, cut by generous margins and the warm title rule.
for x in range(0,W,40): d.line((x,0,x,H), fill='#141c1f')
for y in range(0,H,40): d.line((0,y,W,y), fill='#141c1f')
text(d,(48,27),'EXOTIC SPACE INDUSTRIES / REMEMBRANCE',14,'#caa676',True)
text(d,(44,55),'FLIGHT TO CONTACT' if flight_sequences else 'IMPACT SIGNATURES',58,'#ede9dd')
text(d,(48,125),'METAL. CHEMISTRY. ANOMALY.',16,'#89999d',True)
text(d,(1323,57),'11',58,'#caa676')
text(d,(1401,66),'DISTINCT',14,'#b9c3c2',True)
text(d,(1401,87),'FAMILIES',14,'#b9c3c2',True)
d.line((48,159,1552,159),fill='#64716f',width=1)
d.line((48,159,308,159),fill='#caa676',width=3)

cards=[]
for index in range(12):
    row,col=divmod(index,4)
    x,y=48+col*380,182+row*292
    pale=(row+col)%2==0 and index<11
    bg=(222,219,207) if pale else (27,38,42)
    edge=(173,173,161) if pale else (57,73,76)
    ink=(39,52,55) if pale else (223,230,226)
    muted=(106,116,112) if pale else (114,137,140)
    d.rectangle((x,y,x+363,y+275),fill=bg,outline=edge,width=1)
    if index==11:
        text(d,(x+23,y+25),'CONTACT ARCHIVE / 011',13,'#caa676',True)
        for line, word in enumerate(['MATTER', 'REMEMBERS', 'THE HIT.']):
            text(d,(x+22,y+70+line*40),word,36,'#e6e4d8')
        d.line((x+23,y+224,x+340,y+224),fill='#536669',width=1)
        text(d,(x+23,y+242),'ESIR / INDUSTRIAL + ANOMALOUS',11,'#96aaa9',True)
        continue
    key=ORDER[index]
    accent=tuple(round(c*(185 if pale else 255)) for c in recipes[key]['color'])
    d.rectangle((x+15,y+18,x+18,y+42),fill=accent)
    text(d,(x+31,y+15),key.upper(),23,ink)
    text(d,(x+18,y+49),CAPTIONS[key],11,muted,True)
    d.line((x+18,y+70,x+345,y+70),fill=edge,width=1)
    # Four short datum marks frame each contact without a drawn effect outline.
    cx,cy=x+182,y+168
    for dx in [-141,141]: d.line((cx+dx,cy-5,cx+dx,cy+5),fill=edge)
    for dy in [-77,77]: d.line((cx-5,cy+dy,cx+5,cy+dy),fill=edge)
    text(d,(x+18,y+252),f'{index+1:02d} / CONTACT STUDY',11,muted,True)
    cards.append({'key':key,'x':x,'y':y,'cx':cx,'cy':cy,'accent':accent,'muted':muted,
                  'delay':.10+col*.05+row*.09})

text(d,(48,1075),'ULTRA / STANDARD EFFECTS / TWO VARIATIONS',14,'#bfc9c5',True)
text(d,(855,1075),f'{ZOOM:g}x DISPLAY SCALE / 3x SLOW MOTION / LOOP',14,'#899c9d',True)

def compose(t, showcase=False):
    frame=base.copy();draw=ImageDraw.Draw(frame)
    variant='a' if t<segment_seconds else 'b'
    for card in cards:
        phase=t%segment_seconds-card['delay']-(.9 if flight_sequences else 0)
        if showcase: phase=.24
        idx=math.floor(phase*60/SLOW)
        active=0<=idx<len(sequences[card['key'],variant])
        if flight_sequences and -.9<=phase<0:
            poses=flight_sequences[card['key'],'flight']
            sprite=poses[math.floor((phase+.9)*60/SLOW)%len(poses)]
            # Crop at the transit window, including the tail entering the card.
            region=(card['x']+18,card['y']+74,card['x']+345,card['y']+240)
            window=frame.crop(region)
            flight.paste(window,sprite,(card['cx']-region[0]+phase*176,card['cy']-region[1]))
            frame.paste(window,region[:2])
        text(draw,(card['x']+332,card['y']+23),variant.upper(),12,
            card['accent'] if active else card['muted'],True)
        if active:
            sprite=sequences[card['key'],variant][idx]
            frame.paste(sprite,(card['cx']-sprite.width//2,card['cy']-sprite.height//2),sprite)
    return frame

# A readable still is retained for inspection; the deliverable is animated.
compose(.5,showcase=True).save(HERE/'poster.png')
frames=[compose(i/FPS) for i in range(COUNT)]
durations=[round((i+1)*1000/FPS)-round(i*1000/FPS) for i in range(COUNT)]
out=HERE/('ESIR-Flight-to-Contact.webp' if flight_sequences else 'ESIR-Impact-Signatures.webp')
attempts=[]
for lossless,quality in [(True,100),(False,92),(False,86),(False,78)]:
    frames[0].save(out,save_all=True,append_images=frames[1:],duration=durations,loop=0,
        lossless=lossless,quality=quality,method=6,minimize_size=True,allow_mixed=False)
    attempts.append({'lossless':lossless,'quality':quality,'bytes':out.stat().st_size})
    if out.stat().st_size<=10_000_000:break
assert out.stat().st_size<=10_000_000
durations_read=[];hashes=set()
with Image.open(out) as check:
    assert check.is_animated and check.n_frames>1 and check.info['loop']==0
    for i in range(check.n_frames):
        check.seek(i);check.load()
        durations_read.append(check.info['duration'])
        hashes.add(hashlib.sha256(check.convert('RGB').tobytes()).hexdigest())
    assert check.size==(W,H) and sum(durations_read)==round(segment_seconds*2000) and len(hashes)>24
    count=check.n_frames
assert all(sha(REPO/row['path'])==row['sha256'] for row in source_files+flight_inputs)
report={'passed':True,'file':out.name,'bytes':out.stat().st_size,'dimensions':[W,H],
    'duration_ms':sum(durations_read),'encoded_frames':count,'unique_frames':len(hashes),'loop':0,
    'families':ORDER,'tier':'standard','variants':['a','b'],'display_scale':ZOOM,'slow_motion':SLOW,
    'native_game_capture':False,'sources_unchanged':True,'attempts':attempts,
    'sha256':sha(out),'source_files':source_files+flight_inputs}
(HERE/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({k:report[k] for k in ['passed','bytes','dimensions','duration_ms','encoded_frames','unique_frames','attempts']}),flush=True)
