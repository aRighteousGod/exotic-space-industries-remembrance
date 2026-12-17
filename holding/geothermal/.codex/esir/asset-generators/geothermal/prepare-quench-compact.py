"""Tighten the retained quench derivative for two native, cover-matched sockets.

Preserve the paid body, vessels and authored valve/pump motion. Remove obsolete
baked fluid mouths; native pipe pictures own the final connection and cap seam.
The isolated derivative must pass four-facing native review before promotion.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert args.input.resolve() != args.output.resolve(), 'Preserve the retained source'
assert not args.output.exists(), 'Use a new derivative revision'
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()))
bpy.context.preferences.filepaths.save_version = 0
source_hash = hashlib.sha256(args.input.read_bytes()).hexdigest()
removed = []
for obj in list(bpy.data.objects):
    if obj.name.startswith(('geo_port_', 'geo_deep_circuit_branch')):
        removed.append(obj.name)
        bpy.data.objects.remove(obj, do_unlink=True)
assert len(removed) in (8, 16), 'Unexpected retained quench plumbing inventory'
plate = bpy.data.objects['geo_deep_foundation']
assert all(abs(actual-expected)<1e-5 for actual,expected in zip(plate.dimensions,(4.7,4.7,0.12))), 'Unexpected foundation dimensions'
for vertex in plate.data.vertices:
    vertex.co.y *= 2.7/4.7
plate['geo_native_ground_plane'] = True
pump = bpy.data.objects['geo_motion_quench_pump']
pump.location.y += 0.15
bpy.context.scene.frame_set(1)
bpy.context.view_layer.update()
args.output.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
report = {'source': str(args.input.resolve()), 'source_sha256': source_hash,
    'prepared_sha256': hashlib.sha256(args.output.read_bytes()).hexdigest(),
    'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'footprint': [5,3], 'foundation_dimensions': [4.7,2.7,0.12],
    'foundation_projection': 'native ground grid, plate only, every facing',
    'pump_inward_shift': 0.15, 'removed_baked_plumbing': removed,
    'pipe_art': 'vanilla assembling-machine-2 pipe pictures and vanilla covers; private candidate until native review',
    'native_ports': [{'fluid_box':1,'position':[-1,-1],'direction':'north'},
                     {'fluid_box':2,'position':[-1,1],'direction':'south'}],
    'preserved': 'Retained body, material textures, vessels, valve animation and pump stroke',
    'review_status': 'pending four-facing native connected/capped/underground review'}
args.output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf-8')
print(json.dumps({'prepared':str(args.output), 'sha256':report['prepared_sha256'], 'removed_objects':len(removed)}))
