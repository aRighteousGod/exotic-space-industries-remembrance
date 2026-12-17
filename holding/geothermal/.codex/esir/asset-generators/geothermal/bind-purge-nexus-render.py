"""Bind a private NeXus render's admitted source to its completed raw frames.

Admission is written before launching future renders. A recovered running job may
bind its already retained source-verification receipt explicitly, without claiming
that recovery preceded launch. Completion never grants appearance acceptance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
from datetime import datetime, timezone
import numpy as np

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('phase',choices=('admit','complete'))
parser.add_argument('--render',type=Path,required=True)
parser.add_argument('--preparation',type=Path)
parser.add_argument('--recovered-running',action='store_true')
args = parser.parse_args()
root = Path(__file__).resolve().parents[4]
render = args.render.resolve()
if not render.is_relative_to(root/'output'):
    raise ValueError('Render custody must stay in task-owned repository output')
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
admission = render/'render-admission.json'
if args.phase=='admit':
    if admission.exists() or args.preparation is None:
        raise ValueError('Admission needs a preparation and fresh receipt')
    source = args.preparation.resolve()
    verification_path = render/'source-verification.json'
    verification = json.loads(verification_path.read_text())
    if (not verification['passed'] or verification['manifest_sha256']!=sha(source)
            or verification['input_sha256']!=sha(source.with_suffix('.blend'))):
        raise ValueError('Previously retained clean verification no longer matches')
    record = {'created_at_utc':datetime.now(timezone.utc).isoformat(),
        'timing':'recovered while rendering; original source-verification retained before launch' if args.recovered_running else 'before render launch',
        'preparation':str(source),'preparation_sha256':sha(source),
        'blend_sha256':verification['input_sha256'],'verification_sha256':sha(verification_path),
        'command_sha256':sha(render/'command.json'),'generator_sha256':sha(Path(__file__))}
    command=json.loads((render/'command.json').read_text())
    renderer=Path(command[command.index('--python')+1])
    record['object_render_required']=(renderer.name=='render-purge-nexus-preset.py'
        and command[command.index('--passes')+1]=='object')
    shared=root/'.codex/skills/meshy-blender-spritesheet/scripts'
    code=[renderer,Path(__file__),Path(__file__).with_name('render-purge-nexus.py')]
    code += [shared/name for name in ('render_factorio_preset.py','render_quality.py','render_resources.py','png_frames.py')]
    record['render_code']={str(path):sha(path) for path in code}
    admission.write_text(json.dumps(record,indent=2)+'\n')
else:
    output = render/'render-completion.json'
    if output.exists():
        raise FileExistsError('Keep the existing completed render binding')
    record = json.loads(admission.read_text())
    source = Path(record['preparation'])
    result_path = render/'render-result.json'
    result = json.loads(result_path.read_text())
    manifest_path = render/'Render/factorio-preset-render-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    for path,digest in record.get('render_code',{}).items():
        if sha(Path(path))!=digest:raise ValueError('Render code changed during job: '+path)
    if (result['exit_code']!=0 or record['preparation_sha256']!=sha(source)
            or record['blend_sha256']!=sha(source.with_suffix('.blend'))
            or record['verification_sha256']!=sha(render/'source-verification.json')
            or record['command_sha256']!=sha(render/'command.json')
            or Path(manifest['source']).resolve()!=source.with_suffix('.blend')):
        raise ValueError('Completed render no longer matches admission')
    raw = []
    for folder,role in (('Object','object'),('Shadow','shadow')):
        if role not in manifest['passes']:
            continue
        files = sorted((render/'Render'/folder).glob('*.png'))
        if [p.name for p in files]!=[f'{i:04d}.png' for i in range(1,manifest['frames']+1)]:
            raise ValueError('Incomplete rendered pass: '+folder)
        raw.extend({'path':str(p.relative_to(render)),'sha256':sha(p)} for p in files)
    framing_path=render/'Render/purge-framing.json'
    framing=None
    command=json.loads((render/'command.json').read_text())
    if Path(command[command.index('--python')+1]).name=='render-purge-nexus-preset.py':
        checked=json.loads(framing_path.read_text())
        if not checked['passed'] or checked['framing_checked_poses']!=manifest['frames']:
            raise ValueError('Missing complete-pose framing acceptance')
        framing={'path':str(framing_path),'sha256':sha(framing_path),'poses':checked['framing_checked_poses']}
    object_render=None
    region_path=render/'Render/purge-object-render.json'
    if record.get('object_render_required') and not region_path.is_file():
        raise ValueError('Object-only purge completion requires its render-region receipt')
    if region_path.is_file():
        sys.path.insert(0,str(root/'.codex/skills/meshy-blender-spritesheet/scripts'))
        from png_frames import read_frame
        region=json.loads(region_path.read_text())
        if region!=manifest['scene'].get('purge_object_render'):
            raise ValueError('Render-region receipt differs from the completed manifest')
        if region['crop_to_border'] or not region['common_all_pose_bounds']:
            raise ValueError('Object-only rendering must preserve its complete-pose canvas')
        left,bottom,right,top=region['pixel_bounds_bottom_left']
        internal_width,internal_height=region['internal_size']
        if (any(type(value) is not int for value in (left,bottom,right,top,internal_width,internal_height))
                or not 0<=left<right<=internal_width or not 0<=bottom<top<=internal_height):
            raise ValueError('Render-region bounds must be ordered finite pixel coordinates')
        edge_checks=[]
        for item in raw:
            pixels,depth,_=read_frame(render/item['path'])
            height,width=pixels.shape[:2]
            visible=np.any(pixels[:,:,-(depth//8):]!=0,axis=2)
            ys,xs=np.nonzero(visible)
            margin=None
            if len(xs):
                edges=[left*width/internal_width,(internal_height-top)*height/internal_height,
                       right*width/internal_width,(internal_height-bottom)*height/internal_height]
                margin=min(float(xs.min())-edges[0],float(ys.min())-edges[1],
                           edges[2]-float(xs.max()+1),edges[3]-float(ys.max()+1))
                if margin<2:
                    raise ValueError('Visible alpha approaches the render-region boundary: '+item['path'])
            edge_checks.append({'path':item['path'],'visible_pixels':int(len(xs)),
                                'minimum_region_clearance_pixels':margin})
        object_render={'path':str(region_path),'sha256':sha(region_path),'edge_checks':edge_checks}
    output.write_text(json.dumps({'admission_sha256':sha(admission),'admission':record,
        'render_manifest_sha256':sha(manifest_path),'render_result_sha256':sha(result_path),
        'framing':framing,'object_render':object_render,'raw':raw,
        'generator_sha256':sha(Path(__file__)),'appearance':'unverified'},indent=2)+'\n')
print(json.dumps({'phase':args.phase,'render':str(render)}))
