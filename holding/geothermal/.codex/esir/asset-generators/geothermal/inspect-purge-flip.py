"""Inspect isolated FLIP Fluids examples without saving or running a bake.

Load the unmodified addon from staging for this background process only. Do not
install it into the user's Blender preferences or execute embedded text scripts.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sys

import bpy
import addon_utils

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--addon-root', type=Path, required=True)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--') + 1:])
sys.path.insert(0, str(args.addon_root.resolve()))
# The addon reads its preference entry during registration. This creates the
# entry in this process only; never call save_userpref or install into AppData.
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
assert hasattr(bpy.types.Object, 'flip_fluid'), 'Addon did not register'
bpy.ops.wm.open_mainfile(filepath=str(args.input.resolve()), use_scripts=False)


def value(raw):
    if hasattr(raw, 'to_dict'):
        return {key: value(item) for key, item in raw.to_dict().items()}
    if hasattr(raw, 'to_list'):
        return raw.to_list()
    if isinstance(raw, dict):
        return {key: value(item) for key, item in raw.items()}
    if isinstance(raw, (list, tuple)):
        return [value(item) for item in raw]
    if isinstance(raw, bpy.types.ID):
        return {'id_type': type(raw).__name__, 'name': raw.name}
    return raw


report = {
    'source': str(args.input.resolve()),
    'source_sha256': hashlib.sha256(args.input.read_bytes()).hexdigest(),
    'blender': bpy.app.version_string,
    'frame_range': [bpy.context.scene.frame_start, bpy.context.scene.frame_end],
    'fps': bpy.context.scene.render.fps,
    'objects': [],
    'text_blocks': [{'name': text.name, 'body': text.as_string()}
                    for text in bpy.data.texts],
    'materials': [material.name for material in bpy.data.materials],
}
for obj in bpy.data.objects:
    report['objects'].append({
        'name': obj.name, 'type': obj.type, 'location': list(obj.location),
        'dimensions': list(obj.dimensions), 'hide_render': obj.hide_render,
        'flip_active': obj.flip_fluid.is_active,
        'flip_type': obj.flip_fluid.object_type,
        'properties': value(obj.get('flip_fluid', {})),
    })
args.output.parent.mkdir(parents=True, exist_ok=True)
args.output.write_text(json.dumps(report, indent=2) + '\n', encoding='utf8')
print(json.dumps({'report': str(args.output), 'objects': len(report['objects']),
                  'text_blocks': [text['name'] for text in report['text_blocks']]}))
