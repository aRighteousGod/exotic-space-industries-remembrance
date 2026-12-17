"""Stage one independently verified NeXus family for the existing purge catalogue.

Use the shared geothermal crop/atlas packer. Preserve raw pixels, source mapping,
point-cloud inventories and clean-reload provenance; do not claim appearance or
promote artwork. The private native fixture consumes the resulting crop manifest.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path.insert(0,str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame


def has_alpha(path):
    data,depth,_=read_frame(path)
    return bool(np.any(data[:,:,-(depth//8):]))


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--family',choices=('spine','particle','splash'),required=True)
parser.add_argument('--render',type=Path,required=True,help='Completed NeXus preset output, containing Render/')
parser.add_argument('--preparation',type=Path,required=True)
parser.add_argument('--terminal-visibility',type=Path,help='Independent exact-source/alpha evidence for undeclared terminal landing emptiness')
parser.add_argument('--endpoint-feather',type=float,default=0,help='Explicit alpha-only spine endpoint treatment after exact packing')
parser.add_argument('--crop-reference',type=Path,help='Keep a previously reviewed spine crop and native anchor')
parser.add_argument('--output',type=Path,required=True,help='Fresh per-family destination in repository output')
args = parser.parse_args()
args.render,args.preparation,args.output = (p.resolve() for p in (args.render,args.preparation,args.output))
if not args.output.is_relative_to(ROOT/'output') or args.output.exists():
    raise ValueError('Use a fresh output family directory under repository output')
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prepared = json.loads(args.preparation.read_text())
verify_path = args.render/'source-verification.json'
verified = json.loads(verify_path.read_text())
render_result = json.loads((args.render/'render-result.json').read_text())
source = args.render/'Render'
manifest_path = source/'factorio-preset-render-manifest.json'
manifest = json.loads(manifest_path.read_text())
if args.endpoint_feather and (args.family!='spine' or not args.crop_reference):
    raise ValueError('Endpoint treatment requires a spine and a reviewed crop reference')
completion_path = args.render/'render-completion.json'
completion = json.loads(completion_path.read_text())
admission = completion['admission']
if (not verified['passed'] or render_result['exit_code']!=0
        or verified['manifest_sha256']!=sha(args.preparation)
        or verified['input_sha256']!=sha(args.preparation.with_suffix('.blend'))
        or prepared['blend_sha256']!=verified['input_sha256']
        or Path(manifest['source']).resolve()!=args.preparation.with_suffix('.blend')):
    raise ValueError('Preparation, render and independent verification are not bound to the same source')
if (completion['admission_sha256']!=sha(args.render/'render-admission.json')
        or completion['render_manifest_sha256']!=sha(manifest_path)
        or completion['render_result_sha256']!=sha(args.render/'render-result.json')
        or admission['verification_sha256']!=sha(verify_path)
        or admission['preparation_sha256']!=sha(args.preparation)
        or admission['blend_sha256']!=prepared['blend_sha256']
        or manifest['normalization']['enabled']):
    raise ValueError('Render admission/completion differs, or source dimensions were normalized')
for item in completion['raw']:
    path = (args.render/item['path']).resolve()
    if not path.is_relative_to(source) or sha(path)!=item['sha256']:
        raise ValueError('Rendered pixels changed after completion')
presentation = prepared['presentation_preparation']
reference = (args.family=='spine' and len(prepared['poses'])==33
             and presentation.get('production_poses')==list(range(1,33))
             and presentation.get('natural_next_reference_pose')==33)
expected_frames = 33 if reference else 32
if len(prepared['poses'])!=expected_frames or manifest['frames']!=expected_frames or manifest['directions']!=1:
    raise ValueError('Need32 production frames, with only an explicitly declared optional spine reference pose')
empty = set(presentation['declared_transparent_poses'])
terminal=None
if args.terminal_visibility:
    terminal=json.loads(args.terminal_visibility.read_text())
    poses=terminal.get('terminal_poses',[])
    if (args.family!='splash' or terminal.get('passed') is not True or terminal.get('kind')!='terminal-visibility'
            or terminal.get('neXus_loaded') is not False
            or terminal.get('preparation_sha256')!=sha(args.preparation)
            or terminal.get('source_sha256')!=prepared['blend_sha256']
            or terminal.get('verification_sha256')!=sha(args.preparation.with_name(args.preparation.stem+'-verification.json'))
            or terminal.get('render_completion_sha256')!=sha(completion_path)
            or not poses or poses!=list(range(poses[0],33)) or poses[0]<2
            or [p['pose'] for p in terminal.get('evidence',[])]!=poses):
        raise ValueError('Terminal visibility needs complete, contiguous exact-source evidence')
    for pose in terminal['evidence']:
        original=prepared['poses'][pose['pose']-1]
        if (pose['source_frame']!=original['source_frame']
                or [p['name'] for p in pose['components']]!=[p['name'] for p in original['objects']]
                or any(p['attribute']!='ei_foam_visibility' or p['maximum'] not in (None,0)
                    or p['maximum'] is None and p['values']!=0 for p in pose['components'])):
            raise ValueError('Terminal visibility must account for every source component')
    empty.update(poses)
roles = {'Object':'object','Shadow':'shadow'}
roles = {folder:role for folder,role in roles.items() if role in manifest['passes']}
if 'Object' not in roles or set(roles.values())!=set(manifest['passes']):
    raise ValueError('Purge foam expects body and optional shadow passes only')
args.output.mkdir(parents=True)
visibility = {}
for folder in roles:
    files = sorted((source/folder).glob('*.png'))
    if [p.name for p in files]!=[f'{i:04d}.png' for i in range(1,expected_frames+1)]:
        raise ValueError('Incomplete or unexpected pass inventory: '+folder)
    visibility[folder] = {}
    nonempty_view = None
    for path in files:
        if has_alpha(path):
            nonempty_view = path
            break
    if nonempty_view is None:
        raise ValueError('Entire pass is empty; omit its renderer pass instead of inventing visibility')
    for index,path in enumerate(files,1):
        pose = prepared['poses'][index-1]
        if pose['pose']!=index:
            raise ValueError('Preparation poses must be contiguous and ordered')
        visible = has_alpha(path)
        if visible!=(index not in empty):
            raise ValueError(f'Unexpected rendered visibility: {folder}/{path.name}')
        entry = {'state':'visible' if visible else 'not-present',
                 'reason':'Prepared NeXus components; appearance unverified' if visible else
                    'Declared transparent endpoint; full component inventory and alpha check retained'}
        if not visible:
            proof = args.output/f'endpoint-{folder}-{index}.json'
            occupied = any(not obj['empty'] for obj in pose['objects'])
            evidence = {'render_manifest_sha256':sha(manifest_path),'pass':folder,'frame':index,
                'component':args.family+' NeXus presentation endpoint','verdict':'pass',
                'reviewer':'automated declared-endpoint alpha check; not appearance approval',
                'reason':'Authored transparent pose with retained geometry' if occupied else 'Empty solver geometry',
                'source_manifest_sha256':sha(args.preparation),'component_inventory':pose['objects'],
                'visibility_view':{'path':str(nonempty_view),'sha256':sha(nonempty_view)}}
            proof.write_text(json.dumps(evidence,indent=2)+'\n')
            entry['evidence'] = {'path':str(proof),'sha256':sha(proof)}
        visibility[folder][f'{index:04d}'] = entry
visibility_path = args.output/'visibility.json'
visibility_path.write_text(json.dumps({'render_manifest_sha256':sha(manifest_path),'passes':visibility},indent=2)+'\n')
command = [sys.executable,'-B',str(HERE/'pack-render.py'),'--source',str(source),'--output',str(args.output),
           '--columns','8','--visibility',str(visibility_path)]
if reference:
    command += ['--production-frames','32']
crop_reference=None
if args.crop_reference:
    crop_reference=json.loads(args.crop_reference.read_text())
    if args.family!='spine':
        raise ValueError('Reviewed crop is currently scoped to native spine links')
    command += ['--crop',*map(str,crop_reference['crop'])]
result = subprocess.run(command,capture_output=True,text=True)
if result.returncode:
    raise RuntimeError(result.stdout+result.stderr)
crop = json.loads((args.output/'crop-manifest.json').read_text())
if crop_reference and any(crop[key]!=crop_reference[key] for key in
        ('source_dimensions','frame_width','frame_height','crop','scale','shift')):
    raise ValueError('Final crop and native anchor differ from the reviewed spine')
comparisons = 0
for folder,entry in crop['passes'].items():
    sheet,depth,metadata=read_frame(entry['path'])
    left,top,right,bottom=crop['crop']
    width,height=right-left,bottom-top
    for index in range(32):
        raw,raw_depth,raw_metadata=read_frame(source/folder/f'{index+1:04d}.png')
        x,y=index%crop['columns']*width,index//crop['columns']*height
        if (raw_depth!=depth or raw_metadata!=metadata
                or not np.array_equal(raw[top:bottom,left:right],sheet[y:y+height,x:x+width])):
            raise ValueError('Packed RGBA channel bytes, depth or color metadata differ')
        comparisons += 1
endpoint=None
if args.endpoint_feather:
    from spine_alpha import stage,validate
    untreated=args.output/'untreated-crop-manifest.json'
    untreated.write_bytes((args.output/'crop-manifest.json').read_bytes())
    entry=crop['passes']['Object']
    part={'width':crop['frame_width'],'height':crop['frame_height'],'columns':crop['columns'],
        'scale':crop['scale'],'shift':crop['shift']}
    atlas=args.output/'.Sheets/object_endpoint_0.png'
    treatment=stage(entry['path'],atlas,part,args.endpoint_feather)
    treatment['frame_transform_comparisons']=validate(treatment)
    treatment['untreated_crop']={'path':str(untreated),'sha256':sha(untreated)}
    treatment['crop_reference']={'path':str(args.crop_reference.resolve()),'sha256':sha(args.crop_reference)}
    crop['passes']['Object']={'path':str(atlas),'sha256':sha(atlas),'bytes':atlas.stat().st_size,
        'bit_depth':treatment['depth'],'transform_channel_comparisons':32}
    (args.output/'crop-manifest.json').write_text(json.dumps(crop,indent=2)+'\n')
    treatment_path=args.output/'endpoint-treatment.json'
    treatment_path.write_text(json.dumps(treatment,indent=2)+'\n')
    endpoint={'path':str(treatment_path),'sha256':sha(treatment_path),
        'raw_rgba_atlas':treatment['source'],'raw_rgba_atlas_sha256':treatment['source_sha256'],
        'transform_comparisons':32}
binding = {'family':args.family,'generator_sha256':sha(Path(__file__)),
           'packer_sha256':sha(HERE/'pack-render.py'),
           'render_completion':str(completion_path),'render_completion_sha256':sha(completion_path),
           'preparation':str(args.preparation),'preparation_sha256':sha(args.preparation),
           'verification':str(verify_path),'verification_sha256':sha(verify_path),
           'render_manifest_sha256':sha(manifest_path),'crop_manifest_sha256':sha(args.output/'crop-manifest.json'),
           'raw_rgba_comparisons':comparisons,'source_frames':prepared['source_frames'],
           'production_poses':list(range(1,33)),'natural_next_reference_pose':33 if reference else None,
           'declared_transparent_poses':sorted(empty),'raw_appearance':'unverified','native_appearance':'unverified',
           'promotion':False}
if terminal:
    binding['terminal_visibility']={'path':str(args.terminal_visibility.resolve()),
        'sha256':sha(args.terminal_visibility),'terminal_poses':terminal['terminal_poses']}
if endpoint:
    binding['endpoint_treatment']=endpoint
(args.output/'nexus-source.json').write_text(json.dumps(binding,indent=2)+'\n')
print(json.dumps({'family':args.family,'output':str(args.output),'raw_rgba_comparisons':comparisons,'promotion':False}))
