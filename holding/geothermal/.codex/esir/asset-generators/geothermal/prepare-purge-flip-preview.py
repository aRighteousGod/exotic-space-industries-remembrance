"""Freeze four unaltered demo-cache poses for the existing Factorio renderer.

Preserve the watermarked liquid surface and native whitewater modifiers. These
are review poses, not a production loop or accepted final sprite assets.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--addon-root', type=Path, required=True)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--poses', default='8,16,24,32')
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(args.addon_root.resolve()))
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()), use_scripts=False)
bpy.context.preferences.filepaths.save_version = 0
scene = bpy.context.scene
domain = scene.flip_fluid.get_domain_properties()
assert domain is not None
domain_object = scene.flip_fluid.get_domain_object()
poses = [int(value) for value in args.poses.split(',')]


def material(name, color, roughness, coverage=1):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    shader = next(node for node in mat.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    shader.inputs['Base Color'].default_value = (*color, 1)
    shader.inputs['Roughness'].default_value = roughness
    shader.inputs['Specular IOR Level'].default_value = .3
    if coverage < 1:
        clear = mat.node_tree.nodes.new('ShaderNodeBsdfTransparent')
        mix = mat.node_tree.nodes.new('ShaderNodeMixShader')
        mix.inputs[0].default_value = coverage
        mat.node_tree.links.new(clear.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(shader.outputs[0], mix.inputs[2])
        output = next(node for node in mat.node_tree.nodes if node.type == 'OUTPUT_MATERIAL')
        mat.node_tree.links.new(mix.outputs[0], output.inputs['Surface'])
    return mat


wet = material('Pale sterilant liquid', (.35, .48, .49), .45, .38)
foam = material('Fine whitewater foam', (.9, .95, .94), .62)
copies = []
records = []
for pose, frame in enumerate(poses, 1):
    scene.frame_set(frame)
    bpy.context.view_layer.update()
    dependency = domain_object.copy()
    dependency.data = domain_object.data.copy()
    dependency.name = f'geo_flip_{pose}_domain_dependency'
    dependency.animation_data_clear()
    dependency.flip_fluid.is_active = False
    dependency.hide_render = True
    dependency['presentation_role'] = 'hidden solver-domain geometry dependency'
    dependency['geo_render_dependency'] = True
    scene.collection.objects.link(dependency)
    copies.append(dependency)
    remap = {domain_object: dependency}
    row = {'pose': pose, 'simulation_frame': frame, 'objects': []}
    for kind in ('surface', 'foam', 'spray'):
        cache = getattr(domain.mesh_cache, kind)
        original = cache.get_cache_object()
        assert original is not None, kind
        obj = original.copy()
        obj.data = original.data.copy()
        obj.name = f'geo_flip_{pose}_{kind}'
        obj.animation_data_clear()
        scene.collection.objects.link(obj)
        remap[original] = obj
        mat = wet if kind == 'surface' else foam
        obj.data.materials.clear()
        obj.data.materials.append(mat)
        for poly in obj.data.polygons:
            poly.use_smooth = True
        modifiers = []
        for mod in obj.modifiers:
            if mod.type != 'NODES':
                continue
            sockets = []
            for socket in mod.node_group.interface.items_tree:
                if socket.item_type != 'SOCKET' or socket.in_out != 'INPUT':
                    continue
                if socket.socket_type == 'NodeSocketMaterial':
                    mod[socket.identifier] = mat
                if socket.socket_type == 'NodeSocketObject':
                    reference = mod.get(socket.identifier)
                    if reference is not None:
                        assert reference in remap, (obj.name, socket.name, reference.name)
                        mod[socket.identifier] = remap[reference]
                resolved = mod.get(socket.identifier)
                if isinstance(resolved, bpy.types.ID):
                    resolved = {'id_type': type(resolved).__name__, 'name': resolved.name}
                elif hasattr(resolved, 'to_list'):
                    resolved = resolved.to_list()
                sockets.append({'name': socket.name, 'id': socket.identifier, 'value': resolved})
            modifiers.append({'name': mod.name, 'sockets': sockets})
        for keyframe in range(1, len(poses) + 1):
            obj.hide_render = keyframe != pose
            obj.keyframe_insert('hide_render', frame=keyframe)
        coordinates = [tuple(vertex.co) for vertex in original.data.vertices]
        copied_coordinates = [tuple(vertex.co) for vertex in obj.data.vertices]
        assert coordinates == copied_coordinates, 'Frozen vertex coordinates differ'
        point_witness = None
        if kind != 'surface':
            values = {socket['name']: socket['value'] for modifier in modifiers
                      for socket in modifier['sockets']}
            assert not values['Duplicate and Randomize Particles']
            assert not values['Lifetime Based Particle Scaling']
            # Unit-scale trial; random scaling can only shrink particles. A
            # doubled maximum radius is deliberately conservative for framing.
            radius = 2 * values['Particle Scale'] * values['Particle Scale Multiplier']
            if coordinates:
                bounds = [[min(p[i] for p in coordinates) - radius for i in range(3)],
                          [max(p[i] for p in coordinates) + radius for i in range(3)]]
                obj['geo_pointcloud_bounds'] = bounds
                point_witness = {'count': len(coordinates), 'local_bounds': bounds,
                                 'conservative_radius': radius,
                                 'positions_sha256': hashlib.sha256(
                                     json.dumps(coordinates).encode()).hexdigest()}
        native_bounds = [list(corner) for corner in original.evaluated_get(
            bpy.context.evaluated_depsgraph_get()).bound_box]
        row['objects'].append({'kind': kind, 'name': obj.name,
                               'vertices': len(obj.data.vertices),
                               'polygons': len(obj.data.polygons), 'modifiers': modifiers,
                               'vertex_coordinates_equal': True,
                               'point_cloud_witness': point_witness,
                               'native_evaluated_bounds': native_bounds})
        copies.append(obj)
    records.append(row)
# Freeze only the review copies. The downloaded scene and simulation cache are
# untouched, including demo mesh watermark geometry.
for obj in list(bpy.data.objects):
    if obj not in copies:
        bpy.data.objects.remove(obj, do_unlink=True)
for row in records:
    scene.frame_set(row['pose'])
    bpy.context.view_layer.update()
    for item in row['objects']:
        obj = bpy.data.objects[item['name']]
        frozen_bounds = [list(corner) for corner in obj.evaluated_get(
            bpy.context.evaluated_depsgraph_get()).bound_box]
        delta = max(abs(a-b) for left, right in zip(item['native_evaluated_bounds'], frozen_bounds)
                    for a, b in zip(left, right))
        item['frozen_evaluated_bounds'] = frozen_bounds
        item['bounds_max_delta'] = delta if item['kind'] == 'surface' else None
        if item['kind'] == 'surface':
            assert delta < .0001, (obj.name, 'evaluated bounds changed', delta)
        else:
            item['evaluated_bounds_status'] = 'point cloud has no usable mesh bound_box; see point witness'
scene.frame_start = 1
scene.frame_end = len(poses)
scene.frame_set(1)
args.output.parent.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(args.output.resolve()))
report = {'evaluation_only': True,
          'watermark_preservation': 'all source surface vertices copied unchanged; no filtering',
          'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
          'input': str(args.input), 'poses': records}
args.output.with_suffix('.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
print(json.dumps({'output': str(args.output), 'poses': [
    {'frame': row['simulation_frame'], 'counts': [
        [obj['kind'], obj['vertices']] for obj in row['objects']]}
    for row in records]}), flush=True)
