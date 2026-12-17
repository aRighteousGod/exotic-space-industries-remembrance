"""Install/enable or reopen the built FLIP ZIP in a caller-selected profile."""
import argparse
import ctypes
import json
import os
from pathlib import Path
import sys
import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--zip', type=Path)
parser.add_argument('--output', type=Path, required=True)
parser.add_argument('--reopen', type=Path)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert bpy.app.version == (5, 3, 0)
assert not args.output.exists()
assert not any(word in os.environ.get('PATH', '').lower() for word in ('msys', 'ucrt64')), 'Native test must use a clean PATH'
if args.zip:
    bpy.ops.preferences.addon_install(filepath=str(args.zip.resolve()), overwrite=False)
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
import flip_fluids_addon
from flip_fluids_addon.ffengine.fluidsimulation import FluidSimulation
from flip_fluids_addon.utils import installation_utils
installation_utils.complete_installation()
simulation = FluidSimulation()
assert simulation.get_version() == (1, 8, 9)
assert tuple(flip_fluids_addon.bl_info['version']) == (1, 8, 9)
addon = Path(flip_fluids_addon.__file__).parent
libraries = [str(path) for path in (addon/'ffengine/lib').glob('*ff*engine*.dll')]
assert len(libraries) == 2
loaded = [ctypes.CDLL(path) for path in libraries]
if args.reopen:
    bpy.ops.wm.open_mainfile(filepath=str(args.reopen.resolve()), use_scripts=False)
    assert 'flip_fluids_addon' in bpy.context.preferences.addons
else:
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(args.output.with_suffix('.blend').resolve()))
bpy.ops.wm.save_userpref()
report = {'passed': True, 'blender': bpy.app.version_string, 'executable': bpy.app.binary_path,
          'addon_version': list(flip_fluids_addon.bl_info['version']), 'native_version': list(simulation.get_version()),
          'native_libraries': libraries, 'compiler_on_path': False, 'reopened': bool(args.reopen),
          'addon_root': str(addon)}
args.output.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report), flush=True)
