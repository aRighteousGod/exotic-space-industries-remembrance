"""Prepare, render, pack and narrowly promote the approved seven-family revision.

Run each explicit phase with --root output/bullet-visuals/vivid-r1. Rendering
uses the maintained sequential GPU launchers. Existing bodies and other families
come from hash-verified retained manifests; partial tables are never promoted.
"""
from pathlib import Path
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import re
import shutil
import subprocess
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
IMPACTS = HERE.parent/'bullet-impacts'
OLD_FLIGHT = REPO/'output/bullet-visuals/faceted-option-d-r2'
OLD_IMPACT = REPO/'output/bullet-impacts/full-r1'
MOD = REPO/json.loads((REPO/'.codex/esir/factorio-development.json').read_text())['salvo_source']
GRAPHICS = MOD/'graphics'
KEYS = ['arc','oxyfluoride','hexafluoride','corrosive','neutron','morphium','cryo']
BODY_KEYS = ['neutron','arc','corrosive','compound']
REFINED = ['oxyfluoride','hexafluoride','corrosive']
sys.path.insert(0, str(REPO/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame, pack_frames, write_frame


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def write(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')


def prepare(root):
    assert (root/'registration.json').is_file(), 'Register a new protected-evidence root first'
    assert not (root/'baseline.json').exists(), 'Preparation already exists'
    baseline = {'files':[], 'sources':[]}
    for kind, old, shipping in [('flight',OLD_FLIGHT,GRAPHICS/'bullet-visuals'),
                                ('impact',OLD_IMPACT,GRAPHICS/'bullet-impacts')]:
        manifest=read(old/'packed/manifest.json')
        write(root/f'baseline-{kind}-manifest.json',manifest)
        for family in manifest['families']:
            for sheet in family['sheets']:
                path=shipping/sheet['filename']
                assert sha(path)==sheet['sha256']==sha(old/'packed'/sheet['filename']),path
                baseline['files'].append({'path':path.relative_to(REPO).as_posix(),'sha256':sha(path),
                    'family':family['key'],'kind':kind,'role':sheet.get('kind',sheet.get('tier'))})
        for name in ['independent.blend','independent.json','independent-verification.json']:
            path=old/'source'/name
            baseline['sources'].append({'path':path.relative_to(REPO).as_posix(),'sha256':sha(path)})
        lua=MOD/'lib'/('bullet-visual-assets.lua' if kind=='flight' else 'bullet-impact-assets.lua')
        baseline['files'].append({'path':lua.relative_to(REPO).as_posix(),'sha256':sha(lua),'kind':'lua'})
        (root/f'baseline-{kind}-assets.lua').write_bytes(lua.read_bytes())
    flight=read(OLD_FLIGHT/'catalogue.json')
    flight.update(presentation_revision='vivid-r1',scope='Seven vivid effect families; original faceted bodies retained')
    for family in flight['families']:
        if family['key'] in KEYS:
            family.update(effect_revision='vivid-r1',flight_frames=24)
    impact=read(OLD_IMPACT/'catalogue.json')
    impact.update(revision='arc-corona-vivid-r1',scope='Arc corona only; ten impact families retained')
    impact['families']=[f for f in impact['families'] if f['key']=='arc']
    impact['families'][0].update(effect_revision='vivid-r1',signature='Violent local blue-white corona discharge')
    write(root/'flight/catalogue.json',flight)
    write(root/'impact/catalogue.json',impact)
    write(root/'baseline.json',baseline)
    print(json.dumps({'prepared':True,'families':KEYS,'baseline_files':len(baseline['files'])}),flush=True)


def render(root):
    for item in read(root/'baseline.json')['sources']:
        assert sha(REPO/item['path'])==item['sha256']
    subprocess.run([sys.executable,'-B',str(HERE/'batch.py'),'--root',str(root/'flight'),
        '--catalogue',str(root/'flight/catalogue.json'),'--presentation','faceted','--quality','ultra',
        '--families',','.join(KEYS),'--kinds','flight,tracer,residue',
        '--source',str(OLD_FLIGHT/'source/independent.blend'),'--wait-for-gpu','--resume'],check=True,cwd=REPO)
    if not (root/'impact/arc-render-receipt.json').exists():
        subprocess.run([sys.executable,'-B',str(IMPACTS/'batch.py'),'--root',str(root/'impact'),
            '--catalogue',str(root/'impact/catalogue.json'),'--families','arc',
            '--source',str(OLD_IMPACT/'source/independent.blend')],check=True,cwd=REPO)


def refine(root):
    """Keep initial frames and recipes; render only the reviewed refinements."""
    target=root/'flight-refined'
    target.mkdir(exist_ok=True)
    catalogue=target/'catalogue.json'
    if catalogue.exists():assert sha(catalogue)==sha(root/'flight/catalogue.json')
    else:shutil.copyfile(root/'flight/catalogue.json',catalogue)
    snapshot=root/'reproduction-refined'
    if not snapshot.exists():
        snapshot.mkdir()
        sources=[]
        for path in sorted(set(HERE.glob('*.py')) | set(IMPACTS.glob('*.py'))):
            retained=f'{path.parent.name}-{path.name}'
            shutil.copyfile(path,snapshot/retained)
            sources.append({'path':path.relative_to(REPO).as_posix(),'sha256':sha(path),'retained':retained})
        write(snapshot/'manifest.json',sources)
    subprocess.run([sys.executable,'-B',str(HERE/'batch.py'),'--root',str(target),
        '--catalogue',str(catalogue),'--presentation','faceted','--quality','ultra',
        '--families',','.join(REFINED),'--kinds','flight,tracer,residue',
        '--source',str(OLD_FLIGHT/'source/independent.blend'),'--wait-for-gpu','--resume'],check=True,cwd=REPO)
    write(root/'flight-render-overrides.json',{key:'flight-refined' for key in REFINED})


def qualify_source(root,relative,expected):
    if sha(REPO/relative)==expected:return
    # Earlier approved families retain the exact frozen recipe that rendered
    # them, even when a later refinement changes the shared entry module.
    for snapshot in root.parent.glob('reproduction*/manifest.json'):
        for item in read(snapshot):
            if item['path']==relative and item['sha256']==expected:
                assert sha(snapshot.parent/item['retained'])==expected
                return
    raise AssertionError(f'No retained matching source for {relative}: {expected}')


def pack_group(root, folder, mapping, select, count, name_prefix, columns, tracer=False, terminal=False):
    """Shared-origin crop and byte-exact 16-bit packing for existing draw roles."""
    sources={};bounds=[]
    for role in ['base','glow']:
        rows=[r for r in mapping if all(r.get(k)==v for k,v in select.items()) and r['role']==role]
        assert [r['index'] for r in rows]==list(range(count))
        paths=[folder/'Object'/f'{r["frame"]:04d}.png' for r in rows]
        nonempty=False
        for path in paths:
            pixels,depth,_=read_frame(path)
            assert depth==16 and pixels.shape==(256,256,8)
            yy,xx=np.nonzero(np.any(pixels[:,:,-2:]!=0,axis=2))
            if len(xx):
                nonempty=True
                bounds.append((int(xx.min()),int(yy.min()),int(xx.max()+1),int(yy.max()+1)))
        if terminal:assert not np.any(read_frame(paths[-1])[0][:,:,-2:])
        if nonempty:sources[role]=paths
    assert bounds,name_prefix
    rx=math.ceil((max(max(128-b[0],b[2]-128) for b in bounds)+4)/4)*4
    ry=math.ceil((max(max(128-b[1],b[3]-128) for b in bounds)+4)/4)*4
    assert max(rx,ry)<=128, (name_prefix,bounds)
    crop=(128-rx,128-ry,128+rx,128+ry)
    if tracer:crop=(128-rx,max(0,min(b[1] for b in bounds)-4),128+rx,min(256,max(b[3] for b in bounds)+4))
    width,height=crop[2]-crop[0],crop[3]-crop[1]
    records=[]
    for role,paths in sources.items():
        target=root/'packed'/f'{name_prefix}-{role}.png'
        target.parent.mkdir(exist_ok=True)
        packed_paths=paths
        if tracer:
            packed_paths=[]
            for i,path in enumerate(paths):
                pixels,depth,metadata=read_frame(path)
                prepared=root/'packed-inputs'/f'{name_prefix}-{role}-{i}.png'
                write_frame(prepared,pixels[crop[1]:crop[3],crop[0]:crop[2]][::-1].copy(),depth,metadata)
                packed_paths.append(prepared)
        pack_frames(packed_paths,target,columns,math.ceil(count/columns),crop=None if tracer else crop)
        atlas,depth,metadata=read_frame(target)
        for i,path in enumerate(paths):
            pixels,d,m=read_frame(path)
            expected=pixels[crop[1]:crop[3],crop[0]:crop[2]]
            if tracer:expected=expected[::-1]
            x,y=i%columns*width,i//columns*height
            assert d==depth and m==metadata and np.array_equal(atlas[y:y+height,x:x+width],expected)
        record={'filename':target.name,'sha256':sha(target),'width':width,'height':height,
            'frames':count,'line_length':columns,'role':role,'crop':crop,'flip_y':tracer,
            'depth':depth,'lossless_verified':True,'input_sha256':[sha(p) for p in paths]}
        record.update(select)
        records.append(record)
    return records


def qualify_render(root,folder,key,catalogue):
    manifest=read(folder/'factorio-preset-render-manifest.json')
    presentation=read(folder/'presentation.json')
    receipt=read(root/(key+'-render-receipt.json'))
    assert receipt['exit_code']==0 and manifest['preflight']['passed']
    assert presentation['catalogue_sha256']==sha(catalogue)
    qualify_source(root,(HERE/'vivid_effects.py').relative_to(REPO).as_posix(),presentation['effect_generator_sha256'])
    for name,digest in presentation.get('effect_dependency_sha256',{}).items():
        qualify_source(root,(HERE/name).relative_to(REPO).as_posix(),digest)
    quality=manifest['scene']['render_quality']
    assert quality['profile']=='ultra' and quality['output_dimensions']==[256,256]
    assert quality['internal_dimensions']==[512,512] and quality['actual_cycles']['samples']==4096
    device=manifest['scene']['cycles_device']
    assert device['scene_device']=='GPU' and device['include_cpu'] is False
    return presentation


def lua_records(root,kind,manifest,revision_marker='vivid-r1',generator='bullet-visuals/vivid_revision.py'):
    # Preserve every unchanged source line, including annotations and authored
    # formatting. Only atlas geometry/count fields change on named revised rows.
    source=(root/f'baseline-{kind}-assets.lua').read_text()
    # Earlier render receipts bundled a Graphics 6 path expression. Replaying
    # those pixels still produces a self-contained SALVO atlas catalogue.
    source=re.sub(r'ei_graphics_6_path\s*\.\.\s*"graphics/bullet-', '"__salvo-projectile-effects__/graphics/bullet-', source)
    source=source.replace('generated by bullet-visuals/pack.py','generated by '+generator)
    source=source.replace('generated by bullet-impacts/pack.py','generated by '+generator)
    for family in manifest['families']:
        for sheet in family['sheets']:
            if sheet.get('revision')!=revision_marker:continue
            filename=re.escape(sheet['filename'])
            pattern=r'(\{filename=root\.\."'+filename+r'"[^\n]+)'
            matches=list(re.finditer(pattern,source))
            assert len(matches)==1,sheet['filename']
            old=matches[0].group(1);new=old
            for field,value in [('width',sheet['width']),('height',sheet['height']),
                                ('frame_count',sheet['frames']),('line_length',sheet['line_length'])]:
                new,n=re.subn(r'\b'+field+r'=\d+',field+'='+str(value),new)
                assert n==1
            source=source.replace(old,new,1)
    filename='bullet-visual-assets.lua' if kind=='flight' else 'bullet-impact-assets.lua'
    (root/kind/'packed'/filename).write_text(source,encoding='utf-8')


def pack(root):
    (root/'flight/packed').mkdir(exist_ok=True)
    (root/'impact/packed').mkdir(exist_ok=True)
    flight=read(root/'baseline-flight-manifest.json')
    flight.update(presentation_revision='vivid-r1',catalogue_sha256=sha(root/'flight/catalogue.json'),quality='ultra')
    overrides=read(root/'flight-render-overrides.json') if (root/'flight-render-overrides.json').exists() else {}
    for family in flight['families']:
        if family['key'] in KEYS:
            key=family['key'];render_root=root/overrides.get(key,'flight');folder=render_root/'renders-r2'/key
            presentation=qualify_render(render_root,folder,key,root/'flight/catalogue.json')
            retained=[s for s in family['sheets'] if s['kind']=='body']
            replacements=[]
            for kind,count in [('flight',24),('tracer',6),('residue',12)]:
                replacements+=pack_group(root/'flight',folder,presentation['mapping'],{'kind':kind},count,
                    key+'-'+kind,count,tracer=kind=='tracer')
            assert len(replacements)==5,(key,len(replacements))
            for sheet in replacements:sheet['revision']='vivid-r1'
            family['sheets']=retained+replacements
            family['revision']='vivid-r1'
            family['render_manifest_sha256']=sha(folder/'factorio-preset-render-manifest.json')
            family['render_source']=folder.relative_to(REPO).as_posix()
        for sheet in family['sheets']:
            if sheet.get('revision')!='vivid-r1':
                shutil.copyfile(OLD_FLIGHT/'packed'/sheet['filename'],root/'flight/packed'/sheet['filename'])
    impact=read(root/'baseline-impact-manifest.json')
    impact.update(catalogue_sha256=sha(root/'impact/catalogue.json'),revision='arc-corona-vivid-r1')
    for family in impact['families']:
        if family['key']=='arc':
            folder=root/'impact/renders/arc'
            presentation=qualify_render(root/'impact',folder,'arc',root/'impact/catalogue.json')
            family['sheets']=[]
            for tier,count in [('lean',12),('standard',24)]:
                for variant in ['a','b']:
                    sheets=pack_group(root/'impact',folder,presentation['mapping'],{'tier':tier,'variant':variant},
                        count,f'arc-{tier}-{variant}',6,terminal=True)
                    assert len(sheets)==2
                    for sheet in sheets:sheet['revision']='vivid-r1'
                    family['sheets']+=sheets
            family['revision']='vivid-r1'
            family['render_manifest_sha256']=sha(folder/'factorio-preset-render-manifest.json')
        else:
            (root/'impact/packed').mkdir(exist_ok=True)
            for sheet in family['sheets']:
                shutil.copyfile(OLD_IMPACT/'packed'/sheet['filename'],root/'impact/packed'/sheet['filename'])
    for kind,manifest in [('flight',flight),('impact',impact)]:
        write(root/kind/'packed/manifest.json',manifest)
        lua_records(root,kind,manifest)
    print(json.dumps({'packed':True,'flight_changed':35,'impact_changed':8}),flush=True)


def inventory(root,revision_marker='vivid-r1'):
    baseline={row['path']:row for row in read(root/'baseline.json')['files']}
    changes=[];retained=[]
    for kind,dirname,luaname in [('flight','bullet-visuals','bullet-visual-assets.lua'),
                                 ('impact','bullet-impacts','bullet-impact-assets.lua')]:
        manifest=read(root/kind/'packed/manifest.json')
        for family in manifest['families']:
            for sheet in family['sheets']:
                source=root/kind/'packed'/sheet['filename'];target=GRAPHICS/dirname/sheet['filename']
                path=target.relative_to(REPO).as_posix()
                assert sha(source)==sheet['sha256']
                item={'source':source.relative_to(REPO).as_posix(),'target':path,
                    'before_sha256':baseline[path]['sha256'],'after_sha256':sheet['sha256']}
                (changes if sheet.get('revision')==revision_marker else retained).append(item)
        source=root/kind/'packed'/luaname;target=MOD/'lib'/luaname;path=target.relative_to(REPO).as_posix()
        changes.append({'source':source.relative_to(REPO).as_posix(),'target':path,
            'before_sha256':baseline[path]['sha256'],'after_sha256':sha(source)})
    expected=(53,112) if revision_marker=='nexus-native-r1' else (45,120)
    assert (len(changes),len(retained))==expected
    return {'changes':changes,'retained':retained}


def promote(root,execute):
    change=inventory(root)
    for item in change['retained']:
        assert sha(REPO/item['target'])==item['before_sha256']==item['after_sha256']
    for item in change['changes']:
        assert sha(REPO/item['target'])==item['before_sha256'],item['target']
    if execute:
        assert read(root/'offline-audit.json')['passed']
        assert read(root/'visual-review.json')['passed']
        assert read(root/'replacement.json')==change
        for item in change['changes']:
            shutil.copyfile(REPO/item['source'],REPO/item['target'])
            assert sha(REPO/item['target'])==item['after_sha256']
        write(root/'promotion-receipt.json',dict(change,applied=True,native_factorio_validation=False))
    else:write(root/'replacement.json',change)
    print(json.dumps({'promotion_applied':execute,'changed_pngs':43,'unchanged_pngs':120,'lua_tables':2}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--phase',choices=['prepare','render','refine','pack','promote'],required=True)
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args();root=args.root.resolve()
    if args.phase=='promote':promote(root,args.execute)
    else:globals()[args.phase](root)
