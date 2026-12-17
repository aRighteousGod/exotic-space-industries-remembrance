"""Exercise the actual landing opacity functions without rendering or rebaking.

Run twice in separate clean Blender processes. Receipts bind the production
generator and source; identical opacity hashes prove process/subset parity.
The alternate-seed control must differ so a constant/empty field cannot pass.
"""
import argparse
import ast
import hashlib
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import bpy
import numpy as np
from mathutils import Matrix, Vector, noise

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
repo = Path(__file__).resolve().parents[4]
args.input, args.output = args.input.resolve(), args.output.resolve()
if not args.output.is_relative_to(repo/'output') or args.output.exists():
    raise ValueError('Use a fresh task-owned diagnostic receipt')
source = json.loads(args.input.with_suffix('.json').read_text())
sha = lambda path: hashlib.file_digest(path.open('rb'), 'sha256').hexdigest()
if sha(args.input) != source['blend_sha256']:
    raise ValueError('Source custody changed')
pose = next(p for p in source['poses'] if p['source_frame']==18)
item = next(i for i in pose['objects'] if not i['empty'] and i['type']=='MESH')
with bpy.data.libraries.load(str(args.input), link=False) as (_, target):
    target.objects = [item['name']]
original = target.objects[0]
original.matrix_world = Matrix(item['matrix_world'])
generator = Path(__file__).with_name('prepare-purge-nexus-landing.py')
tree = ast.parse(generator.read_text())
names = {'smooth', 'pore_field', 'body_visibility'}
functions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
if len(functions)!=len(names):
    raise ValueError('Diagnostic no longer matches production functions')
initializers = [node for node in tree.body if isinstance(node, ast.Expr)
    and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
    and isinstance(node.value.func.value, ast.Name) and node.value.func.value.id=='noise'
    and node.value.func.attr=='seed_set']
if len(initializers)!=1:
    raise ValueError('Expected the production vector-noise seed initializer')
settings = SimpleNamespace(ground_contact=.12, minimum_area=.005, full_area=.03,
    fade_start=18, fade_end=62, collapse_after=18, spray_tail=10,
    hold_largest_grounded=True, pore_timing='coverage',opening_start=16,
    opening_coverage=0.,pore_softness=.12)

def evaluate(seed, warm, openings=0.):
    settings.pore_seed = seed
    settings.opening_coverage = openings
    scope = {'args':settings, 'Vector':Vector, 'noise':noise,'np':np,
             'pore_values':{}, 'held_components':{}, 'stats':[]}
    exec(compile(ast.Module(body=initializers+functions, type_ignores=[]), str(generator), 'exec'), scope)
    values = None
    for frame in ([24,54] if warm else [54]):
        collapse = 1-.92*scope['smooth']((frame-18)/(62-18))
        obj = bpy.data.objects.new('opacity diagnostic', original.data)
        obj.matrix_world = Matrix.Translation((0,-1.7,0))@Matrix.Diagonal((1,1,collapse,1))@original.matrix_world
        values = np.asarray(scope['body_visibility'](obj,frame,original), dtype=np.float32)
        bpy.data.objects.remove(obj)
    return values,scope

direct,_ = evaluate(11011,False)
warm,_ = evaluate(11011,True)
alternate,_ = evaluate(11012,False)
opened,opened_scope = evaluate(11011,False,.13)
opened_warm,_ = evaluate(11011,True,.13)
empty=bpy.data.objects.new('empty coverage diagnostic',bpy.data.meshes.new('empty coverage diagnostic'))
empty_values=opened_scope['body_visibility'](empty,54,empty)
empty_stats=opened_scope['stats'][-1]['spreading_openings']
bpy.data.objects.remove(empty)
result = {'generator_sha256':sha(generator), 'source_sha256':source['blend_sha256'],
    'seed':11011, 'frame':54, 'vertices':len(direct),
    'visibility_sha256':hashlib.sha256(direct.tobytes()).hexdigest(),
    'subset_parity':bool(np.array_equal(direct,warm)),
    'alternate_seed_changes_field':not np.array_equal(direct,alternate),
    'finite':bool(np.isfinite(direct).all()), 'visible_vertices':int(np.count_nonzero(direct)),
    'opening_subset_parity':bool(np.array_equal(opened,opened_warm)),
    'opening_visibility_sha256':hashlib.sha256(opened.tobytes()).hexdigest(),
    'opening_changes_visibility':not np.array_equal(opened,direct),
    'empty_has_no_measurement':len(empty_values)==0 and empty_stats['eligible_projected_area']==0
                              and empty_stats['measured_projected_loss'] is None,
    'initializer':'Actual production seed statement and opacity functions; CLI parsing not executed',
    'boundary':'Opacity only; appearance and native composition remain separate'}
result['passed'] = (result['subset_parity'] and result['alternate_seed_changes_field'] and result['finite']
                    and result['visible_vertices']>0 and result['opening_subset_parity']
                    and result['opening_changes_visibility'] and result['empty_has_no_measurement'])
args.output.write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
if not result['passed']:
    raise SystemExit(1)
