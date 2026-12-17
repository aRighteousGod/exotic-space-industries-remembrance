"""Build a self-contained comparison of an incoming round and three impact treatments."""
import argparse
import base64
import hashlib
import io
import json
import math
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
import coherence_pack
import nexus_pack
import showcase
import vivid_revision as common
from vivid_review import encoded_sheet, rgba_canvas


HERE = Path(__file__).resolve().parent


def review_strips(data,out):
    """Show the current round and both custom treatments with the same pivot."""
    destination=out/'contact-sheets'
    destination.mkdir(exist_ok=True)
    font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',15)
    title=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',22)
    cache={}
    def layer_frame(layer,index):
        key=layer['image']
        if key not in cache:
            raw=base64.b64decode(data['images'][key].split(',',1)[1])
            cache[key]=Image.open(io.BytesIO(raw)).convert('RGBA')
        w,h=layer['w'],layer['h']
        x=index%layer['columns']*w
        y=index//layer['columns']*h
        return cache[key].crop((x,y,x+w,y+h))
    def visible_layers(group,index,magnification):
        for layer in group['layers']:
            image=layer_frame(layer,index)
            scale=layer['scale']*magnification
            resized=image.resize((round(image.width*scale),round(image.height*scale)),Image.Resampling.LANCZOS)
            box=resized.getchannel('A').getbbox()
            if box:
                yield resized.crop(box),round(layer['x']*scale)+box[0],round(layer['y']*scale)+box[1]
    for key,family in data['families'].items():
        for tier in ('lean','standard'):
            slots=[(v,family['candidate'][tier+'-'+v]) for v in ('a','b') if tier+'-'+v in family['candidate']]
            if not slots:
                continue
            length=slots[0][1]['count']
            indices=sorted(set([0,2,4,round(length*.23),round(length*.40),round(length*.62),
                                max(0,length-7),max(0,length-3),length-1]))
            labels=['Flight','Previous · 4']+list(map(str,indices))
            # Measure the pixels after the same resampling used for display.
            # The flight column needs extra room behind its attachment. Impact
            # columns share one pivot and width so motion remains comparable.
            prepared={}
            horizontal=[[0,0],[0,0]]
            vertical={1:[0,0],4:[0,0]}
            for variant,group in slots:
                before=family['previous'][tier+'-'+variant]
                poses=[(family['flight'],2),(before,4)]+[(group,i) for i in indices]
                for col,(item,index) in enumerate(poses):
                    for zoom in (1,4):
                        layers=list(visible_layers(item,index,zoom))
                        prepared[variant,col,zoom]=layers
                        edges=horizontal[int(col>0)]
                        for image,x,y in layers:
                            edges[0]=max(edges[0],-x)
                            edges[1]=max(edges[1],x+image.width)
                            vertical[zoom][0]=max(vertical[zoom][0],-y)
                            vertical[zoom][1]=max(vertical[zoom][1],y+image.height)
            flight_pivot=max(112,horizontal[0][0]+6)
            flight_width=max(148,flight_pivot+horizontal[0][1]+7)
            impact_pivot=max(74,max(horizontal[1])+6)
            impact_width=impact_pivot*2+1
            centers={1:max(28,vertical[1][0]+5)}
            centers[4]=max(87,centers[1]+vertical[1][1]+vertical[4][0]+8)
            row_height=max(132,centers[4]+vertical[4][1]+7)
            offsets=[108]+[108+flight_width+i*impact_width for i in range(len(labels)-1)]
            board=Image.new('RGB',(offsets[-1]+impact_width,76+4*len(slots)*row_height),'#182329')
            draw=ImageDraw.Draw(board)
            draw.text((12,6),f'{key.upper()} / {tier.upper()}     1× above · 4× below',font=title,fill='#f2efdf')
            for col,label in enumerate(labels):
                draw.text((offsets[col]+5,48),label,font=font,fill='#b6c8c8')
            for g,(ground,bg) in enumerate(data['backgrounds']):
                for v,(variant,group) in enumerate(slots):
                    y=76+(g*len(slots)+v)*row_height
                    draw.text((8,y+28),ground,font=font,fill='#dbdfd7')
                    draw.text((8,y+56),'Variation '+variant.upper(),font=font,fill='#a1bbbb')
                    for col,left in enumerate(offsets):
                        width,cx=(flight_width,flight_pivot) if col==0 else (impact_width,impact_pivot)
                        cell=Image.new('RGB',(width-1,row_height-1),tuple(bg))
                        for zoom,cy in centers.items():
                            for image,dx,dy in prepared[variant,col,zoom]:
                                x0,y0=cx+dx,cy+dy
                                assert 0<=x0<=cell.width-image.width and 0<=y0<=cell.height-image.height
                                cell.paste(image,(x0,y0),image)
                        board.paste(cell,(left,y))
            board.save(destination/f'{key}-{tier}.png')
        cache.clear()


def preview_sheets(root, renders):
    """Pack explicit candidate renders for inspection before production selection."""
    candidates = {}
    for render in renders:
        render = render.resolve()
        receipt = common.read(render/'receipt.json')
        source = Path(receipt['source'])
        session = common.read(source/'session.json')
        key, tier, variant = (session[k] for k in ('family','tier','variant'))
        slot = dict(family=key,kind='impact',tier=tier,variant=variant)
        item = dict(source=source.relative_to(root).as_posix(),render=render.relative_to(root).as_posix())
        folder, mapping, count = nexus_pack.qualify(root,item,**slot)
        dest = root/'review-candidates'/render.name
        dest.mkdir(parents=True,exist_ok=True)
        sheets = common.pack_group(dest,folder,mapping,{},count,f'{key}-{tier}-{variant}',6,terminal=True)
        for sheet in sheets:
            sheet.update(tier=tier,variant=variant)
        candidates.setdefault(key,[]).extend((dest/'packed',s) for s in sheets)
    return candidates


def build(root, renders=(), output=None):
    baseline = coherence_pack.BASE
    original = common.read(common.OLD_IMPACT/'review/review-data.json')
    images, inputs = {}, {}

    def embed(raw):
        digest = hashlib.sha256(raw).hexdigest()
        if digest not in images:
            images[digest] = 'data:image/png;base64,'+base64.b64encode(raw).decode('ascii')
        with Image.open(io.BytesIO(raw)) as im:
            return digest,im.size

    def asset(path,expected=None):
        digest = common.sha(path)
        assert expected is None or digest==expected,path
        inputs[path.relative_to(common.REPO).as_posix()] = digest
        return embed(path.read_bytes())

    def inventory(folder):
        manifest = common.read(folder/'packed/manifest.json')
        assert manifest['sprite_scale']==.5 and manifest['fps']==60
        return {f['key']:[(folder/'packed',s) for s in f['sheets']] for f in manifest['families']}

    def groups(rows):
        result = {}
        for folder,s in rows:
            slot = s['tier']+'-'+s['variant']
            group = result.setdefault(slot,dict(count=s['frames'],layers=[]))
            assert group['count']==s['frames'] and not s.get('flip_y')
            image,size = asset(folder/s['filename'],s['sha256'])
            w,h,columns = s['width'],s['height'],s['line_length']
            l,t,r,b = s['crop']
            assert (r-l,b-t)==(w,h) and size==(w*columns,h*math.ceil(s['frames']/columns))
            group['layers'].append(dict(image=image,w=w,h=h,columns=columns,scale=.5,
                                        x=l-128,y=t-128,role=s['role']))
        for group in result.values():
            group['layers'].sort(key=lambda s:s['role'])
            assert [s['role'] for s in group['layers']]==['base','glow']
        return result

    for kind in ('flight','impact'):
        assert common.sha(root/f'baseline-{kind}-manifest.json')==common.sha(baseline/kind/'packed/manifest.json')
    previous = inventory(baseline/'impact')
    candidates = preview_sheets(root,renders) if renders else inventory(root/'impact')
    showcase.SOURCE = baseline/'flight'
    showcase.SHIPPING = showcase.SOURCE/'packed'
    showcase.DETAIL_ZOOM = showcase.FLIGHT_ZOOM = 1
    _,sprites,flight_sources,_,_ = showcase.load_sprites()
    inputs.update({row['path']:row['sha256'] for row in flight_sources})
    families = {}
    for key in showcase.ORDER:
        flight = encoded_sheet([rgba_canvas(pose) for pose in sprites[key,'flight']])
        ident,_ = embed(base64.b64decode(flight['src'].split(',',1)[1]))
        incoming = dict(count=flight['count'],layers=[dict(image=ident,w=128,h=128,
                        columns=flight['columns'],scale=1,x=-64,y=-64,role='flight')])
        sheet,dim = asset(common.OLD_IMPACT/'reference'/(key+'-original.png'))
        side,cols = original['original_frame_size'],original['original_line_length']
        length = original['original_counts'][key]
        assert dim[0]>=side*cols and dim[1]>=side*math.ceil(length/cols)
        reference = dict(count=length,layers=[dict(image=sheet,w=side,h=side,columns=cols,
                         scale=1,x=-side/2,y=-side/2,role='original')])
        families[key] = dict(flight=incoming,original=reference,previous=groups(previous[key]),
                             candidate=groups(candidates.get(key,[])))
    out = output or root/'review'
    out.mkdir(parents=True,exist_ok=True)
    data = dict(families=families,images=images,backgrounds=original['backgrounds'])
    template = (HERE/'coherence-viewer.template.html').read_text(encoding='utf-8')
    html = template.replace('__IMPACT_DATA__',json.dumps(data,separators=(',',':')))
    assert html!=template and '__IMPACT_DATA__' not in html
    path = out/'index.html'
    path.write_text(html,encoding='utf-8')
    review_strips(data,out)
    test = subprocess.run(['node',str(HERE/'check_coherence_viewer.cjs'),str(path)],
                          capture_output=True,check=True,text=True)
    common.write(out/'viewer-check.json',dict(json.loads(test.stdout),html_sha256=common.sha(path),
                 inputs=inputs,browser_playback_reviewed=False,native_factorio_validation=False))
    print(path,flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--preview',action='append',type=Path,default=[])
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    build(args.root.resolve(),args.preview,args.output)
