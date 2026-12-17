"""Pack reviewed native effects and four approved bodies; retain other assets."""
from pathlib import Path
import argparse
import json
import math
import shutil
import re
import numpy as np
import vivid_revision as common
from nexus_revision import verify as verify_native

REVISION='nexus-native-r1'


def review_bindings(root):
    """Acceptance identifies the exact selected and packed assets, not a prior pass."""
    return {name:common.sha(root/path) for name,path in {
        'selection_sha256':'selected-sources.json','replacement_sha256':'replacement.json',
        'flight_manifest_sha256':'flight/packed/manifest.json',
        'impact_manifest_sha256':'impact/packed/manifest.json'}.items()}


def provenance(root,item):
    source=root/item['source'];render=root/item['render']
    return dict(item,native_manifest_sha256=common.sha(source/'components.json'),
        native_recipe_sha256=common.sha(source/'recipe.json'),
        render_receipt_sha256=common.sha(render/'receipt.json'),
        render_manifest_sha256=common.sha(render/'Render/factorio-preset-render-manifest.json'))


def qualify(root,item,*,family,kind,tier=None,variant=None):
    source=root/item['source'];render=root/item['render']
    components=common.read(source/'components.json')
    session=common.read(source/'session.json')
    assert components['family']==session['family']==family,'Selected native family differs from its atlas slot'
    assert components['kind']==session['kind']==kind,'Selected native kind differs from its atlas slot'
    if kind=='impact':
        assert session['tier']==tier and session['variant']==variant,'Selected impact tier/variant differs from its atlas slot'
    verify_native(source)
    frames=components['frames']
    assert frames==list(range(frames[0],frames[0]+len(frames))),'Native export skipped ticks'
    timing=common.read(source/'particles.json')
    assert timing['fps']/timing['fps_base']==60
    for kind,component in components['components'].items():
        report=common.read(source/(kind+'-verification.json'))
        assert report['passed'] and report['neXus_loaded'] is False
        assert report['input_sha256']==component['sha256']==common.sha(source/component['file'])
        if kind=='particles':assert report['native_witness_checks'] and all(c['passed'] for c in report['native_witness_checks'])
    receipt=common.read(render/'receipt.json');manifest=common.read(render/'Render/factorio-preset-render-manifest.json')
    assert receipt['exit_code']==0 and manifest['preflight']['passed']
    assert receipt['source_sha256']==common.sha(source/'components.json')
    quality=manifest['scene']['render_quality']
    assert quality['profile']=='ultra' and quality['output_dimensions']==[256,256]
    assert quality['internal_dimensions']==[512,512] and quality['actual_cycles']['samples']==4096
    assert manifest['scene']['cycles_device']['scene_device']=='GPU'
    assert manifest['scene']['cycles_device']['include_cpu'] is False
    presentation=common.read(render/'Render/presentation.json')
    assert presentation['native_motion'] and presentation['reconstructed_motion'] is False
    if components['family']=='hexafluoride' and 'trails' in components['components']:
        assert presentation.get('native_color_consumed'),'Chemical history window is not consumed'
        recipe=common.read(source/'recipe.json')
        histories=[entry for entry in recipe['objects'] if entry['type']=='NX_TRAIL']
        assert histories and all(item.get('trail_vertex_color_mode')=='PER_VERTEX'
            and item.get('trail_no_thickness_color_data') is False
            for entry in histories for item in entry['settings']['trail_emitters']), 'Chemical history needs recorded per-point color'
    if components['family'] in {'oxyfluoride','hexafluoride','corrosive'} and 'volumes' in components['components']:
        groups=presentation.get('volume_lightgroups',[])
        poses=len(frames)+(1 if components.get('kind')=='flight' else 0)
        assert len(groups)==poses*2 and all(row['group']=='World' for row in groups), 'Volume emission is not routed into the exported Object pass'
    if 'meshes' in components['components']:
        meshes=common.read(source/components['components']['meshes']['manifest'])
        if any(len(obj.get('materials',[]))>1 for pose in meshes['poses'] for obj in pose['objects']):
            assert presentation.get('mesh_material_indices_preserved'),'Renderer did not preserve native face material assignments'
            assert presentation.get('verified_mesh_face_assignments',0)>0
    assert presentation['source_fps']==60 and presentation['animation_speed']==1
    assert presentation['source_manifest_sha256']==receipt['source_sha256']
    assert presentation['generator_sha256']==receipt['renderer_sha256']==common.sha(render/'source-snapshots/nexus_render.py')
    mapping=[r for r in presentation['mapping'] if not r.get('evidence_only')]
    assert len(mapping)==len(components['frames'])*2
    for index,frame in enumerate(components['frames']):
        rows=[r for r in mapping if r['index']==index]
        assert {r['role'] for r in rows}=={'base','glow'} and len(rows)==2
        assert all(r['source_frame']==frame and r['kind']==components['kind'] for r in rows)
    if components['kind'] in {'flight','body'}:
        assert components['seam_evidence_frame']==frames[-1]+1
        extra=[r for r in presentation['mapping'] if r.get('evidence_only')]
        assert len(extra)==2 and {r['role'] for r in extra}=={'base','glow'}
        assert all(r['index']==len(components['frames']) and r['source_frame']==components['seam_evidence_frame'] for r in extra)
    return render/'Render',mapping,len(components['frames'])


def flatten_residue(root,key,folder,mapping,role,count):
    """Compose native base/glow renders into the existing single residue layer.

    Color and alpha stay16bit. This is a declared texture composition, followed
    by byte-exact packing; no particle geometry or positions are synthesized.
    """
    destination=root/'derived'/key/'Object';destination.mkdir(parents=True,exist_ok=True)
    records=[];source_hashes=[]
    for index in range(count):
        arrays=[];paths=[]
        for channel in ['base','glow']:
            entry=next(r for r in mapping if r['index']==index and r['role']==channel)
            path=folder/'Object'/f'{entry["frame"]:04d}.png'
            pixels,depth,metadata=common.read_frame(path);assert depth==16
            arrays.append(pixels.copy().view('>u2').reshape(256,256,4).astype(np.float64)/65535)
            paths.append({'file':str(path),'sha256':common.sha(path)})
        base,glow=arrays;alpha=glow[:,:,3]+base[:,:,3]*(1-glow[:,:,3])
        colors=glow[:,:,:3]*glow[:,:,3,None]+base[:,:,:3]*base[:,:,3,None]*(1-glow[:,:,3,None])
        colors=np.divide(colors,alpha[:,:,None],out=np.zeros_like(colors),where=alpha[:,:,None]>0)
        merged=np.concatenate([colors,alpha[:,:,None]],axis=2)
        encoded=np.round(np.clip(merged,0,1)*65535).astype('>u2').view(np.uint8).reshape(256,256,8)
        for channel,offset in [('base',1),('glow',0)]:
            frame=(index+1)*2-offset;target=destination/f'{frame:04d}.png'
            common.write_frame(target,encoded if channel==role else np.zeros_like(encoded),16,metadata)
            records.append({'frame':frame,'index':index,'role':channel})
        source_hashes.append({'index':index,'sources':paths})
    common.write(destination.parent/'composition.json',{'method':'straight-alpha-over-16bit','role':role,'frames':source_hashes})
    return destination.parent,records


def pack(root):
    selection=common.read(root/'selected-sources.json')
    flight=common.read(root/'baseline-flight-manifest.json');impact=common.read(root/'baseline-impact-manifest.json')
    catalogue=common.read(root/'flight/catalogue.json');recipes={f['key']:f for f in catalogue['families']}
    for kind in ['flight','impact']:(root/kind/'packed').mkdir(parents=True,exist_ok=True)
    for family in flight['families']:
        key=family['key']
        # Older retained manifest revisions omitted this field even though the
        # shipping Lua already owned it. Preserve the actual startup attachment.
        lua=(root/'baseline-flight-assets.lua').read_text()
        section=lua.split('{key="'+key+'"',1)[1].split('    body=',1)[0]
        anchor=re.search(r'flight_body_anchor=([0-9.]+)',section)
        if anchor:family['flight_body_anchor']=float(anchor[1])
        kinds=(['body'] if key in common.BODY_KEYS else [])+(['flight','tracer','residue'] if key in common.KEYS else [])
        if kinds:
            retained=[s for s in family['sheets'] if s['kind'] not in kinds];replacements=[]
            proof='retained_effect_provenance' if key not in common.KEYS else (
                'baseline_render_provenance' if key in common.BODY_KEYS else 'retained_body_provenance')
            family[proof]={
                'baseline_manifest_sha256':common.sha(root/'baseline-flight-manifest.json'),
                'render_manifest_sha256':family.pop('render_manifest_sha256')}
            family['native_sources']={}
            for kind in kinds:
                folder,mapping,count=qualify(root,selection['flight'][key][kind],family=key,kind=kind)
                family['native_sources'][kind]=provenance(root,selection['flight'][key][kind])
                native=common.read(root/selection['flight'][key][kind]['source']/'components.json')
                if kind=='body':
                    recipes[key]['body_revision']=REVISION
                    if native.get('body_spec'):
                        spec=native['body_spec']
                        recipes[key].update(body_length=spec['length'],body_width=spec['width'],shape=spec['shape'])
                assert count in (48,72,96,120) if kind=='flight' else count=={'body':8,'tracer':6,'residue':12}[kind]
                if kind=='flight':recipes[key]['flight_frames']=count
                if kind=='residue':folder,mapping=flatten_residue(root,key,folder,mapping,recipes[key]['residue_role'],count)
                sheets=common.pack_group(root/'flight',folder,mapping,{},count,key+'-'+kind,
                    12 if kind=='flight' else count,tracer=kind=='tracer')
                for sheet in sheets:
                    sheet.update(kind=kind,revision=REVISION)
                    if kind=='body':sheet['rigid_body']=native.get('rigid_body',False)
                replacements+=sheets
            assert len(replacements)==(2 if 'body' in kinds else 0)+(5 if 'flight' in kinds else 0)
            family['sheets']=retained+replacements;family['revision']=REVISION
        for sheet in family['sheets']:
            if sheet.get('revision')!=REVISION:shutil.copyfile(common.OLD_FLIGHT/'packed'/sheet['filename'],root/'flight/packed'/sheet['filename'])
    for family in impact['families']:
        if family['key']=='arc':
            family['sheets']=[]
            family.pop('render_manifest_sha256',None);family['provenance']=REVISION
            family['native_sources']={}
            for tier,count in [('lean',12),('standard',24)]:
                family['native_sources'][tier]={}
                for variant in ['a','b']:
                    folder,mapping,actual=qualify(root,selection['impact'][tier][variant],
                        family='arc',kind='impact',tier=tier,variant=variant)
                    assert actual==count
                    family['native_sources'][tier][variant]=provenance(root,selection['impact'][tier][variant])
                    sheets=common.pack_group(root/'impact',folder,mapping,{},count,f'arc-{tier}-{variant}',6,terminal=True)
                    assert len(sheets)==2
                    for sheet in sheets:sheet.update(tier=tier,variant=variant,revision=REVISION)
                    family['sheets']+=sheets
            family['revision']=REVISION
        else:
            for sheet in family['sheets']:shutil.copyfile(common.OLD_IMPACT/'packed'/sheet['filename'],root/'impact/packed'/sheet['filename'])
    catalogue['presentation_revision']=REVISION
    catalogue['scope']='Seven native NeXus effect families; neutron, arc, corrosive and compound bodies; seven original bodies retained'
    catalogue['source_role']='Family labels, retained bodies and layer contract; native recipes are identified by the packed manifest'
    for key in common.KEYS:recipes[key]['effect_revision']=REVISION
    recipes['neutron'].update(body_revision=REVISION,body_length=.17,body_width=.136,
        shape='smooth-lens',color=[.06,.32,1.],effect='pulsed-ionization-wake')
    common.write(root/'flight/catalogue.json',catalogue)
    flight.update(presentation_revision=REVISION,catalogue_sha256=common.sha(root/'flight/catalogue.json'),quality='ultra')
    impact_catalogue=common.read(root/'impact/catalogue.json')
    impact_catalogue.update(revision=REVISION,
        scope='Native NeXus arc discharges only; ten impact families retained',
        source_role='Family labels, retained effects and layer contract; native arc recipes are identified by the packed manifest')
    next(f for f in impact_catalogue['families'] if f['key']=='arc')['effect_revision']=REVISION
    common.write(root/'impact/catalogue.json',impact_catalogue)
    impact.update(revision=REVISION,catalogue_sha256=common.sha(root/'impact/catalogue.json'))
    for kind,manifest in [('flight',flight),('impact',impact)]:
        common.write(root/kind/'packed/manifest.json',manifest)
        common.lua_records(root,kind,manifest,revision_marker=REVISION,generator='bullet-visuals/nexus_pack.py')
    common.write(root/'replacement.json',common.inventory(root,REVISION))
    print(json.dumps({'changed_pngs':51,'retained_pngs':112,'tables':2}),flush=True)


def promote(root,execute):
    inventory=common.inventory(root,REVISION)
    for item in inventory['retained']:
        assert common.sha(common.REPO/item['target'])==item['before_sha256']==item['after_sha256']
    for item in inventory['changes']:
        assert common.sha(common.REPO/item['target'])==item['before_sha256'],item['target']
    assert inventory==common.read(root/'replacement.json')
    if execute:
        binding=review_bindings(root)
        for name in ['offline-audit.json','visual-review.json','dedicated-review.json']:
            acceptance=common.read(root/name)
            assert acceptance['passed'] and acceptance.get('binding')==binding,name+' does not approve the current exact assets'
        for item in inventory['changes']:
            shutil.copyfile(common.REPO/item['source'],common.REPO/item['target'])
            assert common.sha(common.REPO/item['target'])==item['after_sha256']
        common.write(root/'promotion-receipt.json',dict(inventory,applied=True,native_factorio_validation=False))
    print(json.dumps({'promotion_applied':execute,'changed_pngs':51,'unchanged_pngs':112,'tables':2}),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,required=True)
    parser.add_argument('--promote',action='store_true');parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.promote:promote(args.root.resolve(),args.execute)
    else:
        assert not args.execute,'Use --promote with --execute'
        pack(args.root.resolve())
