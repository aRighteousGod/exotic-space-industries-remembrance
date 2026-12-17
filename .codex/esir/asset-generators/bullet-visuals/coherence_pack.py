"""Stage the selected contact bursts with verified Ultra sources and baseline hashes."""
import argparse
import hashlib
import inspect
import json
import os
from pathlib import Path
import shutil
import subprocess

import numpy as np
import vivid_revision as common
import nexus_pack


REVISION = 'impact-coherence-r1'
STANDARD = dict(neutron=36, corrosive=48, hexafluoride=48, oxyfluoride=36,
                compound=36, cryo=36, morphium=36, piercing=24)
BASE = common.REPO/'output/bullet-visuals/nexus-vivid-r1'
SPRITES = common.GRAPHICS/'bullet-impacts'
LUA = common.MOD/'lib/bullet-impact-assets.lua'


def piercing(root):
    """Grade the original 16-bit Ultra passes without resampling time or space."""
    key='piercing'
    source=common.OLD_IMPACT/'renders'/key
    manifest=common.read(source/'factorio-preset-render-manifest.json')
    quality=manifest['scene']['render_quality']
    assert manifest['preflight']['passed'] and quality['actual_cycles']['samples']==4096
    assert quality['output_dimensions']==[256,256] and quality['internal_dimensions']==[512,512]
    mapping=common.read(source/'presentation.json')['mapping']
    prior=next(f for f in common.read(root/'baseline-impact-manifest.json')['families'] if f['key']==key)
    dest=root/'graded'/key
    (dest/'Object').mkdir(parents=True,exist_ok=True)
    for sheet in prior['sheets']:
        rows=[r for r in mapping if all(r[k]==sheet[k] for k in ('role','variant','tier'))]
        for row,expected in zip(rows,sheet['input_sha256'],strict=True):
            p=source/'Object'/f'{row["frame"]:04d}.png'
            assert common.sha(p)==expected
            raw,depth,meta=common.read_frame(p)
            assert depth==16
            pixels=raw.view('>u2').reshape(256,256,4).astype(np.float64)/65535.
            if row['role']=='base':
                pixels[:,:,:3]*=(.76,.67,.62)
                pixels[:,:,3]=1-(1-pixels[:,:,3])**1.35
            else:
                pixels[:,:,3]*=.74
            encoded=np.round(pixels*65535).astype('>u2').view('uint8').reshape(raw.shape)
            common.write_frame(dest/'Object'/p.name,encoded,depth,meta)
    common.write(dest/'provenance.json',dict(native_source=common.read(source/'presentation.json')['source_sha256'],
        ultra_manifest_sha256=common.sha(source/'factorio-preset-render-manifest.json'),
        source_mapping_sha256=common.sha(source/'presentation.json'),timing_changed=False,
        grade_function_sha256=hashlib.sha256(inspect.getsource(piercing).encode()).hexdigest(),base_rgb_gain=[.76,.67,.62],
        base_alpha_transform='1 - (1 - alpha)^1.35',glow_alpha_gain=.74,
        integer_output='round to nearest unsigned 16-bit sample'))
    return dest,mapping


def pack(root):
    staged=root/'impact/packed'
    staged.mkdir(parents=True,exist_ok=True)
    baseline=common.read(root/'baseline.json')
    manifest=common.read(root/'baseline-impact-manifest.json')
    selected=common.read(root/'selected-sources.json')['impact']
    assert set(selected)==set(STANDARD)-{'piercing'}
    for family in manifest['families']:
        key=family['key']
        for sheet in family['sheets']:
            path=SPRITES/sheet['filename']
            original=BASE/'impact/packed'/sheet['filename']
            assert common.sha(original)==sheet['sha256']==baseline[path.relative_to(common.REPO).as_posix()]
            if key not in STANDARD:
                shutil.copyfile(original,staged/path.name)
        if key not in STANDARD:continue
        family['sheets']=[]
        family['revision']=REVISION
        family['previous_render_manifest_sha256']=family.pop('render_manifest_sha256',None)
        family['native_sources']={}
        if key=='piercing':folder,mapping=piercing(root)
        for tier in ('lean','standard'):
            count=12 if tier=='lean' else STANDARD[key]
            family['native_sources'][tier]={}
            for variant in ('a','b'):
                tags=dict(tier=tier,variant=variant)
                if key=='piercing':
                    native=dict(grade_provenance_sha256=common.sha(folder/'provenance.json'))
                else:
                    item=selected[key][tier][variant]
                    folder,mapping,observed=nexus_pack.qualify(root,item,family=key,kind='impact',**tags)
                    assert observed==count
                    native=nexus_pack.provenance(root,item)
                    tags={}
                sheets=common.pack_group(root/'impact',folder,mapping,tags,count,
                    f'{key}-{tier}-{variant}',6,terminal=True)
                assert {s['role'] for s in sheets}=={'base','glow'}
                for s in sheets:s.update(tier=tier,variant=variant,revision=REVISION)
                family['native_sources'][tier][variant]=native
                family['sheets'].extend(sheets)
    catalogue=common.read(common.OLD_IMPACT/'catalogue.json')
    for family in catalogue['families']:
        family['standard_ticks']=STANDARD.get(family['key'],24)
    catalogue.update(revision=REVISION,scope='Eight revised impact families; family-specific Standard durations')
    catalogue['tiers'][1].pop('frames',None)
    common.write(root/'impact/catalogue.json',catalogue)
    manifest.update(revision=REVISION,catalogue_sha256=common.sha(root/'impact/catalogue.json'))
    common.write(staged/'manifest.json',manifest)
    common.lua_records(root,'impact',manifest,REVISION,'bullet-visuals/coherence_pack.py')
    lua=staged/LUA.name
    lua.write_text(lua.read_text().replace('generated by bullet-visuals/nexus_pack.py','generated by bullet-visuals/coherence_pack.py'))
    changes=[]
    for family in manifest['families']:
        if family['key'] in STANDARD:changes.extend(SPRITES/s['filename'] for s in family['sheets'])
    changes.append(LUA)
    inventory={p.relative_to(common.REPO).as_posix():common.sha(staged/p.name) for p in changes}
    assert len(inventory)==65 and all(baseline[p]!=h for p,h in inventory.items())
    common.write(root/'replacement.json',dict(changes=inventory,retained={p:h for p,h in baseline.items() if p not in inventory}))


def bindings(root):
    return {p:common.sha(root/p) for p in ('selected-sources.json','baseline.json','replacement.json','impact/packed/manifest.json')}


def offline(root):
    staged=root/'impact/packed'
    manifest=common.read(staged/'manifest.json')
    assert len(manifest['families'])==11
    counts={}
    atlas_count=0
    retained=common.read(root/'replacement.json')['retained']
    for family in manifest['families']:
        key=family['key']
        counts[key]={}
        assert len(family['sheets'])==8
        for tier in ('lean','standard'):
            count=12 if tier=='lean' else STANDARD.get(key,24)
            counts[key][tier]=count
            distinct=set()
            for variant in ('a','b'):
                layers=sorted((s for s in family['sheets'] if (s['tier'],s['variant'])==(tier,variant)),
                              key=lambda s:s['role'])
                assert [s['role'] for s in layers]==['base','glow']
                assert layers[0]['crop']==layers[1]['crop']
                for sheet in layers:
                    assert sheet['frames']==count and sheet['line_length']==6
                    assert sheet['depth']==16 and sheet['lossless_verified']
                    path=staged/sheet['filename']
                    assert common.sha(path)==sheet['sha256']
                    pixels,depth,_=common.read_frame(path)
                    assert depth==16
                    w,h=sheet['width'],sheet['height']
                    assert pixels.shape==(int(np.ceil(count/6))*h,6*w,8)
                    x,y=((count-1)%6)*w,((count-1)//6)*h
                    assert not np.any(pixels[y:y+h,x:x+w,-2:]),sheet['filename']
                    if key not in STANDARD:
                        assert retained[(SPRITES/path.name).relative_to(common.REPO).as_posix()]==sheet['sha256']
                    atlas_count+=1
                distinct.add(tuple(s['sha256'] for s in layers))
            assert len(distinct)==2,key
    assert atlas_count==88
    outputs=[]
    for fixture in ('bullet-visuals/test_scale.lua','bullet-impacts/test_effects.lua'):
        wrapper=root/('staged-'+Path(fixture).name)
        wrapper.write_text('ei_graphics_6_path="__exotic-space-industries-remembrance-graphics-6__/"\n'
            +'package.loaded["lib/bullet-impact-assets"]=dofile('+json.dumps((root/'impact/packed'/LUA.name).as_posix())+')\n'
            +'arg={}; dofile("scripts/qc/'+fixture+'")\n')
        result=subprocess.run([str(common.REPO/'.tools/lua-5.4.8/lua54.exe'),str(wrapper)],
                              cwd=common.REPO,check=True,text=True,capture_output=True)
        outputs.append(result.stdout.strip())
    common.write(root/'offline-audit.json',dict(passed=True,binding=bindings(root),offline_lua=outputs,
        atlas_count=atlas_count,exact_16bit_terminal=True,durations=counts))


def promote(root,execute):
    baseline=common.read(root/'baseline.json')
    inventory=common.read(root/'replacement.json')
    assert len(inventory['changes'])==65 and len(inventory['retained'])==100
    for name,before in baseline.items():
        current=common.sha(common.REPO/name)
        # A stopped copy can resume only when the target already contains this
        # exact reviewed result. Unrelated workspace changes remain protected.
        expected={before,inventory['changes'].get(name)} if execute else {before}
        assert current in expected,name
    staged=root/'impact/packed'
    for name,after in inventory['changes'].items():assert common.sha(staged/Path(name).name)==after
    if execute:
        for filename in ('offline-audit.json','visual-review.json','dedicated-review.json'):
            receipt=common.read(root/filename)
            assert receipt['passed'] and receipt['binding']==bindings(root)
        pending=root/'promotion-pending'
        pending.mkdir(exist_ok=True)
        for name,after in inventory['changes'].items():
            target=common.REPO/name
            if common.sha(target)==after:
                continue
            temporary=pending/target.name
            assert temporary.parent.stat().st_dev==target.parent.stat().st_dev
            shutil.copyfile(staged/target.name,temporary)
            assert common.sha(temporary)==after and common.sha(target)==baseline[name]
            os.replace(temporary,target)
            assert common.sha(target)==after
        common.write(root/'promotion-receipt.json',dict(inventory,applied=True,binding=bindings(root)))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',required=True,type=Path)
    parser.add_argument('action',choices=['piercing','pack','audit','dry-run','promote'])
    args=parser.parse_args()
    operations={'piercing':piercing,'pack':pack,'audit':offline}
    if args.action in operations:operations[args.action](args.root.resolve())
    else:promote(args.root.resolve(),args.action=='promote')
