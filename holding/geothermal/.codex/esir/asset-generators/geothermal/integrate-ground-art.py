"""Pack reviewed ground growth and native encasement pulse bands.

Promotion requires a revision-bound raw and native appearance review. Failed
captures remain evidence; a transport pass alone cannot satisfy this gate.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
from PIL import Image,ImageChops

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
STAGING=ROOT/"output/meshy/geothermal/ground-integration"
GRAPHICS=ROOT/"exotic-space-industries-remembrance-graphics-7/graphics"
CATALOGUE=ROOT/"exotic-space-industries-remembrance/prototypes/mantle-bloom-ground-assets.lua"
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()

def command(arguments):
    result=subprocess.run([sys.executable,"-B",*map(str,arguments)],capture_output=True,text=True)
    if result.returncode:raise RuntimeError(result.stdout+result.stderr)

def verified_review(asset):
    source=ROOT/asset['source'];path=ROOT/asset['review']
    record=json.loads(path.read_text());manifest=source/'factorio-preset-render-manifest.json'
    assert record['source_manifest_sha256']==digest(manifest)
    assert record['raw_appearance']=='pass' and record['native_appearance']=='pass' and record['reviewer']
    assert record['registrar_sha256']==digest(ROOT/'exotic-space-industries-remembrance/prototypes/mantle-bloom-ground.lua'), 'Ground registrar changed after native review'
    evidence=ROOT/record['native_evidence']
    assert record['native_run_id'] and evidence.is_file() and digest(evidence)==record['native_evidence_sha256']
    return source,manifest,path

def dimensions(crop):
    return 'width=%d,height=%d,columns=%d,scale=%.17g,shift={%.17g,%.17g}'%(
        crop['frame_width'],crop['frame_height'],crop['columns'],crop['scale'],*crop['shift'])

def upper_band(asset,output,receipt):
    source,manifest,review=verified_review(asset)
    render=json.loads(manifest.read_text());assert render['frames']==128 and render['directions']==1
    output.mkdir(parents=True,exist_ok=True)
    visibility={'render_manifest_sha256':digest(manifest),'passes':{
        role:{f'{index:04d}':{'state':'visible','reason':'Reviewed complete upper pulse inventory'}
            for index in range(1,129)} for role in ('Object','Shadow')}}
    visible=output/'visibility.json';visible.write_text(json.dumps(visibility,indent=2))
    command([HERE/'pack-render.py','--source',source,'--output',output,'--columns','8',
        '--group-frames','32','--visibility',visible])
    crop=json.loads((output/'crop-manifest.json').read_text());stages=[]
    for group in range(4):
        leaves=[]
        for role,key,suffix in (('Object','body',''),('Shadow','shadow','_shadow')):
            entry=crop['passes'][role][group]
            with Image.open(entry['path']) as sheet:
                for index in range(32):
                    with Image.open(source/role/f'{group*32+index+1:04d}.png') as raw:original=raw.crop(crop['crop'])
                    x=index%8*crop['frame_width'];y=index//8*crop['frame_height']
                    assert ImageChops.difference(original,sheet.crop((x,y,x+original.width,y+original.height))).getbbox(alpha_only=False) is None
            relative=f"entities/mantle-bloom/encasement/upper-{asset['size']}/stage-{group+1}{suffix}.png"
            receipt['files'].append({'source':entry['path'],'target':str((GRAPHICS/relative).relative_to(ROOT)),'sha256':entry['sha256']})
            leaves.append(key+'="'+relative+'"')
        stages.append('{'+','.join(leaves)+'}')
        command([ROOT/'.codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py','render-bundle',
            '--asset-name',f"encasement-upper-{asset['size']}-{group}",'--bundle',output/f'group-{group}'/'.Sheets',
            '--output-dir',output/'export'/str(group),'--target-prototype-name','ei-mantle-bloom-cocoon',
            '--frame-width',crop['frame_width'],'--frame-height',crop['frame_height'],'--frame-count','32',
            '--direction-count','1','--line-length','8','--scale',crop['scale'],f"--shift={crop['shift'][0]},{crop['shift'][1]}"])
    receipt['assets'].append({'name':f"encasement-upper-{asset['size']}",'source_manifest_sha256':digest(manifest),
        'review_sha256':digest(review),'raw_pixel_equality':True})
    return '[%d]={%s,cycle=32,stages={%s}}'%(asset['size'],dimensions(crop),','.join(stages))

def composed_icon(source,crop,upper,output):
    upper_crop=json.loads((output/'upper-3/crop-manifest.json').read_text())
    images=[]
    for path,frame in ((source/'Object/0008.png',crop),(ROOT/upper['source']/'Object/0097.png',upper_crop)):
        with Image.open(path) as raw:image=raw.crop(frame['crop'])
        factor=frame['scale']/crop['scale']
        image=image.resize((round(image.width*factor),round(image.height*factor)),Image.Resampling.LANCZOS)
        centre=[value*32/crop['scale'] for value in frame['shift']]
        images.append((image,round(centre[0]-image.width/2),round(centre[1]-image.height/2)))
    left=min(row[1] for row in images);top=min(row[2] for row in images)
    right=max(row[1]+row[0].width for row in images);bottom=max(row[2]+row[0].height for row in images)
    canvas=Image.new('RGBA',(right-left,bottom-top))
    for image,x,y in images:canvas.alpha_composite(image,(x-left,y-top))
    target=output/'icon-composition.png';canvas.save(target)
    return target

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute",action="store_true")
    args=parser.parse_args()
    declaration=json.loads((HERE/"ground-assets.json").read_text())
    assert declaration['assets'], 'No reviewed ground assets declared; retain existing catalogue'
    STAGING.mkdir(parents=True,exist_ok=True)
    receipt={"executed":args.execute,"assets":[],"files":[],"pending_icon_reviews":[]};rows=[]
    for asset in declaration["assets"]:
        name=asset["name"];assert name in ('encasement','blight')
        source,manifest,review_path=verified_review(asset);output=STAGING/name
        output.mkdir(parents=True,exist_ok=True)
        manifest=source/"factorio-preset-render-manifest.json";render=json.loads(manifest.read_text())
        review_path=ROOT/asset["review"];review=json.loads(review_path.read_text())
        assert review["source_manifest_sha256"]==digest(manifest) and review["raw_appearance"]=="pass"
        assert review["reviewer"] and review["native_appearance"]=="pass", "Native appearance review is incomplete"
        count=16 if name=="encasement" else 4
        assert render["frames"]==count and render["directions"]==1
        roles=["Object","Shadow"]+(["Light A"] if "light-alpha" in render["passes"] else [])
        visibility={"render_manifest_sha256":digest(manifest),"passes":{
            role:{f"{index:04d}":{"state":"visible","reason":"Reviewed complete ground-art variant inventory"}
                for index in range(1,count+1)} for role in roles}}
        visible=output/"visibility.json";visible.write_text(json.dumps(visibility,indent=2))
        command([HERE/"pack-render.py","--source",source,"--output",output,"--columns","4","--visibility",visible])
        crop=json.loads((output/"crop-manifest.json").read_text())
        for role,entry in crop["passes"].items():
            with Image.open(entry["path"]) as sheet:
                for index in range(count):
                    with Image.open(source/role/f"{index+1:04d}.png") as raw:original=raw.crop(crop["crop"])
                    x=index%4*crop["frame_width"];y=index//4*crop["frame_height"]
                    packed=sheet.crop((x,y,x+original.width,y+original.height))
                    assert ImageChops.difference(original,packed).getbbox(alpha_only=False) is None
        command([ROOT/".codex/skills/esir-factorio-asset-export/scripts/export_factorio_asset.py","render-bundle",
            "--asset-name","mantle-bloom-"+name,"--bundle",output/".Sheets","--output-dir",output/"export",
            "--target-prototype-name","ei-mantle-bloom-"+("cocoon" if name=="encasement" else name),
            "--frame-width",crop["frame_width"],"--frame-height",crop["frame_height"],"--frame-count",count,
            "--direction-count","1","--line-length","4","--scale",crop["scale"],
            f"--shift={crop['shift'][0]},{crop['shift'][1]}"])
        for role,suffix in (("Object",""),("Shadow","_shadow"),("Light A","_light_additive")):
            if role not in crop["passes"]:continue
            entry=crop["passes"][role]
            target=GRAPHICS/"entities/mantle-bloom"/name/("mantle-bloom-"+name+suffix+".png")
            receipt["files"].append({"source":entry["path"],"target":str(target.relative_to(ROOT)),"sha256":entry["sha256"]})
        leaves=[]
        for role,key,suffix in (('Object','body',''),('Shadow','shadow','_shadow'),('Light A','glow','_light_additive')):
            if role in crop['passes']:leaves.append(key+'="entities/mantle-bloom/'+name+'/mantle-bloom-'+name+suffix+'.png"')
        ground=dimensions(crop)+',count='+str(count)+','+','.join(leaves)
        if name=='encasement':
            assert len(asset['upper'])==4 and {row['size'] for row in asset['upper']}=={2,3,5,9}
            upper=[upper_band(row,output/f"upper-{row['size']}",receipt) for row in sorted(asset['upper'],key=lambda row:row['size'])]
            ground='ground={'+ground+'},upper={'+','.join(upper)+'}'
        icon=output/("mantle-bloom-"+("cocoon" if name=="encasement" else name)+".png")
        icon_source=composed_icon(source,crop,next(row for row in asset['upper'] if row['size']==3),output) if name=='encasement' else source/'Object/0001.png'
        command([ROOT/".codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py","--source",icon_source,"--output",icon])
        # Source reviews precede this new composition. The staging pass produces
        # its mip strip for inspection; promotion needs a separate bound verdict.
        icon_review=ROOT/asset['icon_review'] if asset.get('icon_review') else None
        if icon_review and icon_review.is_file():
            icon_verdict=json.loads(icon_review.read_text())
            assert icon_verdict['icon_sha256']==digest(icon) and icon_verdict['appearance']=='pass'
            assert icon_verdict['sizes']==[128,64,32] and icon_verdict['reviewer']
        else:
            receipt['pending_icon_reviews'].append({'asset':name,'path':str(icon),'sha256':digest(icon)})
        receipt["files"].append({"source":str(icon),"target":str((GRAPHICS/"items"/icon.name).relative_to(ROOT)),"sha256":digest(icon)})
        rows.append('    '+name+'={'+ground+',icon="items/'+icon.name+'"},')
        receipt["assets"].append({"name":name,"source_manifest_sha256":digest(manifest),
            "review_sha256":digest(review_path),"raw_pixel_equality":True})
    header='''--==============================================================================
-- ESIR FILE MAP
-- owns: generated Mantle Bloom ground-art dimensions and variation counts
-- loaded_by: prototypes/mantle-bloom-graphics.lua
-- cadence: data stage
-- forwarded_events: none
-- storage_roots: none
-- gui_ids: none
-- remote_interfaces: none
-- rebuild_on: integrate-ground-art.py and ground-assets.json
--==============================================================================
-- blueprint: .codex/esir/blueprints/mantle-bloom.md#contract
return {
'''
    staged=STAGING/CATALOGUE.name;staged.write_text(header+'\n'.join(rows)+'\n}\n',encoding="utf-8")
    receipt["files"].append({"source":str(staged),"target":str(CATALOGUE.relative_to(ROOT)),"sha256":digest(staged)})
    if args.execute:
        assert not receipt['pending_icon_reviews'], 'Inspect staged icon mip strips and bind their reviews before promotion'
        for entry in receipt["files"]:
            target=ROOT/entry["target"];target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(entry["source"],target);assert digest(target)==entry["sha256"]
    (STAGING/"integration-receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps({"assets":len(rows),"files":len(receipt["files"]),"executed":args.execute}))

if __name__=="__main__":main()
