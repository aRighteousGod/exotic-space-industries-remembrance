"""Identify the textured source faces at measured stock-cover contact sections.

Read-only Blender inspection; no save, mesh change or render.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sha = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--projection', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    output = args.output.resolve()
    assert output.is_relative_to(ROOT / 'output') and not output.exists()
    record = json.loads(args.projection.read_text())
    source = ROOT / record['inputs'][0]['path']
    assert sha(source) == record['inputs'][0]['sha256']
    bpy.ops.wm.open_mainfile(filepath=str(source), use_scripts=False)
    mesh = bpy.data.objects['geo_fixed_authored_chassis'].data
    mesh.calc_loop_triangles()
    uv = mesh.uv_layers.active.data
    images = {}
    rows = []
    for facing in record['facings']:
        for section in facing['sections']:
            contact = section['front_axis']
            tri = mesh.loop_triangles[contact['triangle']]
            assert list(tri.vertices) == contact['vertex_indices']
            material = mesh.materials[tri.material_index]
            center_uv = np.mean([uv[index].uv[:] for index in tri.loops], axis=0)
            samples = []
            for node in material.node_tree.nodes:
                if node.type != 'TEX_IMAGE' or not node.image:
                    continue
                image = node.image
                if image.name not in images:
                    pixels = np.empty(len(image.pixels), dtype=np.float32)
                    image.pixels.foreach_get(pixels)
                    images[image.name] = pixels.reshape(image.size[1], image.size[0], image.channels)
                pixels = images[image.name]
                x, y = (center_uv % 1 * np.array(image.size)).astype(int)
                samples.append({'image': image.name, 'colorspace': image.colorspace_settings.name,
                                'rgba_at_triangle_centroid': pixels[y, x].tolist()})
            rows.append({'facing': facing['facing'], 'height': section['height'],
                         'triangle': contact['triangle'], 'polygon': tri.polygon_index,
                         'vertices': list(tri.vertices), 'material': material.name,
                         'normal': list(tri.normal), 'uv_centroid': center_uv.tolist(), 'textures': samples})
    assert sha(source) == record['inputs'][0]['sha256']
    result = {'schema': 1, 'source': record['inputs'][0],
              'projection_sha256': sha(args.projection), 'generator_sha256': sha(__file__),
              'rows': rows, 'boundary': 'Face/material samples only; no deformation or appearance acceptance'}
    output.write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps({'output': str(output), 'faces': len(rows), 'images': list(images), 'source_unchanged': True}))


if __name__ == '__main__':
    main()
