"""Reopen private preset templates and verify translated settings/materials."""
import argparse
import json
import os
from pathlib import Path
import sys
import addon_utils
import bpy

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--input', type=Path, required=True)
parser.add_argument('--output', type=Path, required=True)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:])
assert not args.output.exists() and bpy.app.version == (5, 3, 0)
sys.path.insert(0, os.environ['ESIR_FLIP_ADDON_ROOT'])
addon_utils.enable('flip_fluids_addon', default_set=True, persistent=True)
report = json.loads((args.input/'migration.json').read_text())
checks = 0
templates = 0
for preset in report['presets']:
    if 'template' not in preset:
        continue
    bpy.ops.wm.open_mainfile(filepath=str((args.input/preset['template']).resolve()), use_scripts=False)
    domain = bpy.context.scene.flip_fluid.get_domain_properties()
    assert domain is not None
    for entry in preset['converted']:
        _, group, field = entry['target'].split('.')
        value = getattr(getattr(domain, group), field)
        if hasattr(value, 'value_min'):
            value = [value.value_min, value.value_max]
        elif hasattr(value, '__iter__') and not isinstance(value, str):
            value = list(value)
        assert value == entry['actual'], (preset['name'], entry['target'], value, entry['actual'])
        if group == 'materials' and value != 'MATERIAL_NONE':
            assert value in bpy.data.materials, (preset['name'], 'Missing shader dependency', value)
        checks += 1
    templates += 1
assert templates == 14
args.output.write_text(json.dumps({'passed': True, 'templates': templates, 'setting_checks': checks,
                                  'blender': bpy.app.version_string, 'simulation_bakes': 0}, indent=2)+'\n')
print('Preset template reopen checks:', checks, flush=True)
