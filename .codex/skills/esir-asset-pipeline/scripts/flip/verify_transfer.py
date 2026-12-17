"""Verify frozen FLIP meshes in the backend's exact clean Blender version."""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from transfer import compare, witness


def verify(input_path, output):
    assert 'flip_fluids_addon' not in sys.modules
    input_path, output = Path(input_path), Path(output)
    assert not output.exists(), 'Use a new verification receipt'
    report = json.loads(input_path.with_suffix('.json').read_text(encoding='utf8'))
    versions = {'flip-1.0.9b-blender-2.93.18': (5, 1, 1),
                'flip-1.8.9-blender-5.3.0': (5, 3, 0)}
    assert report['backend'] in versions, 'Unknown transfer backend'
    assert bpy.app.version == versions[report['backend']], 'Use the backend exact rendering profile'
    assert report['schema_version'] == 2
    assert hashlib.sha256(input_path.read_bytes()).hexdigest() == report['output_sha256']
    bpy.ops.wm.open_mainfile(filepath=str(input_path.resolve()), use_scripts=False)
    scene = bpy.context.scene
    if 'source_fps' in report:
        assert scene.render.fps == report['source_fps'] and scene.render.fps_base == report['source_fps_base']
    checks = 0
    for row in report['poses']:
        scene.frame_set(row['pose'])
        bpy.context.view_layer.update()
        assert {obj.name for obj in scene.objects if not obj.hide_render} == {item['name'] for item in row['objects']}
        checks += 1
        for item in row['objects']:
            obj = bpy.data.objects[item['name']]
            assert obj.parent is None and not obj.modifiers and not obj.constraints
            assert not obj.animation_data.drivers
            compare(witness(obj, include_attributes='mesh_attributes' in item), item, obj.name)
            checks += 11
    assert len(scene.objects) == sum(len(row['objects']) for row in report['poses']) and not bpy.data.texts
    receipt = {'passed': True, 'checks': checks + 1, 'poses': len(report['poses']),
               'blender': bpy.app.version_string, 'addon_loaded': False,
               'package_type': report['package_type'],
               'input_sha256': report['output_sha256'],
               'manifest_sha256': hashlib.sha256(input_path.with_suffix('.json').read_bytes()).hexdigest(),
               'generator_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output.write_text(json.dumps(receipt, indent=2) + '\n', encoding='utf8')
    print(json.dumps(receipt), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
    verify(args.input, args.output)


if __name__ == '__main__':
    main()
