"""Version-neutral mesh and material witnesses for the tested Blender bridge."""
from array import array
import hashlib
import json
from types import SimpleNamespace


def digest_values(collection, attribute, code, count):
    values = array(code, [0]) * count
    if count:
        collection.foreach_get(attribute, values)
    return hashlib.sha256(values.tobytes()).hexdigest()


def socket_name(name):
    return {'Specular IOR Level': 'Specular', 'Emission Color': 'Emission',
            'Transmission Weight': 'Transmission', 'Factor': 'Fac'}.get(name, name)


def material_record(material, ancestors=()):
    if material is None:
        return None
    row = {'name': material.name, 'nodes': [], 'links': []}
    animation = getattr(material, 'animation_data', None)
    assert not animation or not (animation.action or animation.drivers or animation.nla_tracks), 'Animated/driver materials need an explicit appearance adapter'
    if not material.use_nodes:
        row['diffuse_color'] = list(material.diffuse_color)
        return row
    for owner in (material, material.node_tree):
        animation = getattr(owner, 'animation_data', None)
        assert not animation or not (animation.action or animation.drivers or animation.nla_tracks), 'Animated/driver materials need an explicit appearance adapter'
    assert material.node_tree not in ancestors, 'Recursive shader dependency'
    ancestors = (*ancestors, material.node_tree)
    for node in material.node_tree.nodes:
        assert not getattr(node, 'object', None), 'Shader object references are not supported by the frozen bridge'
        fields = {}
        for socket in node.inputs:
            if not hasattr(socket, 'default_value'):
                continue
            name = socket_name(socket.name)
            if node.type == 'BSDF_TRANSPARENT' and name == 'Weight':
                # Blender 5.1.1 declares this internal socket available(false).
                assert not socket.is_linked and socket.default_value == 0, 'Unexpected transparent internal weight'
                continue
            if node.type == 'OUTPUT_MATERIAL' and name == 'Thickness' and not socket.is_linked and socket.default_value == 0:
                # Blender 5 adds this inert default socket to legacy materials.
                continue
            if node.type == 'BSDF_PRINCIPLED' and name not in (
                    'Base Color', 'Metallic', 'Roughness', 'IOR', 'Alpha', 'Specular',
                    'Emission', 'Emission Strength', 'Transmission'):
                continue
            raw = socket.default_value
            if isinstance(raw, (str, int, float, bool)):
                fields[name] = raw
            elif hasattr(raw, '__iter__'):
                fields[name] = list(raw)
        item = {'name': node.name, 'type': node.type, 'inputs': fields}
        if node.type == 'GROUP' and node.node_tree:
            proxy = SimpleNamespace(name=node.node_tree.name, use_nodes=True, node_tree=node.node_tree)
            item['group'] = material_record(proxy, ancestors)
        if hasattr(node, 'image') and node.image:
            assert node.image.packed_file, 'Pack image dependencies before freezing'
            item['image'] = {'name': node.image.name,
                             'sha256': hashlib.sha256(node.image.packed_file.data).hexdigest()}
        row['nodes'].append(item)
    row['nodes'].sort(key=lambda item: item['name'])
    row['links'] = sorted([link.from_node.name, socket_name(link.from_socket.name),
                           link.to_node.name, socket_name(link.to_socket.name)]
                          for link in material.node_tree.links)
    return row


def attribute_record(mesh):
    """Witness public named mesh attributes used by modern FLIP shaders."""
    formats = {'FLOAT': ('value', 'f', 1), 'INT': ('value', 'i', 1),
               'BOOLEAN': ('value', 'b', 1), 'FLOAT_VECTOR': ('vector', 'f', 3),
               'FLOAT_COLOR': ('color', 'f', 4), 'BYTE_COLOR': ('color', 'f', 4),
               'FLOAT2': ('vector', 'f', 2)}
    result = {}
    for attribute in mesh.attributes:
        # Blender owns dot-prefixed topology attributes; topology and positions
        # already have their own witnesses. UVs also have a dedicated witness.
        if attribute.name.startswith('.') or attribute.name == 'position' or attribute.name in mesh.uv_layers:
            continue
        assert attribute.data_type in formats, ('Unsupported named mesh attribute', attribute.name, attribute.data_type)
        field, code, width = formats[attribute.data_type]
        result[attribute.name] = {'type': attribute.data_type, 'domain': attribute.domain,
                                  'count': len(attribute.data),
                                  'sha256': digest_values(attribute.data, field, code, width*len(attribute.data))}
    return result


def witness(obj, include_attributes=False):
    mesh = obj.data
    colors = getattr(mesh, 'color_attributes', None) or getattr(mesh, 'vertex_colors', ())
    assert (include_attributes or not colors) and not getattr(mesh, 'has_custom_normals', False), 'Custom color attributes/normals need a dedicated transfer adapter'
    points = [obj.matrix_world @ vertex.co for vertex in mesh.vertices]
    bounds = [[min(point[i] for point in points) for i in range(3)],
              [max(point[i] for point in points) for i in range(3)]] if points else None
    record = {'vertices': len(mesh.vertices), 'polygons': len(mesh.polygons),
            'world_bounds': bounds, 'matrix_world': [list(row) for row in obj.matrix_world],
            'coordinates_sha256': digest_values(mesh.vertices, 'co', 'f', 3 * len(mesh.vertices)),
            'topology_sha256': digest_values(mesh.loops, 'vertex_index', 'i', len(mesh.loops)),
            'polygon_sizes_sha256': digest_values(mesh.polygons, 'loop_total', 'i', len(mesh.polygons)),
            'material_indices_sha256': digest_values(mesh.polygons, 'material_index', 'i', len(mesh.polygons)),
            'uv_layers': {layer.name: digest_values(layer.data, 'uv', 'f', 2 * len(mesh.loops)) for layer in mesh.uv_layers},
            'materials': [material_record(mat) for mat in mesh.materials]}
    if include_attributes:
        record['mesh_attributes'] = attribute_record(mesh)
    return record


def compare(actual, expected, location):
    for key in ('vertices', 'polygons', 'coordinates_sha256', 'topology_sha256',
                'polygon_sizes_sha256', 'material_indices_sha256', 'materials'):
        assert actual[key] == expected[key], (location, key,
            {'expected': expected[key], 'actual': actual[key]} if key == 'materials' else 'hash/count mismatch')
    if 'uv_layers' in expected:
        assert actual['uv_layers'] == expected['uv_layers'], (location, 'UV coordinates')
    if 'mesh_attributes' in expected:
        assert actual['mesh_attributes'] == expected['mesh_attributes'], (location, 'Named mesh attributes')
    for key in ('world_bounds', 'matrix_world'):
        if expected[key] is None:
            assert actual[key] is None, (location, key)
        else:
            assert max(abs(a-b) for left, right in zip(actual[key], expected[key])
                       for a, b in zip(left, right)) < .00001, (location, key)
