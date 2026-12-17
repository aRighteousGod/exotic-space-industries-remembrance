"""Original short purge-impact trial using FLIP Fluids' documented solver.

FoamINTRO supplies settings references, not copied geometry or materials. Both
the modern demo and the user-approved legacy package stay unmodified. Explicit
backend selection records unavailable solver features; all output is staged.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import sys
import time

import addon_utils
import bpy

ROOT = Path(__file__).resolve().parents[4]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--addon-root', type=Path, required=True)
parser.add_argument('--backend', choices=('demo-1.8.8', 'legacy-1.0.9b'), default='demo-1.8.8')
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--resolution', type=int, default=64)
parser.add_argument('--frames', type=int, default=48)
parser.add_argument('--bake', action='store_true')
parser.add_argument('--draining-tail', action='store_true', help='Legacy VFX drain removes the landed sheet gradually')
parser.add_argument('--drain-profile', choices=('early','spread'), default='early')
parser.add_argument('--emitter', choices=('box','oval'), default='box')
parser.add_argument('--family', choices=('splash','spine','particle'), default='splash')
parser.add_argument('--flow-profile', choices=('straight','broken'), default='straight')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
assert args.output.resolve().is_relative_to(ROOT / '.factorio-qc/managed')
assert 32 <= args.resolution <= 192 and 16 <= args.frames <= 96
assert not args.output.exists(), 'Use a new revision; never overwrite a trial'
args.output.mkdir(parents=True)
bpy.context.preferences.filepaths.save_version = 0
if hasattr(bpy.context.preferences.filepaths, 'use_save_preview_images'):
    bpy.context.preferences.filepaths.use_save_preview_images = False
sys.path.insert(0, str(args.addon_root.resolve()))
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
import flip_fluids_addon
legacy = args.backend == 'legacy-1.0.9b'
assert tuple(flip_fluids_addon.bl_info['version']) == ((1, 0, 9) if legacy else (1, 8, 8))
if legacy:
    assert bpy.app.version[:2] == (2, 93), 'Legacy solver uses isolated Blender 2.93'
    from flip_fluids_addon.utils import installation_utils
    installation_utils.complete_installation()
else:
    bpy.ops.flip_fluid_operators.complete_installation()
for obj in list(bpy.data.objects):
    bpy.data.objects.remove(obj, do_unlink=True)


def enum(owner, key, identifier):
    allowed = [item.identifier for item in owner.bl_rna.properties[key].enum_items]
    # Dynamic addon enums expose no static items; assignment validates those
    # against the addon callback. Static Blender enums are checked explicitly.
    assert not allowed or identifier in allowed, (key, allowed)
    setattr(owner, key, identifier)


def box(name, location, size, role):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bpy.ops.flip_fluid_operators.flip_fluid_add()
    enum(obj.flip_fluid, 'object_type', role)
    return obj


scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = args.frames
scene.render.fps = 30
domain = box('purge_domain', (0, 0, 1.45), (8, 8, 3.3), 'TYPE_DOMAIN')
d = domain.flip_fluid.domain
d.cache.cache_directory = str((args.output / 'cache').resolve())
d.simulation.resolution = args.resolution
d.simulation.preview_resolution = args.resolution
enum(d.advanced, 'threading_mode', 'THREADING_MODE_FIXED')
d.advanced.num_threads_fixed = 6
floor = box('impact_floor', (0, 0, -.18), (9, 9, .36), 'TYPE_OBSTACLE')
floor.hide_render = True
floor.flip_fluid.obstacle.friction = .2

# A physical slit emits a short angled sheet; the solver creates the connected
# impact shape and secondary spray. No authored bubble/cellular texture is used.
nozzle = box('broad_nozzle', (0, -1.0, 1.25), (1.05, .20, .20), 'TYPE_INFLOW')
if args.emitter == 'oval':
    # Elliptical cross-section; preserve the original slit volume exactly.
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=1, depth=1,
        location=nozzle.location, rotation=(math.pi/2,0,0))
    rounded = bpy.context.object
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    rounded.dimensions=(1.05, .20*4/math.pi, .20)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    old = nozzle.data
    nozzle.data = rounded.data.copy()
    bpy.data.objects.remove(rounded,do_unlink=True)
    bpy.data.meshes.remove(old)
nozzle.flip_fluid.inflow.inflow_velocity = (0, 2.5, -3.2)
if not legacy:
    nozzle.flip_fluid.inflow.lifetime = .65
    nozzle.flip_fluid.inflow.lifetime_variance = .2
    d.surface.enable_lifetime_attribute = True
if args.family != 'splash':
    nozzle.location = (-2.75, 0, .5)
    nozzle.rotation_euler.z = math.pi/2
    nozzle.scale = (.5, .6, 1.4)
    nozzle.flip_fluid.inflow.inflow_velocity = (6, 0, 0)
    if args.flow_profile == 'broken':
        nozzle.location.z = 1.2
        nozzle.scale = (.5,.8,2)
        for frame in range(1,args.frames+1):
            wave = 1.25 if args.family=='particle' else .65
            nozzle.flip_fluid.inflow.inflow_velocity = (6,
                wave*math.sin(math.tau*frame/7), wave*.6*math.cos(math.tau*frame/11))
            nozzle.flip_fluid.inflow.keyframe_insert('inflow_velocity',frame=frame)
    scene.gravity = (0,0,0)
    outlet = box('travelling_outflow', (3.25,0,1.5), (1.5,9,4), 'TYPE_OUTFLOW')
    outlet.hide_render = True
emission = ((1,True),(args.frames,True)) if args.family=='spine' else ((1,True),(8,True),(9,False))
if args.family=='particle' and args.flow_profile=='broken':
    emission = ((1,True),(3,True),(4,False))
for frame, enabled in emission:
    nozzle.flip_fluid.inflow.is_enabled = enabled
    nozzle.flip_fluid.inflow.keyframe_insert('is_enabled', frame=frame)

# The legacy engine has no fluid lifetime. An explicitly authored sink consumes
# the shallow landed film over time while native whitewater dies naturally. This
# is an offline cosmetic tail, not reservoir accounting or a new gameplay effect.
if args.draining_tail:
    assert legacy and args.frames >= 40 and args.family=='splash'
    drain = box('cosmetic_tail_drain', (0, 0, -.55), (9, 9, 1), 'TYPE_OUTFLOW')
    drain.hide_render = True
    drain.flip_fluid.outflow.remove_whitewater = False
    trajectory = ((1, -.55), (14, -.55), (30, -.1), (36, 1.5)) if args.drain_profile=='early' else ((1,-.55),(22,-.55),(30,-.46),(38,-.30),(44,1.5))
    for frame, height in trajectory:
        drain.location.z = height
        drain.keyframe_insert('location', frame=frame)
    for curve in drain.animation_data.action.fcurves:
        for key in curve.keyframe_points:
            key.interpolation = 'LINEAR'

w = d.whitewater
w.enable_whitewater_simulation = True
w.enable_foam = True
w.enable_spray = True
w.enable_bubbles = False
w.enable_dust = False
# FoamINTRO: 300/s wavecrest/turbulence, energy .2-1.5, full advection.
w.wavecrest_emission_rate = 300
w.turbulence_emission_rate = 300
w.min_max_whitewater_energy_speed.value_min = .2
w.min_max_whitewater_energy_speed.value_max = 1.5
w.foam_advection_strength = 1
# Short purge-scale lifetime and bounded evaluation cost, unlike an ocean pool.
w.min_max_whitewater_lifespan.value_min = .08
w.min_max_whitewater_lifespan.value_max = .3
w.whitewater_lifespan_variance = .03
w.spray_emission_speed = 1 if legacy else .6
w.spray_drag_coefficient = 5 if legacy else 6
w.spray_lifespan_modifier = 1
w.max_whitewater_particles = .25
w.preserve_foam = False
d.render.viewport_whitewater_pct = 100
enum(d.render, 'viewport_display', 'DISPLAY_FINAL')
scene.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str((args.output / 'trial.blend').resolve()))
manifest = {
    'purpose': 'original FLIP Fluids bake; staged, appearance not accepted',
    'backend': args.backend, 'demo_watermark_expected': not legacy,
    'addon_version': list(flip_fluids_addon.bl_info['version']),
    'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'blender': bpy.app.version_string,
    'addon_root': str(args.addon_root.resolve()),
    'resolution': args.resolution, 'frames': args.frames, 'fps': 30,
    'threads': 6, 'native_behavior_changed': False,
    'fluid_lifetime_seconds': None if legacy else .65,
    'fluid_lifetime_variance_seconds': None if legacy else .2,
    'unsupported_features': ['fluid lifetime'] if legacy else [],
    'cosmetic_drain_tail': args.draining_tail,
    'drain_profile': args.drain_profile, 'emitter': args.emitter, 'family': args.family,
    'flow_profile': args.flow_profile,
    'floor_friction': .2,
    'domain_dimensions': [8, 8, 3.3],
    'whitewater_lifetime_range': [.08, .3],
    'effective_spray_emission_speed': w.spray_emission_speed,
    'effective_spray_drag_coefficient': w.spray_drag_coefficient,
    'reference': 'https://flipfluids.com/complete-guide/ (FoamINTRO)',
    'source_assets_copied': False, 'bake_complete': False,
}
manifest_path = args.output / 'trial.json'
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
if args.bake:
    start = time.monotonic()
    result = bpy.ops.flip_fluid_operators.bake_fluid_simulation_cmd()
    count = len(list((args.output / 'cache/bakefiles').glob('??????.bobj')))
    manifest.update(bake_seconds=time.monotonic() - start,
                    operator_result=list(result), surface_frame_files=count,
                    bake_complete=count == args.frames)
    manifest_path.write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf8')
    print(json.dumps(manifest), flush=True)
    assert manifest['bake_complete'], 'Missing baked frames; inspect solver log'
