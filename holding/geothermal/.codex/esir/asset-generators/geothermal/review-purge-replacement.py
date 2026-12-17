"""Build immutable evidence for the independent chassis/head composition review.

This inventories pixels and creates contact sheets. It never approves appearance,
promotes media or overwrites raw frames. The body-under-trim witness remains exact.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
from PIL import Image, ImageDraw

digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--raw',type=Path,required=True)
parser.add_argument('--prepared',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args()
args.output.mkdir(parents=True,exist_ok=False)
prepared=json.loads((args.prepared/'prepared.json').read_text())
source=json.loads((args.raw/'replacement-source.json').read_text())
count=source['direction_count']; facings=list(prepared['head_shifts']);inventory=[]
for family,frames in [('base',8),('idle',count)]:
    manifest=args.raw/family/'factorio-preset-render-manifest.json'
    for role in ('Object','Shadow','ColorMask'):
        files=sorted((args.raw/family/role).glob('[0-9][0-9][0-9][0-9].png'))
        if role=='ColorMask' and family=='base':assert not files;continue
        assert len(files)==frames
        for path in files:
            with Image.open(path) as image:
                inventory.append({'family':family,'pass':role,'frame':int(path.stem),'size':list(image.size),
                    'bbox':image.getchannel('A').getbbox(),'sha256':digest(path)})
    data=json.loads(manifest.read_text())
    assert data['preflight']['passed']
    assert data['ortho_scale']==source['ortho_scale']

size=Image.open(args.raw/'base/Object/0001.png').size
pixels=size[0]/source['ortho_scale']
def compose(base,head):
    image=Image.new('RGBA',size)
    shift=tuple(round(value*pixels) for value in prepared['head_shifts'][facings[base]])
    for family,role,index,offset in [('base','Shadow',base,(0,0)),('idle','Shadow',head,shift),
        ('base','Object',base,(0,0)),('idle','Object',head,shift)]:
        with Image.open(args.raw/family/role/f'{index+1:04d}.png') as part:image.alpha_composite(part,dest=offset)
    return image

for page in range(math.ceil(count/16)):
    sheet=Image.new('RGB',(size[0]*4,(size[1]+24)*4),(35,38,42)); draw=ImageDraw.Draw(sheet)
    for slot in range(16):
        heading=page*16+slot
        if heading>=count:break
        base=math.floor(heading/count*8)
        tile=compose(base,heading)
        x=(slot%4)*size[0];y=(slot//4)*(size[1]+24)
        sheet.paste(tile,(x,y),tile);draw.text((x+8,y+size[1]+4),f'{facings[base]} / aim {heading}/{count}',fill='white')
    sheet.save(args.output/f'aim-{page}.png')

for base in range(8):
    sheet=Image.new('RGB',(size[0]*4,size[1]+24),(35,38,42));draw=ImageDraw.Draw(sheet)
    for slot in range(4):
        heading=(base*count//8+slot*count//4)%count
        tile=compose(base,heading);sheet.paste(tile,(size[0]*slot,0),tile)
        draw.text((size[0]*slot+8,size[1]+4),f'{facings[base]} / aim {heading}/{count}',fill='white')
    sheet.save(args.output/f'clearance-{base}.png')

record={'source_sha256':prepared['source_sha256'],'prepared_sha256':prepared['prepared_sha256'],
    'direction_count':count,'pilot':source['pilot'],'inventory':inventory,
    'views':[{'path':str(path),'sha256':digest(path)} for path in args.output.glob('*.png')],
    'appearance':'unverified','native_alignment':'unverified','mask':'Base composition deliberately omits optional trim'}
(args.output/'review-inventory.json').write_text(json.dumps(record,indent=2)+'\n')
print(json.dumps({'frames':len(inventory),'views':len(record['views']),'output':str(args.output)}))
