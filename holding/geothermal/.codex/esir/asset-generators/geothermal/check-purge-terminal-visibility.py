"""Classify a rendered landing's terminal emptiness from its authored alpha input.

    This repairs evidence declarations only. It never changes source geometry,
    materials, existing manifests or rendered pixels, or permits empty interiors.
"""
import argparse,hashlib,json,sys
from pathlib import Path
import bpy
import numpy as np

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--preparation',type=Path,required=True)
parser.add_argument('--render',type=Path,required=True)
parser.add_argument('--output',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path(__file__).resolve().parents[4]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
args.output=args.output.resolve()
if not args.output.is_relative_to(root/'output') or args.output.exists():
    raise ValueError('Use fresh task-owned evidence')
sys.path.insert(0,str(root/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame
record=json.loads(args.preparation.read_text())
verification=args.preparation.with_name(args.preparation.stem+'-verification.json')
checked=json.loads(verification.read_text())
source=args.preparation.with_suffix('.blend')
completion=args.render/'render-completion.json'
bound=json.loads(completion.read_text())
if (not checked['passed'] or checked['neXus_loaded'] or checked['input_sha256']!=sha(source)
        or checked['manifest_sha256']!=sha(args.preparation) or len(record['poses'])!=32
        or bound['admission']['preparation_sha256']!=sha(args.preparation)):
    raise ValueError('Need bound complete landing preparation and render')
terminal=[]
for index in range(32,0,-1):
    path=args.render/f'Render/Object/{index:04d}.png'
    witness=next(row for row in bound['raw'] if Path(row['path']).resolve()==path.resolve()
        or (args.render/row['path']).resolve()==path.resolve())
    if sha(path)!=witness['sha256']: raise ValueError('Rendered pixels changed')
    pixels,depth,_=read_frame(path)
    if np.any(pixels[:,:,-(depth//8):]): break
    terminal.append(index)
terminal.sort()
if not terminal or terminal[0]<2:
    raise ValueError('Need a visible sequence followed by a finite empty tail')
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
scene=next(s for s in bpy.data.scenes if record['poses'][0]['objects'][0]['name'] in s.objects)
bpy.context.window.scene=scene
evidence=[]
for index in terminal:
    pose=record['poses'][index-1];scene.frame_set(index);components=[]
    for item in pose['objects']:
        obj=scene.objects[item['name']]
        attr=obj.data.attributes.get('ei_foam_visibility')
        if attr is None or attr.domain!='POINT' or attr.data_type!='FLOAT':
            raise ValueError('Missing known shader visibility input')
        values=np.empty(len(attr.data),dtype=np.float32)
        attr.data.foreach_get('value',values)
        if not np.all(np.isfinite(values)) or np.any(values!=0):
            raise ValueError('Terminal geometry is not empty or explicitly invisible: '+obj.name)
        components.append({'name':obj.name,'type':obj.type,'attribute':'ei_foam_visibility',
            'values':len(values),'maximum':float(values.max()) if len(values) else None,
            'classification':'empty geometry' if not len(values) else 'retained geometry with zero authored shader alpha'})
    evidence.append({'pose':index,'source_frame':pose['source_frame'],'components':components})
loaded=any(name.startswith('bl_ext.') and 'nexus' in name.lower() for name in sys.modules)
if loaded: raise ValueError('Need clean Blender without NeXus')
result={'passed':True,'kind':'terminal-visibility','neXus_loaded':False,
    'preparation_sha256':sha(args.preparation),'source_sha256':sha(source),
    'verification_sha256':sha(verification),'render_completion_sha256':sha(completion),
    'terminal_poses':terminal,'evidence':evidence,
    'boundary':'Authored per-point alpha input and actual rendered alpha; no appearance approval or source changes'}
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps({'passed':True,'terminal_poses':terminal,'output':str(args.output)}))
