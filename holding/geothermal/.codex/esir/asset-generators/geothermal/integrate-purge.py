"""Stage the reviewed purge model and its native catalogue without changing combat.

The long mechanical cycle belongs to stateless idle, not the attack-state clock.
Promotion requires revision-bound native behavior and appearance reviews.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re
import shutil
import subprocess
import sys
from PIL import Image

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
PROMOTION_GATES=('geometry','sprite_composition','native_connectivity','muzzle_alignment',
    'foam_appearance','native_behavior','performance','icon_appearance','optional_trim',
    'neighbor_clearance','frozen_states','presentation_inheritance','targeted_qc','asset_validation','impact_footprint')
digest=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()


def radius_contract():
    """Read the gameplay owner; artwork must never become a second balance source."""
    path=ROOT/'exotic-space-industries-remembrance/lib/geothermal-config.lua'
    text=path.read_text(encoding='utf-8')
    values={}
    for key in ('purge_radius','purge_reference_radius'):
        matches=re.findall(r'\b'+key+r'\s*=\s*([0-9]+(?:\.[0-9]+)?)\s*[,}]',text)
        if len(matches)!=1 or float(matches[0])<=0:
            raise ValueError('Expected one positive literal in the gameplay radius owner: '+key)
        values[key]=float(matches[0])
    return {'path':str(path.relative_to(ROOT)),'sha256':digest(path),**values}


def checked_evidence(entry):
    path=(ROOT/entry['path']).resolve()
    if not path.is_relative_to(ROOT) or not path.is_file() or digest(path)!=entry['sha256']:
        raise ValueError('Missing or changed impact-footprint evidence: '+str(path))
    return path


def footprint_native_catalogue_hash(record,catalogue,receipt):
    """Reuse unchanged footprint pixels only across benchmark/validator revisions.

    The original native catalogue/report keep their hashes. Any change to art,
    gameplay, source provenance or the footprint capture path needs new evidence.
    """
    current=digest(catalogue)
    if not receipt.get('native_catalogue'):return current
    native_path=checked_evidence(receipt['native_catalogue'])
    native_hash=digest(native_path)
    if native_hash==current:return current
    native=json.loads(native_path.read_text(encoding='utf8'))
    excluded={'implementation','completion_binding','sources'}
    if ({k:v for k,v in record.items() if k not in excluded}
            !={k:v for k,v in native.items() if k not in excluded}):
        raise ValueError('Footprint reuse changed media, gameplay or source provenance')
    before_sources,after_sources=native.get('sources',[]),record.get('sources',[])
    if len(before_sources)!=len(after_sources):
        raise ValueError('Footprint reuse changed source inventory')
    changed_sources=[]
    binder='.codex/esir/asset-generators/geothermal/bind-purge-completion.py'
    for before_source,after_source in zip(before_sources,after_sources):
        if before_source==after_source:continue
        if ({k:v for k,v in before_source.items() if k!='sha256'}
                !={k:v for k,v in after_source.items() if k!='sha256'}
                or Path(after_source['path']).as_posix()!=binder):
            raise ValueError('Footprint reuse changed source provenance')
        changed_sources.append(binder)
    if len(changed_sources)>1:raise ValueError('Duplicate footprint tooling source')
    def bindings(value):
        rows=value.get('implementation',[])
        result={Path(row['path']).as_posix():row['sha256'] for row in rows}
        if not rows or len(result)!=len(rows):
            raise ValueError('Footprint reuse requires unique implementation bindings')
        return result
    before,after=bindings(native),bindings(record)
    if set(before)!=set(after):raise ValueError('Footprint reuse changed implementation inventory')
    changed=sorted(name for name in before if before[name]!=after[name])
    allowed={'scripts/qc/geothermal-presentation/visual-purge-performance.lua',
        'scripts/qc/geothermal-presentation/performance.py',
        '.codex/esir/asset-generators/geothermal/integrate-purge.py'}
    reuse=receipt.get('tooling_reuse',{})
    if (not changed or not set(changed)<=allowed or reuse.get('verdict')!='pass'
            or len(set(reuse.get('reviewers',[])))<2
            or reuse.get('catalogue_sha256')!=current
            or reuse.get('native_catalogue_sha256')!=native_hash
            or reuse.get('changed_implementation')!=changed
            or reuse.get('changed_sources',[])!=changed_sources):
        raise ValueError('Need reviewed benchmark-only footprint reuse')
    return native_hash


def validate_impact_footprint(record,catalogue,receipt):
    """Require a review bound to these variants and the native gameplay radius.

    Numeric agreement is a custody check. Independent reviewers still decide
    whether the documented substantial footprint excludes mist and looks right.
    """
    owner=radius_contract()
    if (record.get('impact_footprint',{}).get('owner')!=owner
            or receipt.get('owner')!=owner or receipt.get('catalogue_sha256')!=digest(catalogue)):
        raise ValueError('Impact review is not bound to this catalogue and gameplay owner')
    radius=owner['purge_radius']
    if record['purge'].get('impact_radius')!=radius:
        raise ValueError('Staged radius differs from gameplay owner')
    if (receipt.get('schema')!=1 or receipt.get('verdict')!='pass'
            or len(set(receipt.get('reviewers',[])))<2 or receipt.get('engine_version')!='2.1.24'
            or not receipt.get('run_id') or not re.fullmatch(r'[0-9a-f]{64}',receipt.get('input_sha256',''))):
        raise ValueError('Need independent, exact-engine native impact review')
    native=receipt.get('native_radius',{})
    if any(type(native.get(key)) not in (int,float) or native[key]!=radius for key in ('config','initial','recurring','guide')):
        raise ValueError('Native damage, guide and config radii differ')
    native_catalogue_hash=footprint_native_catalogue_hash(record,catalogue,receipt)
    report=json.loads(checked_evidence(receipt['native_report']).read_text())
    if (report.get('passed') is not True or report.get('run_id')!=receipt['run_id']
            or report.get('input_hash')!=receipt['input_sha256'] or report.get('engine_version')!='2.1.24'
            or report.get('catalogue_sha256')!=native_catalogue_hash
            or report.get('native_radius')!={key:native[key] for key in ('config','initial','recurring')}):
        raise ValueError('Need a successful exact-catalogue native radius report')
    log=checked_evidence(report['native_radius_log']).read_text(encoding='utf-8')
    radii=re.findall(r'ESIR_PURGE_RADII ([0-9.]+) ([0-9.]+) ([0-9.]+)',log)
    if len(radii)!=1 or any(float(v)!=radius for v in radii[0]):
        raise ValueError('Native log differs from radius report')
    marker=json.loads(checked_evidence(receipt['native_marker']).read_text())
    if (marker.get('passed') is not True or marker.get('run_id')!=receipt['run_id']
            or marker.get('input_hash')!=receipt['input_sha256']
            or marker.get('engine_version',marker.get('engine'))!='2.1.24'
            or not any(frame.get('debug_radius') and frame.get('guide_radius')==radius
                and frame.get('config_radius')==radius for frame in marker.get('frames',[]))):
        raise ValueError('Need actual native guide-radius observations from this run')
    retained={str(Path(item['path']).resolve()):item['sha256'] for item in report.get('retained_captures',[])}
    observations={Path(frame['path']).name:frame for frame in marker['frames']}
    if len(retained)!=len(report.get('retained_captures',[])) or len(observations)!=len(marker['frames']):
        raise ValueError('Native capture paths and marker basenames must be unique')
    used=set()
    foam=record['purge']['foam']
    atlases=[foam['splash'],*foam.get('additional_splashes',[])]
    expected={item['body']:next(f['sha256'] for f in record['files'] if f['target']==item['body']) for item in atlases}
    variants=receipt.get('variants',[])
    if len(variants)!=len(expected) or {v.get('body') for v in variants}!=set(expected):
        raise ValueError('Impact review must cover every complete landing variant exactly once')
    for variant in variants:
        index=next(i for i,part in enumerate(atlases,1) if part['body']==variant['body'])
        part=atlases[index-1]
        expected_variant={'index':index,'body':part['body'],'body_sha256':expected[part['body']],
            'scale':part['scale'],'shift':part['shift']}
        if (variant.get('body_sha256')!=expected[variant['body']] or variant.get('verdict')!='pass'
                or not variant.get('measurement_method') or variant.get('excluded_mist') is not True):
            raise ValueError('Missing substantial-footprint review or changed variant')
        # The recorded measurement interval must contain the authoritative radius.
        # Its method and uncertainty are reviewed, never inferred from atlas bounds.
        interval=variant.get('measured_radius_interval_tiles',[])
        if (len(interval)!=2 or any(type(v) not in (int,float) or not math.isfinite(v) for v in interval)
                or not 0<interval[0]<=radius<=interval[1]):
            raise ValueError('Reviewed substantial footprint does not agree with gameplay radius')
        for state in ('peak','collapse'):
            captures=variant.get(state,{})
            if set(captures)!= {'clean','diagnostic'}:
                raise ValueError('Need paired clean/diagnostic peak and collapse evidence')
            for role,entry in captures.items():
                path=checked_evidence(entry)
                frame=observations.get(path.name,{})
                if (str(path) in used or retained.get(str(path))!=entry['sha256']
                        or frame.get('kind')!='isolated-footprint' or frame.get('phase')!=state
                        or frame.get('variant')!=expected_variant or frame.get('debug_radius')!=(role=='diagnostic')
                        or frame.get('impact_age')!=({'peak':14,'collapse':32}[state]+(role=='diagnostic'))
                        or frame.get('tick',0)-frame.get('first_impact_tick',0)!=frame.get('impact_age')
                        or not frame.get('target_position') or frame.get('config_radius')!=radius
                        or frame.get('effect_position')!=frame.get('target_position')
                        or role=='diagnostic' and frame.get('guide_radius')!=radius):
                    raise ValueError('Footprint capture lacks matching native phase, variant, age or retained pixels')
                used.add(str(path))


def landing_anchor_shifts(receipt_path,foam_bundle):
    """Bind a fixed grounded-primary anchor without rewriting crop math or pixels."""
    record=json.loads(receipt_path.read_text())
    if (record.get('schema')!=1 or record.get('kind')!='purge-landing-anchor'
            or record.get('neXus_loaded') is not False
            or record.get('coordinates')!='raw canvas pixels, origin top left, Y downward'
            or not record.get('method') or not record.get('variants')):
        raise ValueError('Expected a measured clean-Blender landing anchor receipt')
    shifts={}
    finite=lambda v:isinstance(v,(int,float)) and not isinstance(v,bool) and math.isfinite(v)
    for row in record['variants']:
        name=row['variant']
        if name not in ('splash','splash-2','splash-3','splash-4') or name in shifts:
            raise ValueError('Unexpected or duplicate landing anchor variant')
        paths={key:checked_evidence(row[key]) for key in
            ('preparation','blend','render_manifest','render_completion','crop_manifest','atlas','preset')}
        checked_evidence(record['generator'])
        crop_path=(foam_bundle/name/'crop-manifest.json').resolve()
        # Byte-identical packing may be reused in a new complete composition.
        # The measurement remains bound to immutable pixels and crop geometry.
        if digest(crop_path)!=row['crop_manifest']['sha256']:
            raise ValueError('Anchor belongs to another packed variant')
        crop=json.loads(crop_path.read_text());render=json.loads(paths['render_manifest'].read_text())
        preparation=json.loads(paths['preparation'].read_text())
        completion=json.loads(paths['render_completion'].read_text())
        source=json.loads((crop_path.parent/'nexus-source.json').read_text())
        if (crop['source_manifest_sha256']!=digest(paths['render_manifest'])
                or source['crop_manifest_sha256']!=digest(crop_path)
                or source['preparation_sha256']!=digest(paths['preparation'])
                or source['render_completion_sha256']!=digest(paths['render_completion'])
                or preparation['blend_sha256']!=digest(paths['blend'])
                or completion['render_manifest_sha256']!=digest(paths['render_manifest'])
                or (ROOT/crop['passes']['Object']['path']).resolve()!=paths['atlas']
                or crop['passes']['Object']['sha256']!=digest(paths['atlas'])
                or Path(render['preset_blend']).resolve()!=paths['preset']
                or row['canvas_dimensions']!=crop['source_dimensions']
                or row['crop_shift']!=crop['shift']):
            raise ValueError('Landing anchor custody or source dimensions changed')
        for key in ('canvas_dimensions','anchor_pixels','crop_shift','correction_tiles','final_shift'):
            if len(row[key])!=2 or not all(finite(v) for v in row[key]):
                raise ValueError('Landing anchor coordinates must be finite pairs')
        if not finite(crop['scale']) or crop['scale']<=0:
            raise ValueError('Landing anchor requires a positive native scale')
        if any(n<=0 or not 0<=a<=n for n,a in zip(row['canvas_dimensions'],row['anchor_pixels'])):
            raise ValueError('Measured anchor lies outside the source canvas')
        correction=[(n/2-a)*crop['scale']/32 for n,a in zip(row['canvas_dimensions'],row['anchor_pixels'])]
        final=[a+b for a,b in zip(crop['shift'],correction)]
        if any(abs(a-b)>1e-6 for actual,expected in
               ((correction,row['correction_tiles']),(final,row['final_shift'])) for a,b in zip(actual,expected)):
            raise ValueError('Anchor must preserve crop shift and apply one native pixel conversion')
        pose_number=row.get('pose')
        if type(pose_number) is not int or not 1<=pose_number<=len(preparation['poses']):
            raise ValueError('Anchor requires a valid positive integer pose')
        pose=preparation['poses'][pose_number-1]
        declared=preparation['presentation_preparation']
        geometry=row.get('geometry',{})
        component=next((o for o in pose.get('objects',[]) if o['name']==geometry.get('component')),None)
        matrix=geometry.get('evaluated_matrix',[])
        ground=geometry.get('ground_anchor_world',[])
        held=declared.get('held_components',{}).get(geometry.get('component','').removeprefix('landing_'),{})
        if (pose['source_frame']!=row['source_frame'] or row['source_frame']!=declared['collapse_source_frame']
                or not isinstance(ground,list) or len(ground)!=3 or not all(finite(v) for v in ground) or ground[2]!=0
                or geometry.get('evaluated_pose')!=pose_number
                or geometry.get('evaluated_scene')!=declared.get('owning_scene','NeXus independent poses landing preparation')
                or component is None or component.get('type')!='MESH'
                or not component.get('source','').startswith('nxMesher_mesh')
                or type(held.get('first_vertex')) is not int or held['first_vertex']<0
                or geometry.get('first_vertex')!=held['first_vertex']
                or len(matrix)!=4 or any(len(r)!=4 for r in matrix)
                or any(not finite(v) for r in matrix for v in r)
                or any(abs(a-b)>1e-6 for r,s in zip(matrix,component['matrix_world']) for a,b in zip(r,s))):
            raise ValueError('Anchor needs a declared primary ground measurement')
        shifts[name]=final
    expected={'splash',*(name for name in ('splash-2','splash-3','splash-4') if (foam_bundle/name).exists())}
    if set(shifts)!=expected:
        raise ValueError('Measure every staged landing variant exactly once')
    return shifts


def stage(bundle,raw,fit,foam_bundle=None,prepared=None,omit_mask=False,presentation_offset=(0,0),landing_anchors=None):
    reviews=json.loads((bundle/'raw-review.json').read_text())
    assets={'muzzle':{'center':[0,-1.45*fit/math.sqrt(2)],'length':1.44*fit},
        'icon':'items/geothermal-purge-turret.png'}
    owner=radius_contract()
    assets['impact_radius']=owner['purge_radius']
    files=[];sources=[{'path':owner['path'],'sha256':owner['sha256']}]
    inventory=[('base','base','base',8,8),('idle','idle','idle',16,16),('motion','attack-atlas','attack',512,16)]
    pilot=False
    if prepared:
        assert fit==1, 'Replacement geometry is uniformly fitted before rendering; do not apply the legacy fit again'
        metadata=prepared/'prepared.json'; declaration=json.loads(metadata.read_text())
        render_source=raw/'replacement-source.json'; rendered=json.loads(render_source.read_text())
        assert rendered['bindings'][str(metadata.resolve())]==digest(metadata)
        assert declaration['prepared_sha256']==digest(prepared/'prepared.blend')
        assert str(prepared.resolve())==rendered['prepared']
        directions=rendered['direction_count'];pilot=rendered['pilot']
        assert directions==(16 if pilot else declaration['direction_count'])
        assets.update(muzzle=declaration['muzzle'],head_shifts=declaration['head_shifts'],direction_count=directions,
            inlet_layout=declaration.get('inlet_layout'))
        if not pilot:
            assets['work_light']={'size':24,'intensity':.6,'color':[1,.98,.92]}
        inventory=[('base','base','base',8,8),('idle','idle','idle',directions,directions)]
        sources.extend({'path':str(path.relative_to(ROOT)),'sha256':digest(path)} for path in (metadata,render_source))
    for name,directory,review_name,frames,directions in inventory:
        path=bundle/directory/'crop-manifest.json';crop=json.loads(path.read_text())
        review=next(row for row in reviews if row['role']==review_name)
        assert review['raw_appearance']=='pass' and review['render_manifest_sha256']==crop['source_manifest_sha256']
        assert crop['frames']==frames and crop['directions']==directions and not crop['split_directions']
        row={'width':crop['frame_width'],'height':crop['frame_height'],'columns':crop['columns'],
            'scale':crop['scale']*fit,'shift':[value*fit for value in crop['shift']]}
        for role,key,suffix in (('Object','body',''),('Shadow','shadow','_shadow'),('ColorMask','mask','_mask')):
            if role not in crop['passes']:
                assert role=='ColorMask';continue
            if key=='mask' and omit_mask:continue
            entry=crop['passes'][role];source=ROOT/entry['path']
            assert digest(source)==entry['sha256']
            with Image.open(source) as sheet:
                assert sheet.width==row['width']*row['columns']
                assert sheet.height==row['height']*((frames+row['columns']-1)//row['columns'])
                assert max(sheet.size)<=8192
            target=f'entities/geothermal/purge-turret/{name}{suffix}.png';row[key]=target
            files.append({'source':str(source.relative_to(ROOT)),'target':target,'sha256':entry['sha256']})
        assets[name]=row;sources.append({'path':str(path.relative_to(ROOT)),'sha256':digest(path)})
    if foam_bundle:
        anchor_shifts=landing_anchor_shifts(landing_anchors,foam_bundle) if landing_anchors else {}
        if landing_anchors:
            sources.append({'path':str(landing_anchors.relative_to(ROOT)),'sha256':digest(landing_anchors)})
        assets['foam']={}
        families=['spine','particle','splash']
        additional=[name for name in ('splash-2','splash-3','splash-4') if (foam_bundle/name).exists()]
        assert additional==['splash-'+str(index) for index in range(2,2+len(additional))], 'Landing variant inventory must be contiguous from splash-2'
        families.extend(additional)
        for name in families:
            path=foam_bundle/name/'crop-manifest.json';crop=json.loads(path.read_text())
            assert crop['frames']==32 and crop['directions']==1
            entry=crop['passes']['Object'];source=ROOT/entry['path'];assert digest(source)==entry['sha256']
            row={'width':crop['frame_width'],'height':crop['frame_height'],'columns':crop['columns'],
                'scale':crop['scale'],'shift':anchor_shifts.get(name,crop['shift']),'body':f'entities/geothermal/purge-turret/foam-{name}.png'}
            if name.startswith('splash-'):
                assets['foam'].setdefault('additional_splashes',[]).append(row)
            else:
                assets['foam'][name]=row
            files.append({'source':str(source.relative_to(ROOT)),'target':row['body'],'sha256':entry['sha256']})
            sources.append({'path':str(path.relative_to(ROOT)),'sha256':digest(path)})
            nexus=foam_bundle/name/'nexus-source.json'
            if nexus.is_file():
                provenance=json.loads(nexus.read_text())
                expected_family='splash' if name.startswith('splash-') else name
                assert provenance['family']==expected_family and provenance['crop_manifest_sha256']==digest(path)
                for key in ('preparation','verification','render_completion'):
                    witness=Path(provenance[key]);assert witness.is_relative_to(ROOT)
                    assert digest(witness)==provenance[key+'_sha256'], 'NeXus foam custody changed: '+key
                    sources.append({'path':str(witness.relative_to(ROOT)),'sha256':digest(witness)})
                if provenance.get('terminal_visibility'):
                    terminal=provenance['terminal_visibility'];witness=Path(terminal['path'])
                    assert witness.is_relative_to(ROOT) and digest(witness)==terminal['sha256']
                    sources.append({'path':str(witness.relative_to(ROOT)),'sha256':digest(witness)})
                if provenance.get('endpoint_treatment'):
                    from spine_alpha import validate
                    endpoint=provenance['endpoint_treatment']
                    witness=Path(endpoint['path'])
                    assert witness.is_relative_to(ROOT) and digest(witness)==endpoint['sha256']
                    treatment=json.loads(witness.read_text())
                    assert name=='spine' and validate(treatment)==32
                    assert treatment['output_sha256']==entry['sha256']
                    assert (treatment['width'],treatment['height'],treatment['scale'],treatment['shift'])==(
                        row['width'],row['height'],row['scale'],row['shift'])
                    for proof in (treatment['untreated_crop'],treatment['crop_reference']):
                        checked_evidence(proof)
                        sources.append({'path':str(Path(proof['path']).relative_to(ROOT)),'sha256':proof['sha256']})
                    sources.append({'path':str(witness.relative_to(ROOT)),'sha256':digest(witness)})
                    sources.append({'path':str((HERE/'spine_alpha.py').relative_to(ROOT)),'sha256':digest(HERE/'spine_alpha.py')})
                sources.append({'path':str(nexus.relative_to(ROOT)),'sha256':digest(nexus),
                    'nexus_provenance':provenance})
    # Reuse unchanged model renders while calibrating their common native anchor.
    # Move the complete assembly and measured muzzle together, never just a cap
    # or one half of the independently aimed mechanism. The original GLB and
    # native pipe connection coordinates remain authoritative.
    if any(presentation_offset):
        assert prepared, 'Presentation translation is only supported by the measured replacement'
        assert all(abs(value)<=1 for value in presentation_offset)
        assets['base']['shift']=[a+b for a,b in zip(assets['base']['shift'],presentation_offset)]
        for mapping in (assets['head_shifts'],assets['muzzle']['center']):
            for direction,shift in mapping.items():
                mapping[direction]=[a+b for a,b in zip(shift,presentation_offset)]
    icon_dir=bundle/'icon';icon_dir.mkdir(exist_ok=True)
    base=raw/'base/Object/0001.png';head=raw/'idle/Object/0001.png'
    with Image.open(base) as image:canvas=image.convert('RGBA')
    with Image.open(head) as image:
        assert image.size==canvas.size
        # Icon source art retains its original shared frame: the native anchor
        # translation is not a relative displacement between body and head.
        shift=[a-b for a,b in zip(assets.get('head_shifts',{}).get('north',[0,0]),presentation_offset)]
        manifest=json.loads((raw/'idle/factorio-preset-render-manifest.json').read_text())
        pixels=image.width/manifest['ortho_scale']
        canvas.alpha_composite(image.convert('RGBA'),dest=tuple(round(value*pixels) for value in shift))
    composition=icon_dir/'model-composition.png';canvas.save(composition)
    icon=icon_dir/'geothermal-purge-turret.png'
    subprocess.run([sys.executable,str(ROOT/'.codex/skills/esir-item-icon-prep/scripts/build_factorio_item_icon.py'),
        '--source',str(composition),'--output',str(icon),'--preview',str(icon_dir/'preview.png')],check=True,capture_output=True)
    files.append({'source':str(icon.relative_to(ROOT)),'target':assets['icon'],'sha256':digest(icon)})
    implementation=[ROOT/'exotic-space-industries-remembrance/prototypes/geothermal.lua',
        ROOT/'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
        ROOT/'exotic-space-industries-remembrance/prototypes/geothermal-graphics.lua',Path(__file__)]
    implementation.extend(ROOT/'scripts/qc/geothermal-presentation'/name for name in (
        'adapter.py','data.lua','purge-source.lua','purge-stream-source.lua','purge-data.lua','purge-runtime.lua','render.py','visual-purge.lua',
        'purge-calibration-data.lua','visual-purge-calibration.lua','purge-fit-data.lua','visual-purge-fit.lua',
        'purge-density-data.lua','visual-purge-density.lua','purge-onset-data.lua','visual-purge-onset.lua',
        'visual-purge-rescue.lua','visual-purge-moving.lua','visual-purge-parity.lua','visual-purge-cold.lua',
        'visual-purge-performance.lua','performance.py','visual-purge-night-cycle.lua','purge_shipping.py'))
    implementation.append(ROOT/'scripts/qc/factorio-2.1/native_client.py')
    return {'purge':assets,'files':files,'uniform_fit':fit,'presentation_offset':list(presentation_offset),'sources':sources,
        'implementation':[{'path':str(path.relative_to(ROOT)),'sha256':digest(path)} for path in implementation],
        'icon_sources':[{'path':str(p.relative_to(ROOT)),'sha256':digest(p)} for p in (base,head)],
        'motion_role':('Static independently aimed head in every native state; donor clocks unchanged' if prepared else
            'Stateless folded mechanism; ready/firing head static; original attack speed retained'),
        'pilot':pilot,'optional_trim':'omitted' if omit_mask else 'included when present',
        'impact_footprint':{'status':'unverified','owner':owner,
            'meaning':'Intended native comparison radius; not an appearance approval'},
        'native_appearance':'unverified','promotion':False}


def review_verdict(review, name):
    """Only the explicitly deferred stream-tip finding may qualify appearance."""
    value=review.get(name) if name=='native_appearance' else review.get('gates',{}).get(name,{}).get('verdict')
    if value=='pass':return
    if name not in ('native_appearance','foam_appearance') or value!='intentional-exception':
        raise ValueError('Incomplete purge promotion gate: '+name)
    exception=review.get('appearance_exception',{})
    if (exception.get('id')!='purge-stream-tip-overrun'
            or exception.get('decision')!='deferred-by-user'
            or exception.get('catalogue_sha256')!=review.get('catalogue_sha256')
            or not exception.get('reason') or exception.get('all_other_appearance_checks')!='pass'):
        raise ValueError('Need the exact-catalogue user-directed stream-tip exception')
    authorization=json.loads(checked_evidence(exception['authorization']).read_text(encoding='utf8'))
    if (authorization.get('id')!=exception['id']
            or authorization.get('decision')!='deferred-by-user'
            or authorization.get('instruction')!='skip changing the stream further'
            or authorization.get('scope')!='Keep the current r5 stream while finishing purge integration'):
        raise ValueError('Appearance exception does not match the recorded user instruction')


def promote(record,catalogue,review_path,execute=False):
    """Validate all inputs before copying the exact derivative; never stage it again."""
    assert not record['pilot'], 'Alignment pilots cannot become shipping artwork'
    assert 2<=len(record['purge']['foam'].get('additional_splashes',[]))<=3, 'Final purge needs three or four reviewed landing variants'
    review=json.loads(review_path.read_text(encoding='utf8'))
    assert review['catalogue_sha256']==digest(catalogue) and review['reviewer']
    assert all(review[key]=='pass' for key in ('native_behavior','icon_appearance'))
    review_verdict(review,'native_appearance')
    assert len(set(review.get('appearance_reviewers',[])))>=2, 'Main and independent appearance reviews are required'
    for name in PROMOTION_GATES:
        gate=review.get('gates',{}).get(name,{})
        review_verdict(review,name)
        assert gate.get('evidence'), 'Missing purge promotion evidence: '+name
        for evidence in gate['evidence']:checked_evidence(evidence)
    for key in ('native_behavior_evidence','native_appearance_evidence'):checked_evidence(review[key])
    footprint_path=checked_evidence(review['impact_footprint_receipt'])
    assert review['impact_footprint_receipt'] in review['gates']['impact_footprint']['evidence']
    validate_impact_footprint(record,catalogue,json.loads(footprint_path.read_text()))
    for group in ('implementation','sources'):
        assert record.get(group), 'Missing catalogue custody: '+group
        for evidence in record[group]:checked_evidence(evidence)
    graphics=(ROOT/'exotic-space-industries-remembrance-graphics-7/graphics').resolve()
    copies=[];seen=set()
    for entry in record['files']:
        source=checked_evidence({'path':entry['source'],'sha256':entry['sha256']})
        target=(graphics/entry['target']).resolve()
        if not target.is_relative_to(graphics) or target in seen:
            raise ValueError('Invalid or repeated shipping media target '+entry['target'])
        seen.add(target);copies.append((source,target))
    assert copies, 'Empty shipping inventory'
    if not execute:return
    for source,target in copies:
        target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'));import runner
    target=ROOT/'exotic-space-industries-remembrance/prototypes/geothermal-purge-assets.lua'
    target.write_text('-- Generated by integrate-purge.py from exact-catalogue reviewed native evidence.\nreturn '+runner.lua({'purge':record['purge']})+'\n',encoding='utf8')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',type=Path)
    parser.add_argument('--raw',type=Path)
    parser.add_argument('--promote-catalogue',type=Path,help='Validate/promote an immutable complete derivative without rebuilding it')
    parser.add_argument('--review',type=Path)
    parser.add_argument('--foam-bundle',type=Path)
    parser.add_argument('--landing-anchors',type=Path,help='Exact-source grounded-primary measurements; applies one fixed shift per landing variant')
    parser.add_argument('--fit',type=float,help='Legacy uniform fit; replacement uses its prepared geometry at 1.0')
    parser.add_argument('--prepared',type=Path,help='Replacement prepared directory with measured muzzle and port inventory')
    parser.add_argument('--omit-mask',action='store_true',help='Omit optional ownership trim without changing the authored body')
    parser.add_argument('--presentation-offset',type=float,nargs=2,default=(0,0),metavar=('X','Y'),
        help='Common native assembly/muzzle translation in tiles; does not modify mesh geometry or ports')
    parser.add_argument('--execute',action='store_true')
    args=parser.parse_args()
    if args.promote_catalogue:
        if any((args.bundle,args.raw,args.foam_bundle,args.landing_anchors,args.prepared,
                args.fit is not None,args.omit_mask,tuple(args.presentation_offset)!=(0,0))):
            parser.error('--promote-catalogue cannot be combined with staging options')
        if not args.review:parser.error('--promote-catalogue requires --review')
        catalogue=args.promote_catalogue.resolve()
        assert catalogue.is_relative_to(ROOT/'output') and catalogue.is_file()
        record=json.loads(catalogue.read_text(encoding='utf8'))
        promote(record,catalogue,args.review.resolve(),args.execute)
        print(json.dumps({'files':len(record['files']),'catalogue':str(catalogue.relative_to(ROOT)),
            'catalogue_sha256':digest(catalogue),'executed':args.execute,'mode':'exact-catalogue'}))
        return
    if not args.bundle or not args.raw:parser.error('Staging requires --bundle and --raw')
    bundle=args.bundle.resolve();raw=args.raw.resolve()
    if args.landing_anchors and not args.foam_bundle:
        parser.error('--landing-anchors requires --foam-bundle')
    assert bundle.is_relative_to(ROOT/'output') and raw.is_relative_to(ROOT/'.factorio-qc/managed')
    fit=args.fit if args.fit is not None else (1 if args.prepared else .85)
    assert .5<=fit<=1.2
    record=stage(bundle,raw,fit,args.foam_bundle.resolve() if args.foam_bundle else None,
        args.prepared.resolve() if args.prepared else None,args.omit_mask,args.presentation_offset,
        args.landing_anchors.resolve() if args.landing_anchors else None)
    catalogue=bundle/'native-catalogue.json';catalogue.write_text(json.dumps(record,indent=2)+'\n')
    if args.execute:
        assert args.foam_bundle,'Complete purge promotion requires the approved foam family'
        assert args.review,'Promotion needs a current native and icon review'
        promote(record,catalogue,args.review.resolve(),True)
    print(json.dumps({'files':len(record['files']),'catalogue':str(catalogue.relative_to(ROOT)),
        'catalogue_sha256':digest(catalogue),'executed':args.execute}))


if __name__=='__main__':main()
