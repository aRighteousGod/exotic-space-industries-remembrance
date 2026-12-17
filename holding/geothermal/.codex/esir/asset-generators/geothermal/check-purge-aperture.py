"""Clean Blender preflight of the rolling source before its first NeXus bake."""
import argparse,ast,hashlib,json,math,sys
from pathlib import Path
import bpy

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--candidate',type=Path,required=True)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
root=Path(__file__).resolve().parents[4]
candidate=args.candidate.resolve()
if not candidate.is_relative_to(root/'output'):
    raise ValueError('Use task-owned staging')
result_path=candidate/'aperture-verification.json'
if result_path.exists(): raise FileExistsError(result_path)
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
recipe_path=candidate/'recipe.json';record=json.loads(recipe_path.read_text())
declaration=record['aperture_preflight'];source=Path(declaration['path'])
if not source.is_relative_to(candidate) or sha(source)!=declaration['sha256']:
    raise ValueError('Source aperture changed')
generator=candidate/'generator.py'
if sha(generator)!=record['source_sha256']:
    raise ValueError('Source generator changed')
tree=ast.parse(generator.read_text())
function=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='rolling_aperture_depth')
namespace={'math':math}
exec(compile(ast.Module(body=[function],type_ignores=[]),str(generator),'exec'),namespace)
depth=namespace['rolling_aperture_depth']
bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
scene=next(s for s in bpy.data.scenes if declaration['object'] in s.objects)
bpy.context.window.scene=scene
obj=scene.objects[declaration['object']]
shape=record['recipe']['emitter_geometry'];rx,rz=shape['radius_x'],shape['radius_z']
profile=shape.get('normal_profile','baseline')
if profile not in ('baseline','bounded'): raise ValueError('Unknown rolling normal profile')
rows=[];errors=[];endpoints=[]
for frame in declaration['source_frames']:
    scene.frame_set(frame)
    evaluated=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    mesh=evaluated.to_mesh()
    try:
        phase=2*math.pi*(frame-1)/shape['normal_period_frames']
        deviation=max(abs(v.co.y-(depth(v.co.x,v.co.z,rx,rz,phase,profile) if profile!='baseline'
            else depth(v.co.x,v.co.z,rx,rz,phase))) for v in mesh.vertices)
        oval=max((v.co.x/rx)**2+(v.co.z/rz)**2 for v in mesh.vertices)
        minimum_normal=min(p.normal.y for p in mesh.polygons)
        angle=math.degrees(math.acos(max(-1,min(1,minimum_normal))))
        points=[evaluated.matrix_world@v.co for v in mesh.vertices]
        rows.append({'frame':frame,'vertices':len(mesh.vertices),'polygons':len(mesh.polygons),
            'maximum_depth_error':deviation,'maximum_normal_angle_degrees':angle,
            'maximum_ellipse_equation':oval,
            'world_bounds':[[min(v[i] for v in points) for i in range(3)],
                            [max(v[i] for v in points) for i in range(3)]]})
        if deviation>1e-6 or oval>1.00001 or minimum_normal<=0 or angle>35:
            errors.append('Evaluated aperture bound failed at'+str(frame))
        if frame in (1,33): endpoints.append([tuple(v.co) for v in mesh.vertices])
    finally:
        evaluated.to_mesh_clear()
closure=max(abs(a-b) for left,right in zip(*endpoints) for a,b in zip(left,right))
if closure>1e-6: errors.append('Evaluated32-frame period does not close')
loaded=any('nexus' in key.lower() and key.startswith('bl_ext.') for key in sys.modules)
if loaded: errors.append('Need clean Blender without NeXus loaded')
result={'passed':not errors,'errors':errors,'neXus_loaded':loaded,
    'normal_profile':profile,
    'source_sha256':sha(source),'recipe_sha256':sha(recipe_path),'rows':rows,
    'closure_max_error':closure,'boundary':'Evaluated source geometry only; solved flow and appearance unverified'}
result_path.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
if errors: raise ValueError('Evaluated aperture preflight failed')
