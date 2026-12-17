"""Compare the approved rigid body candidates with retained bodies/effects."""
from pathlib import Path
import argparse
import json
from PIL import Image,ImageDraw,ImageFont
import vivid_revision as common
from vivid_review import atlas_frame,COLORS
from nexus_quality import composite
from showcase import transformed


def retained(family,kind,index):
    result=Image.new('RGBA',(256,256))
    for sheet in family['sheets']:
        if sheet['kind']!=kind:continue
        assert common.sha(common.OLD_FLIGHT/'packed'/sheet['filename'])==sheet['sha256']
        tile=atlas_frame(common.OLD_FLIGHT/'packed',[sheet],index%sheet['frames'])
        layer=Image.new('RGBA',result.size);layer.paste(tile,(sheet['crop'][0],sheet['crop'][1]))
        result=Image.alpha_composite(result,layer)
    return result


def build(root,render_overrides=None,revision='r1'):
    render_overrides=render_overrides or {}
    assert revision and all(c.isalnum() or c in '-_' for c in revision)
    families={f['key']:f for f in common.read(root/'baseline-flight-manifest.json')['families']}
    keys=['arc','corrosive','compound'];out=root/'art-reviews';out.mkdir(exist_ok=True)
    font=ImageFont.truetype('C:/Windows/Fonts/bahnschrift.ttf',17)
    board=Image.new('RGB',(1140,80+3*230),'#142027');draw=ImageDraw.Draw(board);records=[]
    draw.text((16,15),'APPROVED BODY DIRECTIONS / previous left, candidate right',font=font,fill='white')
    draw.text((16,43),'Body scale 0.75 / 1x above, 4x below / no trail layers / pose 0',font=font,fill='#b8cacc')
    candidates={}
    for row,key in enumerate(keys):
        render=render_overrides.get(key,root/f'render/{key}-body-r1')
        receipt=common.read(render/'receipt.json')
        assert receipt['exit_code']==0
        presentation=common.read(render/'Render/presentation.json')
        bundle=common.read(Path(receipt['source'])/'components.json')
        assert bundle['family']==key and bundle['kind']=='body'
        mapping=presentation['mapping']
        candidates[key]=[composite(render/'Render',mapping,index) for index in range(8)]
        before=transformed(retained(families[key],'body',0),.75)
        after=transformed(candidates[key][0],.75)
        records.append({'family':key,'render':str(render),
            'render_receipt_sha256':common.sha(render/'receipt.json'),
            'presentation_sha256':common.sha(render/'Render/presentation.json')})
        draw.text((10,80+row*230+100),key.upper(),font=font,fill='#d2e2e4')
        for col,(ground,color) in enumerate(COLORS.items()):
            cell=Image.new('RGB',(250,230),color);labels=ImageDraw.Draw(cell)
            for index,frame in enumerate([before,after]):
                for factor,cy in [(.5,48),(2.,142)]:
                    sprite=frame.resize((round(256*factor),round(256*factor)),Image.Resampling.LANCZOS)
                    cell.paste(sprite,(round(63+index*124-sprite.width/2),round(cy-sprite.height/2)),sprite)
            labels.text((8,207),ground,font=font,fill='#738585')
            board.paste(cell,(140+col*250,80+row*230))
    board.save(out/f'approved-body-comparison-{revision}.png')
    # Compound's effects are retained. Compare the same baseline effects under
    # each body, rather than silently treating a body-only panel as combined QA.
    board=Image.new('RGB',(1200,80+4*230),'#142027');draw=ImageDraw.Draw(board)
    draw.text((16,15),'COMPOUND / unchanged effects / previous left, candidate right',font=font,fill='white')
    draw.text((16,43),'Body 0.75 / effects 1.0 / 1x above, 4x below',font=font,fill='#b8cacc')
    for row,(ground,color) in enumerate(COLORS.items()):
        for col,tick in enumerate([0,2,4,6]):
            effect=retained(families['compound'],'flight',tick)
            bodies=[retained(families['compound'],'body',tick),candidates['compound'][tick]]
            cell=Image.new('RGB',(300,230),color);labels=ImageDraw.Draw(cell)
            for index,body in enumerate(bodies):
                frame=Image.alpha_composite(effect,transformed(body,.75))
                for factor,cy in [(.5,48),(2.,142)]:
                    sprite=frame.resize((round(256*factor),round(256*factor)),Image.Resampling.LANCZOS)
                    cell.paste(sprite,(round(75+index*150-sprite.width/2),round(cy-sprite.height/2)),sprite)
            labels.text((8,207),f'{ground} / tick {tick}',font=font,fill='#738585')
            board.paste(cell,(col*300,80+row*230))
    board.save(out/f'compound-body-retained-effect-{revision}.png')
    common.write(out/f'approved-body-comparison-{revision}.json',{'body_scale':.75,'effect_scale':1.,
        'sources':records,'baseline_manifest_sha256':common.sha(root/'baseline-flight-manifest.json'),
        'compound_effects_retained':True,'continuous_playback_reviewed':False})
    print(json.dumps({'comparison':str(out/f'approved-body-comparison-{revision}.png')}))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--body-render',action='append',default=[],metavar='FAMILY=PATH')
    parser.add_argument('--revision',default='r1')
    args=parser.parse_args();overrides={}
    for item in args.body_render:
        family,path=item.split('=',1)
        assert family in {'arc','corrosive','compound'} and family not in overrides
        overrides[family]=Path(path).resolve()
    build(args.root.resolve(),overrides,args.revision)
