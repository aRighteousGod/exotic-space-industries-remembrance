"""Exercise the packaged FLIP Alembic engine on a bounded existing cache."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys
import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--cache', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not args.output.exists()
args.output.mkdir(parents=True)
sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
import flip_fluids_addon
path = Path(flip_fluids_addon.__file__).parent/'ffengine/lib/libffalembicengine.dll'
library = ctypes.CDLL(str(path))
operation = library.alembic_io_flip_fluids_cache_to_alembic
operation.argtypes, operation.restype = [ctypes.c_char_p], None
destination = args.output/'impact.abc'
settings = {'cache_directory': str(args.cache.resolve()), 'alembic_filepath': str(destination.resolve()), 'frame_start': 10, 'frame_end': 12}
operation(json.dumps(settings).encode('utf8'))
assert destination.is_file() and destination.stat().st_size > 1000
addon_utils.disable('flip_fluids_addon', default_set=True)
scene = bpy.data.scenes.new('Native Alembic reopen')
bpy.context.window.scene = scene
bpy.ops.wm.alembic_import(filepath=str(destination.resolve()), as_background_job=False)
scene.frame_set(10)
bpy.context.view_layer.update()
meshes = [o for o in scene.objects if o.type == 'MESH']
assert meshes and any(len(o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.polygons) for o in meshes)
report = {'passed': True, 'settings': settings, 'bytes': destination.stat().st_size,
          'blender': bpy.app.version_string, 'objects': [{'name': o.name, 'type': o.type} for o in scene.objects]}
(args.output/'verification.json').write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report), flush=True)
