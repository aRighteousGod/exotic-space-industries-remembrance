"""Freeze FLIP 1.8.9 surface and realized whitewater in Blender 5.3.0."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import sys

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transfer import witness

BACKEND = 'flip-1.8.9-blender-5.3.0'
ROLES = ('surface', 'foam', 'spray', 'bubble', 'dust')


def freeze(input_path, output, frames, roles, prefix):
    assert bpy.app.version == (5, 3, 0)
    assert not output.exists() and not output.with_suffix('.json').exists()
    assert prefix.isidentifier() and roles and set(roles) <= set(ROLES)
    sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
    addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
    import flip_fluids_addon
    from flip_fluids_addon import render
    from flip_fluids_addon.utils import version_compatibility_utils as vcu
    assert tuple(flip_fluids_addon.bl_info['version']) == (1, 8, 9)
    bpy.ops.wm.open_mainfile(filepath=str(input_path.resolve()), use_scripts=False)
    scene = bpy.context.scene
    domain = scene.flip_fluid.get_domain_properties()
    assert domain is not None and all(scene.frame_start <= frame <= scene.frame_end for frame in frames)
    settings = domain.render
    settings.viewport_display = 'DISPLAY_FINAL'
    settings.whitewater_viewport_display = 'DISPLAY_FINAL'
    capture = {key: getattr(settings, key) for key in ('render_foam_pct', 'render_spray_pct', 'render_bubble_pct', 'render_dust_pct')}
    capture['geometry_nodes'] = {}
    for role in roles:
        source = getattr(domain.mesh_cache, role).get_cache_object()
        assert source is not None, ('Missing cache object', role)
        values = {}
        for modifier in source.modifiers:
            if modifier.type != 'NODES':
                continue
            for socket in modifier.node_group.interface.items_tree:
                if socket.item_type != 'SOCKET' or socket.in_out != 'INPUT':
                    continue
                value = vcu.get_geometry_nodes_modifier_value(modifier, socket.identifier, ignore_errors=True)
                if socket.name == 'Particle Display Mode':
                    assert value == 'Instancing', 'Author mesh whitewater in Instancing mode before freezing; point clouds and volumes need their own transfer adapter'
                if isinstance(value, bpy.types.ID):
                    value = {'id_type': type(value).__name__, 'name': value.name}
                elif hasattr(value, 'to_list'):
                    value = value.to_list()
                values[socket.name] = value
        capture['geometry_nodes'][role] = values
    # Realize the authored GN output. This adds no particle styling and does not
    # substitute legacy scales for the modern per-component modifier inputs.
    realize = bpy.data.node_groups.new('ESIR temporary final realization', 'GeometryNodeTree')
    realize.interface.new_socket(name='Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    realize.interface.new_socket(name='Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    entry = realize.nodes.new('NodeGroupInput')
    operation = realize.nodes.new('GeometryNodeRealizeInstances')
    final = realize.nodes.new('NodeGroupOutput')
    realize.links.new(entry.outputs['Geometry'], operation.inputs['Geometry'])
    realize.links.new(operation.outputs['Geometry'], final.inputs['Geometry'])
    copies, records = [], []
    for pose, frame in enumerate(frames, 1):
        scene.frame_set(frame)
        render.reload_frame(frame)
        bpy.context.view_layer.update()
        row = {'pose': pose, 'simulation_frame': frame, 'objects': []}
        for role in roles:
            source = getattr(domain.mesh_cache, role).get_cache_object()
            assert source is not None, ('Missing cache object', role)
            cache_points = len(source.data.vertices)
            modifier = source.modifiers.new('ESIR capture realization', 'NODES')
            modifier.node_group = realize
            bpy.context.view_layer.update()
            depsgraph = bpy.context.evaluated_depsgraph_get()
            evaluated = source.evaluated_get(depsgraph)
            mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
            transform = source.matrix_world.copy()
            source.modifiers.remove(modifier)
            if role != 'surface' and cache_points:
                assert mesh.polygons, ('Whitewater did not realize to mesh', role, frame)
            for index, material in enumerate(list(mesh.materials)):
                if material:
                    mesh.materials[index] = material.original
            obj = bpy.data.objects.new(f'{prefix}{pose}_{role}', mesh)
            obj.matrix_world = transform
            obj['presentation_role'] = role
            scene.collection.objects.link(obj)
            for keyframe in range(1, len(frames)+1):
                obj.hide_render = keyframe != pose
                obj.keyframe_insert('hide_render', frame=keyframe)
            row['objects'].append({'kind': role, 'name': obj.name, 'cache_points': cache_points,
                                   **witness(obj, include_attributes=True)})
            copies.append(obj)
        records.append(row)
        print('FROZEN', frame, [(item['kind'], item['vertices']) for item in row['objects']], flush=True)
    target = bpy.data.scenes.new('Frozen fluid presentation')
    target.render.fps, target.render.fps_base = scene.render.fps, scene.render.fps_base
    target.frame_start, target.frame_end = 1, len(frames)
    for obj in copies:
        target.collection.objects.link(obj)
    addon_utils.disable('flip_fluids_addon', default_set=True)
    bpy.context.window.scene = target
    target.frame_set(1)
    bpy.context.view_layer.update()
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(output.resolve()), {target}, path_remap='RELATIVE', fake_user=False)
    report = {'schema_version': 2, 'backend': BACKEND,
              'package_type': os.environ.get('ESIR_FLIP_PACKAGE_TYPE', 'unclassified'),
              'blender': bpy.app.version_string, 'addon_required_for_render': False,
              'input': str(input_path.resolve()), 'input_sha256': hashlib.sha256(input_path.read_bytes()).hexdigest(),
              'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
              'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'witness_generator_sha256': hashlib.sha256(Path(__file__).with_name('transfer.py').read_bytes()).hexdigest(),
              'source_fps': target.render.fps, 'source_fps_base': target.render.fps_base,
              'capture_settings': capture, 'roles': roles, 'poses': records,
              'empty_poses': [row['pose'] for row in records if not any(item['vertices'] for item in row['objects'])]}
    output.with_suffix('.json').write_text(json.dumps(report, indent=2)+'\n', encoding='utf8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--poses', required=True)
    parser.add_argument('--components', default='surface,foam,spray')
    parser.add_argument('--prefix', default='fluid_')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    freeze(args.input, args.output, [int(v) for v in args.poses.split(',')], args.components.split(','), args.prefix)


if __name__ == '__main__':
    main()
