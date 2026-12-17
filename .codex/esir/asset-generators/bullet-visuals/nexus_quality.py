"""Body-context contact sheets and one-tick native loop seam diagnostics."""
from pathlib import Path
import argparse
import hashlib
import json
import math
import re
import numpy as np
from PIL import Image,ImageDraw,ImageFont
import vivid_revision as common
from vivid_review import atlas_frame,COLORS


def composite(folder,mapping,index):
    layers=[]
    for role in ['base','glow']:
        row=next(r for r in mapping if r['index']==index and r['role']==role)
        layers.append(Image.open(folder/'Object'/f'{row["frame"]:04d}.png').convert('RGBA'))
    return Image.alpha_composite(*layers)


def inspect(root,source,render,body_override=None,review_directory='review'):
    bundle=common.read(source/'components.json');key=bundle['family']
    folder=render/'Render';mapping=common.read(folder/'presentation.json')['mapping']
    count=len(bundle['frames']);sequence=[composite(folder,mapping,i) for i in range(count)]
    family=next(f for f in common.read(root/'baseline-flight-manifest.json')['families'] if f['key']==key)
    body_sheets=[s for s in family['sheets'] if s['kind']=='body']
    body_render=None
    selection=common.read(root/'selected-sources.json')
    body_choice=selection.get('flight',{}).get(key,{}).get('body')
    if body_choice or body_override:
        body_root=body_override or root/body_choice['render']
        receipt=common.read(body_root/'receipt.json')
        body_bundle=common.read(Path(receipt['source'])/'components.json')
        assert receipt['exit_code']==0 and body_bundle['family']==key and body_bundle['kind']=='body'
        assert receipt['source_sha256']==common.sha(Path(receipt['source'])/'components.json')
        body_render=body_root/'Render'
        body_mapping=common.read(body_render/'presentation.json')['mapping']
    if key=='neutron' and bundle['kind']=='flight':
        assert body_render,'Select the reviewed native neutron core before combined review'
    text=(root/'baseline-flight-assets.lua').read_text()
    section=text.split('{key="'+key+'"',1)[1].split('    body=',1)[0]
    match=re.search(r'flight_body_anchor=([0-9.]+)',section)
    anchor=float(match[1]) if match else 0.
    indices=sorted(set([0,1,2,3]+[round(i*(count-1)/7) for i in range(8)]))
    assert review_directory not in {'.','..'} and Path(review_directory).name==review_directory
    out=render/review_directory;out.mkdir(exist_ok=True)
    boxes=[box for frame in sequence if (box:=frame.getbbox())]
    # Retain a literal 4x view without clipping long ice/chemical wakes or
    # placing labels over them. The body allowance also covers retained bodies.
    above=max([40]+[128-box[1] for box in boxes])
    below=max([40]+[box[3]-128 for box in boxes])
    side=max([42]+[max(128-box[0],box[2]-128) for box in boxes])
    cell_width=max(192,4*side+24);large_y=max(150,100+2*above)
    cell_height=max(240,large_y+2*below+45)
    board=Image.new('RGB',(len(indices)*cell_width,80+4*cell_height),'#142027');draw=ImageDraw.Draw(board)
    font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',17)
    context=('with native body' if body_render else 'with unchanged body') if bundle['kind']=='flight' else 'native '+bundle['kind']+' only'
    draw.text((18,18),f'{key.upper()} / {bundle["kind"]} / 1x above, 4x below / {context}',font=font,fill='white')
    for row,(ground,color) in enumerate(COLORS.items()):
        for col,index in enumerate(indices):
            effect=sequence[index]
            if bundle['kind']=='flight':
                body=Image.new('RGBA',(256,256))
                if body_render:body=composite(body_render,body_mapping,index%8)
                else:
                    for sheet in body_sheets:
                        tile=atlas_frame(common.OLD_FLIGHT/'packed',[sheet],index%8)
                        layer=Image.new('RGBA',(256,256));layer.paste(tile,(sheet['crop'][0],sheet['crop'][1]))
                        body=Image.alpha_composite(body,layer)
                import showcase
                body=showcase.transformed(body,.75)
                effect=showcase.transformed(effect,1.,anchor*64*(.75-1.))
                effect=Image.alpha_composite(effect,body)
            elif bundle['kind']=='body':
                import showcase
                effect=showcase.transformed(effect,.75)
            cell=Image.new('RGB',(cell_width,cell_height),color)
            for scale,cy in [(.5,38),(2.,large_y)]:
                sprite=effect.resize((round(256*scale),round(256*scale)),Image.Resampling.LANCZOS)
                cell.paste(sprite,((cell_width-sprite.width)//2,cy-sprite.height//2),sprite)
            board.paste(cell,(col*cell_width,80+row*cell_height))
            draw.text((col*cell_width+4,80+row*cell_height+cell_height-24),f'{ground} / tick {index}',font=font,fill='#758585')
    board.save(out/'body-context.png')
    if body_render and bundle['kind']=='flight':
        scales=[(.75,1.),(.25,.25),(.25,2.),(2.,.25),(2.,2.)]
        board=Image.new('RGB',(5*320,2*348),'#142027');draw=ImageDraw.Draw(board)
        # The axial packet is genuinely absent at tick0. Use an active grow
        # phase so this panel can actually assess body/wake attachment.
        scale_index=2
        body=composite(body_render,body_mapping,scale_index)
        for row,color in enumerate([COLORS['Near-white'],COLORS['Dark']]):
            for column,(body_scale,effect_scale) in enumerate(scales):
                tile=Image.new('RGB',(320,348),color)
                effect=showcase.transformed(sequence[scale_index],effect_scale,anchor*64*(body_scale-effect_scale))
                composed=Image.alpha_composite(effect,showcase.transformed(body,body_scale))
                for factor,center in [(.5,(80,135)),(1.,(210,135))]:
                    scaled=composed.resize((round(256*factor),round(256*factor)),Image.Resampling.LANCZOS)
                    tile.paste(scaled,(center[0]-scaled.width//2,center[1]-scaled.height//2),scaled)
                board.paste(tile,(column*320,row*348))
                draw.text((column*320+10,row*348+300),f'Body {body_scale} / effect {effect_scale}',font=font,fill='#789595')
                draw.text((column*320+10,row*348+323),f'Tick {scale_index} / 1x left, 2x right',font=font,fill='#789595')
        board.save(out/'scale-extremes.png')
    report={'family':key,'kind':bundle['kind'],'frame_count':count,'sampled_indices':indices,
        'contact_layout':{'cell_width':cell_width,'cell_height':cell_height,'large_origin_y':large_y},
        'source_manifest_sha256':common.sha(source/'components.json'),'render_receipt_sha256':common.sha(render/'receipt.json'),
        'continuous_playback_reviewed':False,'appearance_reviewed':False}
    if body_render:
        report.update(body_render=str(body_render.parent),body_render_receipt_sha256=common.sha(body_render.parent/'receipt.json'))
    if bundle['kind'] not in {'flight','body'}:
        alpha=[np.asarray(frame)[:,:,3].astype(float)/255 for frame in sequence]
        mass=[float(frame.sum()) for frame in alpha]
        report['expiry']={'alpha_mass_by_tick':mass,
            'terminal_alpha_max':float(alpha[-1].max()),
            'terminal_to_peak_alpha_mass':mass[-1]/max(mass) if max(mass)>0 else 0.,
            'nonempty_ticks':[i for i,value in enumerate(mass) if value>0]}
        terminal=Image.new('RGB',(256*min(4,count),286),'#dfdacb');labels=ImageDraw.Draw(terminal)
        for cell,index in enumerate(range(max(0,count-4),count)):
            terminal.paste(sequence[index],(cell*256,0),sequence[index])
            labels.text((cell*256+12,260),f'Tick {index}',font=font,fill='#263639')
        terminal.save(out/'expiry.png')
    if bundle['kind'] in {'flight','body'}:
        extra=composite(folder,mapping,count)
        def values(image):
            a=np.asarray(image,dtype=float)/255
            a[:,:,:3]*=a[:,:,3,None]
            return a
        first,last,next_native=map(values,[sequence[0],sequence[-1],extra])
        mask=np.maximum(first[:,:,3],next_native[:,:,3])>.001
        error=np.abs(first-next_native)
        changes=[float(np.abs(values(sequence[i])-values(sequence[i-1])).sum())
            for i in range(1,count)]
        wrap=float(np.abs(last-first).sum())
        report['seam']={'extra_native_source_frame':bundle['seam_evidence_frame'],
            'first_to_extra_mae':float(error[mask].mean()) if mask.any() else 0.,
            'first_to_extra_max':float(error.max()),
            'last_to_first_change':wrap,
            'last_to_extra_change':float(np.abs(last-next_native).sum()),
            'ordinary_tick_change_min_median_max':[min(changes),float(np.median(changes)),max(changes)],
            'wrap_change_percentile':100*sum(change<=wrap for change in changes)/len(changes),
            'native_frame_step':1,'interpolation':False,'crossfade':False}
        contact=Image.new('RGB',(768,256),'#dfdacb')
        for i,im in enumerate([sequence[-1],sequence[0],extra]):contact.paste(im,(i*256,0),im)
        contact.save(out/'seam.png')
        window=Image.new('RGB',(6*256,286),'#dfdacb');labels=ImageDraw.Draw(window)
        for i,index in enumerate([count-3,count-2,count-1,0,1,2]):
            window.paste(sequence[index],(i*256,0),sequence[index])
            labels.text((i*256+12,260),f'Tick {index}'+(' / LOOP' if index==0 else ''),font=font,fill='#263639')
        window.save(out/'wrap-window.png')
    common.write(out/'inspection.json',report)
    print(json.dumps(report),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ['root','source','render']:parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--body-render',type=Path)
    parser.add_argument('--review-directory',default='review')
    args=parser.parse_args();inspect(args.root.resolve(),args.source.resolve(),args.render.resolve(),
        args.body_render.resolve() if args.body_render else None,args.review_directory)
