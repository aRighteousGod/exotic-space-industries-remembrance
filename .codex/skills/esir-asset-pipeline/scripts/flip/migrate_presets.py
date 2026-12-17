"""Translate reviewed legacy preset settings into private 1.8.9 template scenes.

Unsupported display/obsolete settings are retained in each report, never guessed.
The old Default snapshot is deferred in favour of current native defaults.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import addon_utils
import bpy

# Same property and units, reviewed against both legacy and current definitions.
DIRECT = {
    'simulation': 'resolution preview_resolution lock_cell_size auto_preview_resolution time_scale',
    'surface': 'subdivisions particle_scale compute_chunk_mode compute_chunks_fixed smoothing_value smoothing_iterations',
    'world': 'enable_viscosity viscosity viscosity_exponent viscosity_solver_error_tolerance enable_surface_tension surface_tension surface_tension_exponent surface_tension_accuracy',
    'whitewater': 'enable_whitewater_simulation enable_foam enable_bubbles enable_spray enable_dust enable_whitewater_emission whitewater_emitter_generation_rate wavecrest_emission_rate turbulence_emission_rate min_max_whitewater_energy_speed min_max_whitewater_wavecrest_curvature min_max_whitewater_turbulence max_whitewater_particles min_max_whitewater_lifespan whitewater_lifespan_variance foam_lifespan_modifier bubble_lifespan_modifier spray_lifespan_modifier foam_advection_strength foam_layer_depth foam_layer_offset preserve_foam foam_preservation_rate min_max_foam_density bubble_drag_coefficient bubble_bouyancy_coefficient spray_drag_coefficient spray_emission_speed',
    'render': 'render_display viewport_display whitewater_render_display whitewater_viewport_display whitewater_view_settings_mode render_whitewater_pct viewport_whitewater_pct render_foam_pct viewport_foam_pct render_bubble_pct viewport_bubble_pct render_spray_pct viewport_spray_pct',
}
ALLOWED = {f'domain.{group}.{name}' for group, names in DIRECT.items() for name in names.split()}


def plain(value):
    return list(value) if hasattr(value, '__iter__') and not isinstance(value, str) else value


def equal(a, b):
    if isinstance(a, (tuple, list)):
        return len(a) == len(b) and all(equal(x, y) for x, y in zip(a, b))
    if isinstance(a, (int, float)) and not isinstance(a, bool):
        return abs(a-b) < max(1e-5, abs(a)*1e-6)
    return a == b


def assign(domain, path, value):
    _, group, field = path.split('.')
    owner = getattr(domain, group)
    if not hasattr(owner, field):
        raise ValueError('Property was removed from FLIP 1.8.9')
    target = getattr(owner, field)
    if hasattr(target, 'value_min'):
        target.value_min, target.value_max = value
        actual = [target.value_min, target.value_max]
    else:
        setattr(owner, field, value)
        actual = plain(getattr(owner, field))
    assert equal(value, actual), ('Preset value was clamped or changed', path, value, actual)
    return actual


parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--source', type=Path, required=True)
parser.add_argument('--materials', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version == (5, 3, 0) and not args.output.exists()
args.output.mkdir(parents=True)
sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
bpy.context.preferences.filepaths.save_version = 0
for path in sorted(args.materials.glob('*.blend')):
    if path.name == 'contact-sheet.blend':
        continue
    with bpy.data.libraries.load(str(path.resolve()), link=False) as (available, requested):
        requested.materials = available.materials
results = []
for source in sorted(args.source.rglob('*.preset')):
    original = json.loads(source.read_text())
    result = {'name': original['name'], 'identifier': original['identifier'],
              'source': str(source.resolve()), 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
              'converted': [], 'incompatible': [], 'deferred': []}
    if original['identifier'] == 'PRESET_DEFAULT':
        result.update(status='deferred', deferred_setting_count=len(original['properties']),
                      reason='Use FLIP 1.8.9 defaults instead of the legacy global settings snapshot')
        results.append(result)
        continue
    scene = bpy.data.scenes.new('Private preset - '+original['name'])
    bpy.context.window.scene = scene
    # FLIP keeps domain-object names across scene accessors. Build one template
    # at a time so no prior preset domain can become a dependency of this one.
    for old in list(bpy.data.scenes):
        if old != scene:
            bpy.data.scenes.remove(old)
    for old in list(bpy.data.objects):
        bpy.data.objects.remove(old, do_unlink=True)
    bpy.context.view_layer.update()
    bpy.ops.mesh.primitive_cube_add(size=3, location=(0, 0, 1.5))
    obj = bpy.context.object
    obj.name = original['name']+' domain template'
    bpy.ops.flip_fluid_operators.flip_fluid_add()
    obj.flip_fluid.object_type = 'TYPE_DOMAIN'
    domain = obj.flip_fluid.domain
    domain.cache.cache_directory = '//'+original['identifier']+'-cache'
    properties = {p['path']: p['value'] for p in original['properties']}
    if 'domain.simulation.preview_resolution' in properties:
        domain.simulation.auto_preview_resolution = False
        result['converted'].append({'path': 'domain.simulation.preview_resolution',
                                    'target': 'domain.simulation.auto_preview_resolution', 'actual': False,
                                    'reason': 'Use explicit preview resolution rather than the new automatic half-resolution default'})
    for item in original['properties']:
        path, value = item['path'], item['value']
        if path in ALLOWED:
            try:
                actual = assign(domain, path, value)
                result['converted'].append({**item, 'target': path, 'actual': actual})
            except (ValueError, TypeError, AttributeError) as error:
                result['incompatible'].append({**item, 'reason': str(error)})
        elif path == 'domain.simulation.frames_per_second' and properties.get('domain.simulation.use_fps') is True:
            assign(domain, 'domain.simulation.frame_rate_mode', 'FRAME_RATE_MODE_CUSTOM')
            assign(domain, 'domain.simulation.frame_rate_custom', value)
            result['converted'].append({**item, 'target': 'domain.simulation.frame_rate_custom', 'actual': domain.simulation.frame_rate_custom, 'mode': 'FRAME_RATE_MODE_CUSTOM'})
        elif path.startswith('domain.materials.'):
            assert value == 'MATERIAL_NONE' or value in bpy.data.materials, ('Missing licensed material', value)
            actual = assign(domain, path, value)
            result['converted'].append({**item, 'target': path, 'actual': actual})
        else:
            reason = 'Legacy viewport, instancing, export, or timing setting requires an explicit modern recipe'
            if path == 'domain.surface.enable_smooth_interface_meshing':
                result['incompatible'].append({**item, 'reason': 'Removed property; current mesher defaults retained'})
                continue
            result['deferred'].append({**item, 'reason': reason})
    assert result['converted']
    domain.mesh_cache.initialize_cache_objects()
    domain.mesh_cache.initialize_cache_objects_geometry_nodes()
    for path, value in properties.items():
        if path.startswith('domain.materials.'):
            assign(domain, path, value)
            if value != 'MATERIAL_NONE':
                # Enum names are strings: retain their actual shader dependencies
                # even for disabled whitewater components without cache objects.
                obj.data.materials.append(bpy.data.materials[value])
    result['status'] = 'converted with explicit omissions'
    result['simulation_baked'] = False
    result['note'] = 'Template settings and material references verified. Legacy whitewater radius/display settings are not applied; author modern GN styling before baking/rendering.'
    destination = args.output/(original['identifier']+'.blend')
    bpy.data.libraries.write(str(destination.resolve()), {scene}, path_remap='RELATIVE', fake_user=False)
    result['template'] = destination.name
    result['template_sha256'] = hashlib.sha256(destination.read_bytes()).hexdigest()
    (args.output/(original['identifier']+'.json')).write_text(json.dumps(result, indent=2)+'\n')
    results.append(result)
    print(original['name'], len(result['converted']), 'converted;', len(result['deferred']), 'deferred;', len(result['incompatible']), 'incompatible', flush=True)
(args.output/'migration.json').write_text(json.dumps({'blender': bpy.app.version_string, 'backend': 'flip-1.8.9-blender-5.3.0', 'presets': results}, indent=2)+'\n')
assert len(results) == 15
