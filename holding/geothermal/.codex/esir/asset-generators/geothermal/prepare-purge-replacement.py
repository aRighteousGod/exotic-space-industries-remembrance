"""Preserve and prepare the supplied purge GLB; never use the legacy reshaper.

Run with Blender --background --factory-startup --python ... -- --source GLB
--output NEW_DIRECTORY. The first inspection records source-space measurements;
production preparation requires an explicit reviewed measurement specification.
"""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = Path(__file__).resolve().parents[4]


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def bounds(points):
    return [points.min(axis=0).tolist(), points.max(axis=0).tolist()]


def inspect_mesh(obj):
    """Join coincident UV seam vertices diagnostically, without welding artwork."""
    mesh = obj.data
    coordinates = np.empty(len(mesh.vertices) * 3, dtype=np.float64)
    mesh.vertices.foreach_get('co', coordinates)
    coordinates = coordinates.reshape((-1, 3))
    parents = list(range(len(coordinates)))

    def find(a):
        while parents[a] != a:
            parents[a] = parents[parents[a]]
            a = parents[a]
        return a

    def join(a, b):
        a, b = find(a), find(b)
        if a != b:
            parents[b] = a

    quantized = np.round(coordinates / 1e-5).astype(np.int64)
    positions = {}
    for index, xyz in enumerate(quantized):
        key = tuple(xyz)
        if key in positions:
            join(index, positions[key])
        else:
            positions[key] = index
    edges = np.empty(len(mesh.edges) * 2, dtype=np.int32)
    mesh.edges.foreach_get('vertices', edges)
    for a, b in edges.reshape((-1, 2)):
        join(int(a), int(b))
    groups = {}
    for index in range(len(coordinates)):
        groups.setdefault(find(index), []).append(index)
    components = []
    for indices in groups.values():
        points = coordinates[indices]
        components.append({'vertices': len(indices), 'bounds': bounds(points),
            'first_vertex': indices[0], 'classification': 'unverified source assembly'})
    components.sort(key=lambda row: -row['vertices'])
    slices = []
    for z in np.arange(-.3, .301, .025):
        points = coordinates[np.abs(coordinates[:, 2] - z) < .006]
        if len(points):
            slices.append({'z': float(z), 'count': len(points), 'bounds': bounds(points)})
    return {'name': obj.name, 'vertices': len(mesh.vertices), 'faces': len(mesh.polygons),
        'bounds': bounds(coordinates), 'materials': [mat.name for mat in mesh.materials],
        'uv_layers': [layer.name for layer in mesh.uv_layers],
        'components': components, 'bearing_slices': slices}


def inspection_views(output, low, high):
    scene = bpy.context.scene
    center = Vector([(low[i]+high[i])/2 for i in range(3)])
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 24
    scene.render.resolution_x = 640
    scene.render.resolution_y = 640
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.world = bpy.data.worlds.new('Inspection world')
    scene.world.use_nodes = True
    scene.world.node_tree.nodes['Background'].inputs['Strength'].default_value = .65
    for name, position, energy, size in [('key', (-3,-4,6), 700, 4), ('fill', (3,2,4), 350, 3)]:
        light = bpy.data.lights.new(name, 'AREA'); light.energy = energy; light.shape = 'DISK'; light.size = size
        obj = bpy.data.objects.new(name, light); scene.collection.objects.link(obj); obj.location = position
        obj.rotation_euler = (center-obj.location).to_track_quat('-Z', 'Y').to_euler()
    camera = bpy.data.cameras.new('Inspection camera'); camera.type = 'ORTHO'; camera.ortho_scale = 2.55
    obj = bpy.data.objects.new('Inspection camera', camera); scene.collection.objects.link(obj); scene.camera = obj
    for name, position in [('front-x', (5,0,.2)), ('side-y', (0,5,.2)), ('top', (0,0,5))]:
        obj.location = center + Vector(position)
        obj.rotation_euler = (center-obj.location).to_track_quat('-Z', 'Y').to_euler()
        scene.render.filepath = str(output / (name+'.png')); bpy.ops.render.render(write_still=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    source, output = args.source.resolve(), args.output.resolve()
    assert output.is_relative_to(ROOT / 'output/meshy/geothermal'), 'Use the protected geothermal source staging root'
    output.mkdir(parents=True, exist_ok=False)
    source_hash = digest(source)
    copy = output / 'source.glb'; shutil.copyfile(source, copy)
    assert digest(copy) == source_hash
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.import_scene.gltf(filepath=str(copy))
    meshes = [obj for obj in bpy.data.objects if obj.type == 'MESH']
    for obj in meshes:
        obj.data.transform(obj.matrix_world); obj.matrix_world = Matrix.Identity(4); obj.parent = None
    records = [inspect_mesh(obj) for obj in meshes]
    record = {'source': str(source), 'source_sha256': source_hash, 'immutable_copy': str(copy.relative_to(ROOT)),
        'generator_sha256': digest(Path(__file__)), 'meshes': records,
        'status': 'inspection; no production separation or alignment acceptance'}
    (output/'inspection.json').write_text(json.dumps(record, indent=2)+'\n')
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(output/'imported.blend'))
    low = [min(row['bounds'][0][i] for row in records) for i in range(3)]
    high = [max(row['bounds'][1][i] for row in records) for i in range(3)]
    inspection_views(output, low, high)
    assert digest(source) == source_hash


if __name__ == '__main__':
    main()
