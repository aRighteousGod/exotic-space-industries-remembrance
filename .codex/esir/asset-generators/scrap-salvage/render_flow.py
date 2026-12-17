"""Source-grounded ESIR scrap flow poster. Generates a new diagram, not game art."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse, hashlib, json, math, re

ROOT = Path(__file__).resolve().parents[4]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',required=True,type=Path,help='Existing registered artifact directory')
OUT=parser.parse_args().output.resolve()
assert OUT.is_dir(), 'Register the output directory before rendering.'
PACK = ROOT / 'exotic-space-industries-remembrance'
ICONS = ROOT / 'exotic-space-industries-remembrance-graphics-6/graphics/icons/scrap-salvage'
W, H = 4800, 11820
BG = '#0b1119'
PANEL = '#101b27'
CARD = '#172536'
INK = '#edf4fa'
MUTED = '#9eafbf'
LINE = '#344b60'
CYAN = '#69d9ed'
GOLD = '#ecc66d'
GREEN = '#91d68c'
ORANGE = '#f3a05b'
VIOLET = '#c6a5ee'
RED = '#ee8986'
im = Image.new('RGB', (W,H), BG)
d = ImageDraw.Draw(im)
fonts = {}
seen = set()
edges = []
text_bounds = []
source_files = [PACK/'lib/scrap-salvage-config.lua',
                PACK/'prototypes/planet-fulgora/scrap-salvage.lua',
                PACK/'prototypes/planet-fulgora/scrap-utilities.lua',
                PACK/'locale/en/scrap-salvage.cfg',Path(__file__).resolve(),
                PACK/'prototypes/planet-fulgora/holmium-processing.lua',
                PACK/'locale/en/holmium-refining.cfg']

def font(size, bold=False):
    key = (size,bold)
    if key not in fonts:
        fonts[key] = ImageFont.truetype('C:/Windows/Fonts/'+('segoeuib.ttf' if bold else 'segoeui.ttf'), size)
    return fonts[key]

def text(x,y,s,size=32,color=INK,bold=False,anchor=None):
    f=font(size,bold)
    b=d.textbbox((x,y),s,font=f,anchor=anchor)
    assert b[0]>=0 and b[1]>=0 and b[2]<=W and b[3]<=H,(s,b)
    text_bounds.append({'text':s,'box':b})
    d.text((x,y),s,font=f,fill=color,anchor=anchor)

def wrap(s,width,size=36,bold=False):
    lines=[]
    for paragraph in s.split('\n'):
        row=''
        for word in paragraph.split():
            candidate=(row+' '+word).strip()
            if d.textlength(candidate,font=font(size,bold))>width and row:
                lines.append(row); row=word
            else: row=candidate
        lines.append(row)
    return lines

def para(x,y,s,width,size=32,color=INK,bold=False,leading=None):
    lead=leading or round(size*1.28)
    lines=wrap(s,width,size,bold)
    for i,line in enumerate(lines): text(x,y+i*lead,line,size,color,bold)
    return len(lines)*lead

def rect(x,y,w,h,fill=CARD,outline=LINE,r=18,width=3):
    d.rounded_rectangle((x,y,x+w,y+h),r,fill=fill,outline=outline,width=width)

def pill(x,y,label,color=CYAN,size=27):
    w=d.textlength(label,font=font(size,True))+34
    rect(x,y,w,48,fill=PANEL,outline=color,r=13,width=2)
    text(x+17,y+4,label,size,color,True)
    return w

def icon(slug,x,y,size=112):
    path=ICONS/(slug+'.png')
    assert path.exists(),path
    src=Image.open(path).convert('RGBA')
    # First square is the full-resolution frame of the existing mip strip.
    src=src.crop((0,0,src.height,src.height)).resize((size,size),Image.Resampling.LANCZOS)
    im.paste(src,(int(x),int(y)),src)
    if slug!='reclamation-furnace': seen.add(slug)

def card(x,y,w,h,title,slug=None,note=None,color=CYAN,number=None):
    rect(x,y,w,h,outline=color,width=3)
    d.rounded_rectangle((x,y,x+9,y+h),4,fill=color)
    tx=x+24
    if slug:
        icon(slug,x+20,y+(h-112)/2);tx=x+151
    size=36
    rows=wrap(title,w-(tx-x)-24,size,True)
    while len(rows)>2:
        size-=1;rows=wrap(title,w-(tx-x)-24,size,True)
    lead=size+7
    ty=y+16 if note else y+(h-len(rows)*lead)/2-2
    for j,row in enumerate(rows): text(tx,ty+j*lead,row,size,INK,True)
    if note: text(tx,y+h-43,note,27,color)
    return (x,y,w,h)

def output(x,y,w,h,title,body,color=CYAN):
    rect(x,y,w,h,fill='#13232d',outline=color,width=2)
    text(x+24,y+13,title,34,color,True)
    end=y+61+para(x+24,y+61,body,w-48,31,INK,leading=39)
    assert end<=y+h+2,(title,end,y+h)
    return (x,y,w,h)

def arrow(points,color=CYAN,width=5,dashed=False,head=True):
    pts=[(round(x),round(y)) for x,y in points]
    if dashed:
        for a,b in zip(pts,pts[1:]):
            dist=math.dist(a,b)
            for start in range(0,max(1,int(dist)),24):
                end=min(start+13,dist)
                q=lambda t:(a[0]+(b[0]-a[0])*t/dist,a[1]+(b[1]-a[1])*t/dist)
                if dist:d.line((q(start),q(end)),fill=color,width=width)
    else:d.line(pts,fill=color,width=width,joint='curve')
    if head:
        a,b=pts[-2:];angle=math.atan2(b[1]-a[1],b[0]-a[0]); length=19
        poly=[b,(b[0]-length*math.cos(angle-.48),b[1]-length*math.sin(angle-.48)),
              (b[0]-length*math.cos(angle+.48),b[1]-length*math.sin(angle+.48))]
        d.polygon(poly,fill=color)
    edges.append({'points':pts,'dashed':dashed})

def between(a,b,label='',below='',color=CYAN):
    x1=a[0]+a[2];x2=b[0];y1=a[1]+a[3]/2;y2=b[1]+b[3]/2
    arrow([(x1+7,y1),(x2-9,y2)],color)
    mx=(x1+x2)/2
    if label:text(mx,y1-59,label,29,color,True,'mt')
    if below:text(mx,y1+24,below,25,MUTED,False,'mt')

def section(y,number,title,subtitle):
    pill(130,y,number,GOLD,30)
    text(235,y-6,title,52,INK,True)
    text(235,y+62,subtitle,30,MUTED)

def source_feed(y):
    d.ellipse((56,y-7,70,y+7),fill=GOLD)
    arrow([(63,y),(140,y)],GOLD,4)

# Fine technical grid; deliberately quiet behind the routing.
for x in range(0,W,80):d.line((x,0,x,H),fill='#0e1722',width=1)
for y in range(0,H,80):d.line((0,y,W,y),fill='#0e1722',width=1)
text(130,65,'SCRAP → INDUSTRY',106,INK,True)
text(135,200,'EXOTIC SPACE INDUSTRIES: REMEMBRANCE  /  COMPLEX SCRAP SYSTEM',37,GOLD,True)
text(135,252,'Every salvage route, its processing machine, and the material it returns.',35,MUTED)

sources=[(150,'FULGORA SCRAP','Recycler'),(1300,'SCRAP ASTEROID','Space crusher · basic'),(2450,'SCRAP ASTEROID','Space crusher · advanced')]
for x,title,machine in sources:
    output(x,335,900,119,title,machine,GOLD)
    arrow([(x+450,454),(x+450,485)],GOLD,4)
rect(150,490,3200,102,outline=GOLD)
text(1750,502,'100% MAIN POOL  →  ONE SALVAGE ITEM PER BASE CRAFT',38,GOLD,True,'mt')
text(1750,550,'Badges: Fulgora / basic asteroid / advanced asteroid chances; — = absent.',28,MUTED,False,'mt')
output(3590,335,1060,257,'EXTRA ASTEROID ROLLS · BASIC / ADVANCED',
       'Returned scrap chunk: 20% / 5%\nWorm-torn relay core: 2% / 4%\nIndependent bonuses, additional to the main item.\nNeodymium must follow magnet-core recovery (N).',CYAN)
arrow([(150,540),(63,540),(63,3985)],GOLD,4,head=False)

# Machinery: five colored parents fan out into seven shared subassemblies.
rect(110,625,4580,1470,fill=PANEL,outline=LINE,width=2)
section(645,'01','MACHINERY → COMPONENTS','Outer machines give ALL three children, one each. Both stages: Recycler can upgrade quality; hand preserves quality and is 4× slower.')
text(150,760,'BROKEN MACHINERY · 32% OF EACH MAIN POOL',29,GOLD,True)
text(1380,760,'SHARED SUBASSEMBLIES',29,CYAN,True)
text(2620,760,'RECOVERED INTERMEDIATES · ROUNDED AVERAGES PER SUBASSEMBLY',29,CYAN,True)
outer=[
 ('seized-drive-unit','Seized drive unit','15 / 20.217 / — %',['gear-cassette','winding-pack','structural-cage'],GOLD),
 ('burnt-storm-regulator','Burnt storm regulator','8 / 10.783 / 15.5 %',['power-cradle','winding-pack','structural-cage'],ORANGE),
 ('crushed-control-cabinet','Crushed control cabinet','6 / — / 11.625 %',['logic-rack','winding-pack','structural-cage'],VIOLET),
 ('buckled-traverse-carriage','Buckled traverse carriage','2 / — / 3.875 %',['gear-cassette','lattice-cartridge','structural-cage'],GREEN),
 ('stalled-pneumatic-controller','Stalled pneumatic controller','1 / 1 / 1 %',['pressure-sequencer','gear-cassette','winding-pack'],RED),
]
inner=[
 ('gear-cassette','Gear cassette','MECHANICAL PARTS  [M]','1.034 each: iron, copper and steel mechanical parts.'),
 ('winding-pack','Winding pack','CONDUCTORS','0.177 copper cable + 0.177 insulated wire.'),
 ('power-cradle','Power cradle','POWER COMPONENTS','1.33 batteries + 0.665 electron tubes.'),
 ('logic-rack','Logic rack','ELECTRONICS','1.773 electronic circuits + 1.33 advanced circuits\n+ 0.333 electronic parts + 0.887 module parts.'),
 ('structural-cage','Structural cage','STRUCTURAL MATERIALS  [M]','0.343 iron beams + 0.257 copper beams + 0.172 steel beams\n+ 0.215 iron scrap + 0.172 steel scrap + 0.429 concrete.'),
 ('lattice-cartridge','Lattice cartridge','LIGHTWEIGHT STRUCTURE','0.333 low-density structures.'),
 ('pressure-sequencer','Pressure sequencer','RARE STEAM COMPONENTS','1 steam soul + 1 steam calculator, both guaranteed.'),
]
inner_pos={s:(1380,825+i*174,800,148) for i,(s,*_) in enumerate(inner)}
for i,(slug,name,chance,children,col) in enumerate(outer):
    y=835+i*236;cy=y+88
    source_feed(cy)
    for child in children:
        target=inner_pos[child];ty=target[1]+74+(i-2)*13
        bx=940+i*65
        arrow([(850,cy),(bx,cy),(bx,ty),(1370,ty)],col,5)
    card(150,y,700,176,name,slug,chance,col)
for i,(slug,name,title,body) in enumerate(inner):
    x,y,w,h=inner_pos[slug]
    a=card(x,y,w,h,name,slug,color=CYAN)
    b=output(2620,y,2010,h,title,body,CYAN)
    between(a,b,'Recycler / hand',color=CYAN)
text(155,2030,'Drive: +1.5% magnet core (N). Every outer machine: +20% / +10% secondary finds (S).',29,GOLD)
text(3200,2030,'Crossing lines are not junctions.',28,MUTED)

# Utility recovery: distinct machine steps; quantities are batch sizes.
rect(110,2130,4580,2060,fill=PANEL,outline=LINE,width=2)
section(2150,'02','UTILITY SALVAGE → RESOURCES','Only the outer carriers dismantle. Their contents require the indicated machine. All amounts are before productivity.')
rows=[
 ('fractured-field-assembly','Fractured field assembly','1 / — / 4 %','ceramic-field-segments','Ceramic field segments',VIOLET),
 ('sealed-coolant-cassette','Sealed coolant cassette','12 / 12 / 9 %','saturated-ceramic-wick','Saturated ceramic wick',CYAN),
 ('ruptured-insulation-pack','Ruptured insulation pack','10 / 10 / 10 %','waterlogged-mineral-felt','Waterlogged mineral felt',GREEN),
 ('damaged-cold-store-cartridge','Damaged cold-store cartridge','8 / 8 / 8 %','frozen-core','Frozen core · honeycomb',CYAN),
 ('clogged-fuel-filter-drum','Clogged fuel-filter drum','8 / 9 / 8 %','pitch-soaked-filter-cake','Pitch-soaked filter cake',ORANGE),
 ('sealed-reserve-fuel-cartridge','Sealed reserve-fuel cartridge','4 / 4 / 4 %','degraded-fuel-charge','Degraded fuel charge',RED),
]
content={}
for i,(slug,name,chance,child,childname,col) in enumerate(rows):
    y=2290+i*260
    source_feed(y+83)
    a=card(150,y,700,166,name,slug,chance,col)
    b=card(1150,y,700,166,childname,child,'1 recovered per carrier',col)
    between(a,b,'Recycler / hand','1 → 1',col)
    content[child]=b

b=content['ceramic-field-segments']
c=card(2300,2290,780,166,'Magnetic fines','magnetic-fines','1 segment → 1 fines',VIOLET)
between(b,c,'Crusher','1 → 1',VIOLET)
e=output(3630,2290,1000,166,'HOLMIUM CONCENTRATE [H]','1 concentrate + 33% chance of 1 extra\n+ 2 dirty water',VIOLET)
between(c,e,'Purifier','2 fines + 2 water',VIOLET)
text(1160,2480,'N · Field dismantling: 15% chance of 1 damaged magnet core.',28,VIOLET)

e=output(2300,2550,1100,166,'WATER · COOLANT WICK','1 saturated ceramic wick → 12 water',CYAN)
between(content['saturated-ceramic-wick'],e,'Chemical plant',color=CYAN)
text(3635,2580,'WATER ROUTE A',35,CYAN,True)
text(3635,2635,'Direct release from a retained coolant wick.',29,MUTED)

e=output(2300,2810,1100,166,'WATER + REFRACTORY RUBBLE','10 mineral felt → 95.2 water + 1 rubble',GREEN)
between(content['waterlogged-mineral-felt'],e,'Chemical plant',color=GREEN)
card(3630,2810,1000,166,'Fused refractory rubble','fused-refractory-rubble','R · joins the sorting route below',GREEN)
arrow([(3405,2893),(3620,2893)],GREEN,4,dashed=True)

c=output(2300,3070,780,166,'ICE','2 frozen cores → 1 ice',CYAN)
between(content['frozen-core'],c,'Crusher','2 cores per batch',CYAN)
e=output(3630,3070,1000,166,'WATER · ICE MELTING','1 ice → 20 water',CYAN)
between(c,e,'Chemical plant',color=CYAN)
d.ellipse((2224,3147,2236,3159),fill=ORANGE)
arrow([(2230,3153),(2230,3280),(2280,3280)],ORANGE,4,dashed=True)
icon('iron-scrap',2295,3248,64)
text(2375,3254,'M · +25% chance of 1 iron scrap from the honeycomb backing',30,ORANGE)

c=output(2300,3330,780,166,'RESIDUAL OIL','1 filter cake → 4.5 residual oil',ORANGE)
between(content['pitch-soaked-filter-cake'],c,'Chemical plant',color=ORANGE)
e=output(3630,3330,1000,166,'SOLID FUEL · OIL RECOVERY','30 residual oil → 1 solid fuel',ORANGE)
between(c,e,'Chemical plant',color=ORANGE)

c=card(2300,3590,780,166,'Stabilized fuel cake','stabilized-fuel-cake','5 cakes from the stabilization batch',RED)
between(content['degraded-fuel-charge'],c,'Chemical plant','5 charges + 5 water',RED)
e=output(3630,3590,1000,166,'SOLID FUEL · COMPACTION','5 cakes → 2 fuel + 25% chance of 1 extra',RED)
between(c,e,'Assembler',color=RED)

source_feed(3933)
a=card(150,3850,700,166,'Fused refractory rubble','fused-refractory-rubble','25 / 25 / 25 %',GREEN)
b=output(1150,3850,1200,166,'STONE + SLAG','5 rubble → ≈1.279 stone + ≈1.023 slag\nExpected amounts; each has an extra-item roll.',GREEN)
between(a,b,'Crusher',color=GREEN)
text(2600,3860,'R · SHARED REFRACTORY RUBBLE',35,GREEN,True)
text(2600,3920,'Comes from the main pool AND the mineral-felt water route.',31,INK)
text(2600,3970,'The felt recipe’s rubble byproduct does not gain productivity.',29,MUTED)
text(150,4060,'S · Every utility carrier and each five-rubble sorting batch can also yield secondary finds. Follow section S below.',29,GOLD)
text(150,4120,'Crusher = Steam crusher / Crusher / Advanced crusher family. These utility recipes do not require the advanced machine.',29,MUTED)

# Bonus cores: repeated source identities avoid full-height crossing wires.
rect(110,4230,4580,590,fill=PANEL,outline=LINE,width=2)
section(4250,'N','DAMAGED MAGNET CORES → NEODYMIUM','Separate dismantling bonuses. Choose crushed neodymium OR magnet refurbishment.')
a=card(150,4370,750,150,'Seized drive unit','seized-drive-unit','Dismantling bonus: 1.5%',GOLD)
b=card(150,4570,750,150,'Fractured field assembly','fractured-field-assembly','Dismantling bonus: 15%',VIOLET)
c=card(1300,4470,760,180,'Damaged magnet core','damaged-magnet-core','Independent dismantling bonus',VIOLET)
arrow([(905,4445),(1080,4445),(1080,4530),(1290,4530)],GOLD,4,True)
arrow([(905,4645),(1120,4645),(1120,4590),(1290,4590)],VIOLET,4,True)
output(2520,4360,970,155,'CRUSHER','1 damaged core → 3 crushed neodymium\nRequires neodymium refining research.',VIOLET)
output(3650,4360,980,155,'CRUSHED NEODYMIUM','Continue through normal neodymium refining.',VIOLET)
arrow([(2067,4530),(2260,4530),(2260,4438),(2510,4438)],VIOLET)
arrow([(3495,4438),(3640,4438)],VIOLET)
output(2520,4580,970,190,'ASSEMBLER / ELECTRONICS ASSEMBLER','2 cores + 2 gold ingots + 25 insulated wire\n+ 1 high-energy crystal → 1 magnet',VIOLET)
output(3650,4580,980,190,'NEODYMIUM MAGNET','Requires neodymium magnet research.\nPreserves quality; no upgrade roll.',VIOLET)
arrow([(2067,4590),(2320,4590),(2320,4675),(2510,4675)],VIOLET)
arrow([(3495,4675),(3640,4675)],VIOLET)

# Reclamation and melting are deliberately different alternatives.
rect(110,4860,4580,1040,fill=PANEL,outline=LINE,width=2)
section(4880,'M','METAL RECOVERY → INGOTS','Direct reclamation sacrifices recovery for simplicity. Melting and casting is a separate route for sorted metals.')
inputs=[
 (5010,'Whole machinery · the five outer types','50% nominal metal credits + 1 slag',GOLD),
 (5195,'Subassemblies · the seven shared types','66% nominal metal credits',CYAN),
 (5380,'Sorted metal · scrap, beams and parts','75% nominal metal credits',ORANGE),
]
for y,title,note,col in inputs:
    a=card(150,y,1160,145,title,note=note,color=col)
    arrow([(1317,y+72),(1500+(y-5010)/10,y+72),(1500+(y-5010)/10,5267),(1820,5267)],col,5)
b=card(1830,5160,1120,215,'Reclamation furnace','reclamation-furnace','20 accepted feedstocks · utilities excluded',GOLD)
c=output(3520,5160,1110,215,'IRON / COPPER / STEEL INGOTS','Metal mix depends on the feedstock.\nWhole machinery also yields 1 slag.\nPreserves item quality; no upgrade rolls.',GOLD)
between(b,c,'Direct recovery',color=GOLD)
text(1850,5410,'Unlocked by holmium processing; manufactured on Fulgora, usable anywhere.',29,MUTED)
text(1850,5470,'Credits are fixed nominal metal contents. Reclaiming destroys useful components and rare finds.',28,MUTED)

a=card(150,5655,1020,160,'Sorted metal for remelting',note='Iron / steel scrap; Fe / Cu / steel beams + parts',color=ORANGE)
icon('iron-scrap',165,5825,60);icon('steel-scrap',235,5825,60)
b=output(1540,5655,1050,160,'ARC FURNACE OR PLASMA HEATER','1 scrap → 10 fluid · 1 beam → 20 fluid\n1 mechanical part → 5 fluid',ORANGE)
c=output(2850,5655,720,160,'MOLTEN METAL','Matching iron, copper or steel.',ORANGE)
e=output(4040,5655,590,160,'INGOTS','10 fluid → 1 ingot',ORANGE)
between(a,b,'Melt',color=ORANGE)
between(b,c,color=ORANGE)
between(c,e,'Caster',color=ORANGE)
text(355,5830,'Fluid remelting loses item quality. Scrap remelting gains no productivity or plasma ore bonus.',29,MUTED)

# Secondary finds use the current source mapping, with one lane color per find.
config=source_files[0].read_text(encoding='utf-8-sig')
locale=source_files[3].read_text(encoding='utf-8-sig').split('[item-name]',1)[1].split('[',1)[0]
names=dict(re.findall(r'^ei-([^=]+)=(.+)$',locale,re.M))
secondary=config.split('config.secondary_outputs = {',1)[1].split('\n}',1)[0]
find_rows=[]
for line in secondary.splitlines():
    match=re.search(r'\["([^"]+)"\]',line)
    if match:
        finds=re.findall(r'slug="([^"]+)",probability=([0-9.]+)',line)
        assert len(finds)==2
        find_rows.append((match[1],finds))
assert len(find_rows)==12
rect(110,5950,4580,2260,fill=PANEL,outline=LINE,width=2)
section(5970,'S','SECONDARY FINDS → MATERIAL RECOVERY','Existing primary contents remain intact. Independent 20% and 10% rolls can both succeed; each success gives one find.')
text(150,6095,'INITIAL SALVAGE · repeated identities from 01 / 02',28,GOLD,True)
text(1680,6095,'SIX SHARED FINDS',28,CYAN,True)
text(2910,6095,'PROCESSING BATCH',28,CYAN,True)
text(3950,6095,'USABLE MATERIAL',28,CYAN,True)
find_routes=[
 ('fused-contact-strips',ORANGE,'ARC / PLASMA MELTING','2 strips → 10 molten copper\n900°C · 0.5 s','COPPER INGOT','Caster: 10 molten copper\n→ 1 copper ingot'),
 ('scored-glass-scrap',CYAN,'ARC / PLASMA MELTING','2 scrap → 5 molten glass\n1 s','INDUSTRIAL GLASS','Caster: 5 molten glass\n→ 1 industrial glass'),
 ('cracked-ceramic-spacers',GREEN,'PURIFIER WASHING','2 spacers + 2 water\n2 s','CERAMIC','1 ceramic\n+ 2 dirty water'),
 ('carbonized-sealant',GOLD,'CHEMICAL RECOVERY','5 sealant + 5 water\n5 s','PLASTIC BAR','1 plastic bar\n+ 5 dirty water'),
 ('spent-carbon-media',VIOLET,'PURIFIER WASHING','2 media + 2 water\n2 s','ORDINARY CARBON','1 carbon\n+ 2 dirty water'),
 ('fouled-steel-mesh',INK,'RECYCLER SEPARATION','1 mesh\n0.5 s','STEEL SCRAP [M]','50%: 1 steel scrap → existing\nmelting / reclamation'),
]
find_positions={slug:(1680,6200+i*292,800,180,col) for i,(slug,col,*_) in enumerate(find_routes)}
for i,(source,finds) in enumerate(find_rows):
    y=6180+i*147
    for j,(slug,chance) in enumerate(finds):
        x2,y2,w2,h2,col=find_positions[slug]
        sy=y+42+j*43;ty=y2+45+i*7
        bus=1185+i*31+j*12
        arrow([(1017,sy),(bus,sy),(bus,ty),(x2-10,ty)],col,4,True)
        text(1030,sy-27,f'{float(chance)*100:g}%',23,col,True)
    card(150,y,860,126,names[source],source,'Per 5 rubble sorted' if source=='fused-refractory-rubble' else None,GOLD)
for slug,col,machine,batch,endpoint,result in find_routes:
    x,y,w,h,_=find_positions[slug]
    a=card(x,y,w,h,names[slug],slug,'50% steel recovery' if slug=='fouled-steel-mesh' else 'Guaranteed processing yield',col)
    b=output(2910,y,800,h,machine,batch,col)
    c=output(3950,y,680,h,endpoint,result,col)
    between(a,b,color=col);between(b,c,color=col)
text(1680,7970,'All six routes unlock with recycling. Casting keeps its existing research.',30,INK)
text(1680,8020,'No productivity on these recipes. Solid recovery supports quality; melting loses item quality.',28,MUTED)
text(1680,8070,'Dirty water joins existing treatment. No finds return a parent or refractory rubble.',28,MUTED)
text(150,8150,'Dashed colored routes = extra finds only. No reduction of primary materials. Crossings are not junctions.',29,GOLD)

# Holmium is a shared downstream industry in both acquisition modes.
rect(110,8270,4580,3140,fill=PANEL,outline=LINE,width=2)
section(8290,'H','HOLMIUM → REFINING AND REUSABLE FILTRATION','Geological ore keeps its identity. Scrap washing enters at concentrate [H], bypassing ore preparation and its 20% loss.')
a=output(150,8440,650,166,'HOLMIUM ORE','1 ore · unchanged source',VIOLET)
b=card(1200,8440,700,166,'Crushed ore','holmium-crushed-ore','1 crushed ore',VIOLET)
c=card(2300,8440,800,166,'Conditioned pulp','holmium-conditioned-pulp','10 pulp',GOLD)
e=card(3650,8440,980,166,'Concentrate [H]','holmium-concentrate','80% chance: 1 concentrate',VIOLET)
between(a,b,'Crusher','1 s',VIOLET)
between(b,c,'Chemical plant','10 water + 1 kerosene · 2 s',GOLD)
between(c,e,'Purifier','3 s',VIOLET)
text(3160,8645,'Flotation also returns 1 sand + 10 dirty water.',29,MUTED)
text(150,8700,'Ore preparation unlocks with recycling. All following recipes unlock with holmium processing.',31,GOLD)

a=card(150,8810,900,166,'Concentrate [H]','holmium-concentrate','4 concentrate per leach',VIOLET)
b=output(1500,8810,1100,166,'CHEMICAL LEACHING','8 sulfuric acid + 20 water\n10 s · no stone',VIOLET)
c=card(3150,8810,1480,166,'Crude holmium liquor [L]','holmium-crude-liquor','300 crude + 2 acidic water + 1 crushed slag',VIOLET)
between(a,b,'Chemical plant',color=VIOLET);between(b,c,color=VIOLET)
e=card(150,9160,900,166,'Conditioned concentrate','holmium-conditioned-concentrate','4 conditioned concentrate per leach',ORANGE)
arrow([(600,8983),(600,9148)],ORANGE)
text(660,9008,'Optional arc / plasma: 1 → 1 · 2 s',29,ORANGE,True)
text(660,9055,'Thermal preparation: +25% liquor',28,ORANGE)
b=output(1500,9160,1100,166,'CONDITIONED LEACHING','8 sulfuric acid + 20 water\n10 s · same reagent cost',ORANGE)
c=card(3150,9160,1480,166,'Crude holmium liquor [L]','holmium-crude-liquor','375 crude + 2 acidic water + 1 crushed slag',ORANGE)
between(e,b,'Chemical plant',color=ORANGE);between(b,c,color=ORANGE)

a=card(150,9460,900,166,'Crude liquor [L]','holmium-crude-liquor','120 crude per batch',VIOLET)
b=output(1500,9460,1100,166,'BASIC CLARIFICATION','Purifier · 10 s\nNo cartridge required',CYAN)
c=output(3150,9460,1480,166,'100 HOLMIUM SOLUTION','+ 20 dirty water\nRetains the holmium-solution recipe identity.',CYAN)
between(a,b,color=CYAN);between(b,c,color=CYAN)
a=card(150,9760,900,166,'Crude liquor [L]','holmium-crude-liquor','120 crude per batch',VIOLET)
b=output(1500,9760,1100,166,'CARTRIDGE FILTRATION','Purifier · 10 s\n+ 1 clean cartridge [C]',GREEN)
c=output(3150,9760,1480,166,'120 HOLMIUM SOLUTION','+ 1 fouled cartridge [F]\nFiltration: +20% solution recovery.',GREEN)
between(a,b,color=GREEN);between(b,c,color=GREEN)

text(150,10025,'CARTRIDGE LOOP · ordinary carbon, not carbon-fiber plate',31,GOLD,True)
a=output(150,10100,900,180,'CARTRIDGE MANUFACTURE','2 ceramic + 1 steel mechanical part\n+ 2 carbon · advanced crafting · 4 s',GREEN)
b=card(1500,10100,1100,180,'Clean cartridge [C]','holmium-filter-cartridge','1 cartridge enters filtration',GREEN)
c=card(3150,10100,1480,180,'Fouled cartridge [F]','holmium-fouled-cartridge','1 cartridge returns from filtration',ORANGE)
between(a,b,color=GREEN);between(b,c,'Filtration',color=GREEN)
e=output(1500,10420,1100,190,'STEAM REGENERATION','1 fouled cartridge + 1 carbon\n+ 100 steam at 165°C or hotter\nPurifier · 4 s → 1 clean + 9 dirty water',ORANGE)
arrow([(3890,10286),(3890,10515),(2610,10515)],ORANGE)
arrow([(2050,10410),(2050,10292)],GREEN)
text(150,10440,'Clean ↔ fouled, one cartridge at a time.',29,GREEN)
text(150,10490,'Steam and carbon are consumed each cycle.',29,MUTED)
text(150,10540,'No quality upgrades or productive cartridge copies.',29,MUTED)

rect(150,10720,2150,310,fill='#13232d',outline=VIOLET,width=2)
text(174,10733,'EXPECTED SOLUTION · BEFORE PRODUCTIVITY',34,VIOLET,True)
for index,row in enumerate([('Route','Per ore','Per concentrate'),('Basic','50','62.5'),('Filtration','60','75'),('Thermal','62.5','78.125'),('Both','75','93.75')]):
    for x,value in zip((174,930,1530),row):text(x,10781+index*39,value,31,INK,index==0)
output(2480,10720,2150,310,'REWARD COMPLEXITY',
       'Scrap concentrate starts 25% richer than ore.\n'
       'Thermal preparation and filtration multiply to +50%.\n'
       'Full scrap refining: +87.5% versus the prior washed-ore route.\n'
       'Only final clarification / filtration support productivity.\n'
       'Returned cartridges and clarification waste are excluded.',GOLD)
text(150,11100,'Wash waste, flotation waste and leach byproducts join existing treatment routes. New fluids are not barrelled.',30,MUTED)
text(150,11160,'Existing solution plants need rebuilding and new piping: final clarification now runs in a purifier.',30,INK)
text(150,11220,'Both research modes are supported. Trigger research now watches first concentrate; science mode keeps its research cost.',30,MUTED)
text(150,11280,'No new building or technology. Ore sources, acquisition pools and the twenty direct reclamation inputs are preserved.',30,MUTED)

# Compact legend and provenance.
d.line((130,11470,4670,11470),fill=LINE,width=3)
text(130,11510,'HOW TO READ THE MAP',34,GOLD,True)
text(130,11565,'Solid arrows = processing paths. Dashed arrows = bonus / byproduct paths. Matching N, R, M, S, H, L, C and F labels connect identities.',30,INK)
text(130,11615,'Decimals marked as averages are independent extra-item chances, never fractional physical stacks. Recipe quantities are before productivity.',30,INK)
text(130,11665,'Complex ESIR is the default. Original ESIR restores acquisition recipes; stored salvage and all processing routes remain available.',30,MUTED)
text(130,11730,'SOURCE: CURRENT ESIR RECIPE CONFIGURATION  ·  26 NOV 2026  ·  FACTORIO 2.1.25',27,MUTED,True)
text(4660,11730,'41 ITEMS + 2 FLUIDS  /  1 CONNECTED INDUSTRY',27,GOLD,True,'rt')

config=source_files[0].read_text(encoding='utf-8-sig')
old=config.split('config.items = {',1)[1].split('config.by_slug',1)[0]
utilities=config.split('config.utilities = {',1)[1].split('config.pool',1)[0]
holmium=config.split('config.holmium = {',1)[1].split('recipes={',1)[0]
expected=set(re.findall(r'slug="([^"]+)"',old+utilities))
expected.update(re.findall(r'"(holmium-[^"]+)"',holmium))
assert expected==seen,{'missing':sorted(expected-seen),'extra':sorted(seen-expected)}
assert len(expected)==43
file=OUT/'esir-scrap-recycling-flow.webp'
im.save(file,'WEBP',quality=93,method=6)
assert file.stat().st_size<=10_000_000,file.stat().st_size
with Image.open(file) as test:
    test.load();assert test.size==(W,H) and test.format=='WEBP'
preview=im.resize((1600,round(H/3)),Image.Resampling.LANCZOS)
preview.save(OUT/'overview.webp','WEBP',quality=88,method=6)
for label,box in [('machinery',(100,625,4700,2100)),('utilities',(100,2130,4700,4190)),('metals',(100,4230,4700,5900)),('secondary',(100,5950,4700,8210)),('holmium',(100,8270,4700,11410))]:
    part=im.crop(box)
    part.thumbnail((2300,1600),Image.Resampling.LANCZOS)
    part.save(OUT/(label+'-review.webp'),'WEBP',quality=92,method=6)
receipt={'artifact':file.name,'width':W,'height':H,'bytes':file.stat().st_size,
         'sha256':hashlib.sha256(file.read_bytes()).hexdigest(),'salvage_items':sorted(seen),
         'rendered_arrows':len(edges),'text_blocks':len(text_bounds),'all_text_inside_canvas':True,
         'size_limit_bytes':10_000_000,'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in source_files}}
(OUT/'diagram-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
print(json.dumps({k:v for k,v in receipt.items() if k not in ('sources','salvage_items')}))
