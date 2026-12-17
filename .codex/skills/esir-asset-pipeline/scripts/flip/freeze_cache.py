"""Freeze legacy FLIP final-render geometry without simulation-specific styling."""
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

ROLES = ('surface', 'foam', 'spray', 'bubble', 'dust')


def open_cache(path, addon_root):
    assert bpy.app.version == (2, 93, 18), 'Use the tested legacy Blender profile'
    sys.path.insert(0, str(Path(addon_root).resolve()))
    addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
    import flip_fluids_addon
    assert tuple(flip_fluids_addon.bl_info['version']) == (1, 0, 9)
    bpy.ops.wm.open_mainfile(filepath=str(Path(path).resolve()), use_scripts=False)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.context.preferences.filepaths.use_save_preview_images = False
    return bpy.context.scene.flip_fluid.get_domain_properties()


def freeze(input_path, output, frames, roles, prefix, prepare_frame=None, preparation=None):
    from flip_fluids_addon import render
    output = Path(output).resolve()
    assert not output.exists() and not output.with_suffix('.json').exists(), 'Use a new output revision'
    assert prefix.isidentifier(), 'Object prefix must be an identifier'
    assert roles and len(set(roles)) == len(roles) and all(role in ROLES for role in roles)
    scene = bpy.context.scene
    domain = scene.flip_fluid.get_domain_properties()
    assert domain is not None
    assert frames and all(scene.frame_start <= frame <= scene.frame_end for frame in frames)
    settings = domain.render
    # Load exactly the declared final-render percentages and per-role geometry.
    # Viewport visibility changes are process-local; combined/separate modes,
    # scales, particle objects and material assignments remain authored values.
    capture_settings = {key: getattr(settings, key) for key in (
        'whitewater_view_settings_mode', 'whitewater_particle_object_settings_mode',
        'render_whitewater_pct', 'render_foam_pct', 'render_spray_pct',
        'render_bubble_pct', 'render_dust_pct', 'whitewater_particle_scale',
        'foam_particle_scale', 'spray_particle_scale', 'bubble_particle_scale', 'dust_particle_scale')}
    for key in ('only_display_whitewater_in_render', 'only_display_foam_in_render',
                'only_display_spray_in_render', 'only_display_bubble_in_render', 'only_display_dust_in_render'):
        setattr(settings, key, False)
    settings.viewport_display = 'DISPLAY_FINAL'
    settings.whitewater_viewport_display = 'DISPLAY_FINAL'
    copies, records = [], []
    for pose, frame in enumerate(frames, 1):
        scene.frame_set(frame)
        render.reload_frame(frame)
        bpy.context.view_layer.update()
        if prepare_frame:
            prepare_frame(domain, frame)
            bpy.context.view_layer.update()
        depsgraph = bpy.context.evaluated_depsgraph_get()
        row = {'pose': pose, 'simulation_frame': frame, 'objects': []}
        for role in roles:
            cache = getattr(domain.mesh_cache, role)
            source = cache.get_cache_object()
            assert source is not None, ('Missing enabled cache component', role)
            details = {}
            if role == 'surface':
                evaluated = source.evaluated_get(depsgraph)
                mesh = bpy.data.meshes.new_from_object(evaluated, depsgraph=depsgraph)
                transform = source.matrix_world.copy()
                native_points = [tuple(transform @ vertex.co) for vertex in mesh.vertices]
            else:
                child = cache.get_duplivert_object()
                assert child is not None, ('Missing whitewater particle object', role)
                matrices = [instance.matrix_world.copy() for instance in depsgraph.object_instances
                            if instance.is_instance and instance.parent
                            and instance.parent.original == source and instance.object.original == child]
                count = len(source.data.vertices)
                assert count == len(matrices), (role, frame, count, len(matrices))
                evaluated = child.evaluated_get(depsgraph)
                particle = evaluated.to_mesh()
                assert not particle.vertex_colors and not particle.has_custom_normals, 'Custom particle attributes/normals are unsupported'
                points = [vertex.co.copy() for vertex in particle.vertices]
                faces = [tuple(poly.vertices) for poly in particle.polygons]
                indices = [poly.material_index for poly in particle.polygons]
                smooth = [poly.use_smooth for poly in particle.polygons]
                # Evaluated materials belong to the temporary dependency graph.
                # Retain original datablocks before clearing its mesh snapshot.
                materials = [material.original if material else None for material in particle.materials]
                uv_layers = {layer.name: [tuple(loop.uv) for loop in layer.data] for layer in particle.uv_layers}
                evaluated.to_mesh_clear()
                vertices, polygons = [], []
                for matrix in matrices:
                    offset = len(vertices)
                    vertices.extend(tuple(matrix @ point) for point in points)
                    polygons.extend(tuple(offset + index for index in face) for face in faces)
                mesh = bpy.data.meshes.new(f'{prefix}{pose}_{role}_mesh')
                mesh.from_pydata(vertices, [], polygons)
                mesh.update()
                for material in materials:
                    mesh.materials.append(material)
                for name, coords in uv_layers.items():
                    layer = mesh.uv_layers.new(name=name)
                    layer.data.foreach_set('uv', [value for _ in matrices for pair in coords for value in pair])
                for index, poly in enumerate(mesh.polygons):
                    poly.material_index = indices[index % len(indices)]
                    poly.use_smooth = smooth[index % len(smooth)]
                transform = None
                native_points = vertices
                details = {'cache_points': count, 'instances': len(matrices),
                           'particle_vertices': len(points), 'particle_faces': len(faces)}
            obj = bpy.data.objects.new(f'{prefix}{pose}_{role}', mesh)
            scene.collection.objects.link(obj)
            if transform is not None:
                obj.matrix_world = transform
            obj['presentation_role'] = role
            for keyframe in range(1, len(frames) + 1):
                obj.hide_render = keyframe != pose
                obj.keyframe_insert('hide_render', frame=keyframe)
            frozen_points = [tuple(obj.matrix_world @ vertex.co) for vertex in mesh.vertices]
            assert len(native_points) == len(frozen_points)
            delta = max((max(abs(a-b) for a, b in zip(left, right))
                         for left, right in zip(native_points, frozen_points)), default=0)
            assert delta < .00001, (role, frame, delta)
            row['objects'].append({'kind': role, 'name': obj.name, 'transfer_max_delta': delta,
                                   **details, **witness(obj)})
            copies.append(obj)
        records.append(row)
        print('FROZEN', frame, [(item['kind'], item['vertices']) for item in row['objects']], flush=True)
    # Keep live addon/cache objects intact until process exit. Removing them
    # under legacy dependency-graph/material handlers can crash Blender. Write
    # only a fresh scene and its explicit ordinary-mesh dependencies instead.
    frozen_scene = bpy.data.scenes.new('Frozen fluid presentation')
    frozen_scene.render.fps = scene.render.fps
    frozen_scene.render.fps_base = scene.render.fps_base
    for obj in copies:
        frozen_scene.collection.objects.link(obj)
    frozen_scene.frame_start, frozen_scene.frame_end = 1, len(frames)
    addon_utils.disable('flip_fluids_addon', default_set=True)
    bpy.context.window.scene = frozen_scene
    frozen_scene.frame_set(1)
    bpy.context.view_layer.update()
    assert all(not obj.modifiers and obj.parent is None for obj in copies)
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(output), {frozen_scene}, path_remap='RELATIVE', fake_user=False)
    report = {'schema_version': 2, 'backend': 'flip-1.0.9b-blender-2.93.18',
              'package_type': os.environ.get('ESIR_FLIP_PACKAGE_TYPE', 'unclassified'),
              'blender': bpy.app.version_string, 'addon_required_for_render': False,
              'input': str(Path(input_path).resolve()),
              'input_sha256': hashlib.sha256(Path(input_path).read_bytes()).hexdigest(),
              'output_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
              'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'witness_generator_sha256': hashlib.sha256(Path(__file__).with_name('transfer.py').read_bytes()).hexdigest(),
              'capture_settings': capture_settings, 'preparation': preparation,
              'roles': roles, 'poses': records,
              'source_fps': scene.render.fps, 'source_fps_base': scene.render.fps_base,
              'empty_poses': [row['pose'] for row in records if not any(item['vertices'] for item in row['objects'])]}
    output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--addon-root', default=os.environ.get('ESIR_FLIP_ADDON_ROOT'))
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--poses', required=True)
    parser.add_argument('--components', default='surface,foam,spray')
    parser.add_argument('--prefix', default='fluid_')
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    assert args.addon_root, 'Pass addon root or use the isolated launcher'
    open_cache(args.input, args.addon_root)
    freeze(args.input, args.output, [int(value) for value in args.poses.split(',')],
           args.components.split(','), args.prefix)


if __name__ == '__main__':
    main()
