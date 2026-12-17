"""Purge appearance adapter over the reusable legacy FLIP cache bridge."""
import argparse
import hashlib
from pathlib import Path
import sys
import bpy

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'.codex/skills/esir-asset-pipeline/scripts/flip'))
from freeze_cache import open_cache, freeze

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--addon-root', required=True)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--poses', default='8,16,24,40')
parser.add_argument('--style', choices=('baseline','dense'), default='baseline')
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
domain = open_cache(args.input, args.addon_root)
domain.render.whitewater_view_settings_mode = 'VIEW_SETTINGS_WHITEWATER'
domain.render.whitewater_particle_object_settings_mode = 'WHITEWATER_OBJECT_SETTINGS_WHITEWATER'
domain.render.render_whitewater_pct = 100

def material(name, color, coverage):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = mat.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = .8
    shader.inputs['Specular'].default_value = .3
    if coverage < 1:
        clear = mat.node_tree.nodes.new('ShaderNodeBsdfTransparent')
        mix = mat.node_tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = coverage
        mat.node_tree.links.new(clear.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(shader.outputs[0], mix.inputs[2])
        output = mat.node_tree.nodes.get('Material Output')
        mat.node_tree.links.new(mix.outputs[0], output.inputs['Surface'])
    return mat

dense = args.style == 'dense'
wet = material('Purge foam body', (.78,.85,.84) if dense else (.35,.48,.49), .72 if dense else .38)
foam = material('Purge whitewater', (.91,.95,.94), 1)
def appearance(domain, frame):
    for role in ('surface','foam','spray'):
        cache = getattr(domain.mesh_cache, role)
        obj = cache.get_cache_object()
        obj.data.materials.clear()
        obj.data.materials.append(wet if role=='surface' else foam)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        if role!='surface':
            cache.apply_duplivert_object_material()

freeze(args.input,args.output,[int(value) for value in args.poses.split(',')],
       ['surface','foam','spray'],'geo_flip_',prepare_frame=appearance,
       preparation={'asset':'purge','style':args.style,'final_whitewater_percent':100,
                    'generator_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()})
