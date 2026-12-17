"""Lossless atlas custody and declared registration for machinery candidates.

This does not establish material, native composition or continuous-motion
acceptance. Older manifests do not record complete camera transforms.
"""
import hashlib
import importlib.util
import json
import math
from pathlib import Path
import re
import sys

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from png_frames import read_frame
from render_region_exception import load_exception, validate_bounds

_spec = importlib.util.spec_from_file_location('geothermal_pack_render', Path(__file__).with_name('pack-render.py'))
_packer = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_packer)

PASSES = {'Object': ('object', 'object_0.png'), 'Shadow': ('shadow', 'object_shadow_0.png'),
          'Light A': ('light-alpha', 'object_lightA_0.png')}


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def registration(manifest, role, name):
    frames = 1 if role == 'base' else 32
    require(manifest['kind'] == 'factorio_preset_render' and manifest['asset_name'] == name
            and manifest['geothermal_asset_role'] == role, 'Render asset or role differs')
    require(manifest['dry_run'] is False and manifest['preflight_only'] is False,
            'A diagnostic manifest is not a completed render')
    require(manifest['directions'] == 4 and manifest['animation_frames'] == frames
            and manifest['frames'] == 4*frames, 'Unexpected render sequence')
    require(manifest['preflight']['passed'] and not manifest['preflight']['framing']['framing_risk']
            and manifest['preflight']['framing_checked_poses'] == 4*frames, 'Unqualified framing')
    require(manifest['normalization'] == {'enabled': False}
            and manifest['auto_ortho_scale'] is False and not manifest['auto_prep']['enabled'],
            'Role renders must retain a fixed source origin and projection')
    require(manifest['rotation_denominator'] == 4 and manifest['factorio_direction_count'] == 4
            and not manifest['back_equals_front'] and not manifest['rolling_stock_sloped']
            and not manifest['rolling_stock_ramp_yaw_pairs'] and manifest['unit_directions'] is None,
            'Unsupported machinery rotation layout')
    source = (ROOT/manifest['source']).resolve()
    require(digest(source) == manifest['geothermal_source_sha256'], 'Prepared source changed')
    require(re.fullmatch(r'[0-9a-f]{64}', manifest['geothermal_render_generator_sha256']),
            'Missing renderer identity')
    quality = manifest['scene']['render_quality']
    require(quality['profile'] == manifest['quality'], 'Quality profile differs')
    require(math.isfinite(manifest['ortho_scale']) and manifest['ortho_scale'] > 0,
            'Invalid orthographic scale')
    return {key: manifest[key] for key in (
        'geothermal_source_sha256', 'geothermal_render_generator_sha256',
        'initial_angle', 'ortho_scale', 'tile_size', 'normalization',
        'resolved_lighting', 'resolved_material_lift')} | {
            'source': str(source), 'preset_blend': str((ROOT/manifest['preset_blend']).resolve()),
            'render_quality': quality}


def validate_role(asset, role):
    source, raw_source = (ROOT/asset[role]).resolve(), (ROOT/asset[role+'_raw']).resolve()
    crop_path, manifest_path = source/'crop-manifest.json', raw_source/'factorio-preset-render-manifest.json'
    crop = json.loads(crop_path.read_text(encoding='utf-8-sig'))
    manifest = json.loads(manifest_path.read_text(encoding='utf-8-sig'))
    exception = load_exception(crop.get('render_region_exception'), manifest_path, manifest)
    if exception:
        require(crop['render_region_exception'] == exception.receipt, 'Placeholder exception receipt changed')
    require(digest(manifest_path) == crop['source_manifest_sha256'], 'Crop refers to another render')
    reg = registration(manifest, role, asset['name'])
    frames, columns, rows = (1, 1, 1) if role == 'base' else (32, 8, 4)
    require(crop['asset_role'] == role and crop['split_directions'] is True
            and crop['directions'] == 4 and crop['animation_frames'] == frames
            and crop['frames'] == 4*frames and not crop.get('split_groups')
            and not crop.get('source_frame_selection'), 'Crop sequence or role differs')
    require(not crop.get('alpha_placeholder', True), 'Placeholder art is not a reviewed candidate')
    require((crop['columns'], crop['rows']) == (columns, rows), 'Layout differs from native line_length')
    dimensions, rect = crop['source_dimensions'], crop['crop']
    require(dimensions == reg['render_quality']['output_dimensions'], 'Source dimensions differ from quality receipt')
    require(len(rect) == 4 and all(type(v) is int for v in rect)
            and 0 <= rect[0] < rect[2] <= dimensions[0]
            and 0 <= rect[1] < rect[3] <= dimensions[1], 'Invalid crop rectangle')
    width, height = rect[2]-rect[0], rect[3]-rect[1]
    require((width, height) == (crop['frame_width'], crop['frame_height'])
            and max(width*columns, height*rows) <= 8192, 'Invalid atlas dimensions')
    pixels_per_tile = dimensions[0]/manifest['ortho_scale']
    expected = [32/pixels_per_tile, (rect[0]+width/2-dimensions[0]/2)/pixels_per_tile,
                (rect[1]+height/2-dimensions[1]/2)/pixels_per_tile]
    require(len(crop['shift']) == 2 and all(math.isclose(a, b, rel_tol=0, abs_tol=1e-12)
            for a, b in zip([crop['scale'], *crop['shift']], expected)), 'Crop scale/shift loses the source origin')
    pass_names = {folder for folder, (native, _) in PASSES.items() if native in manifest['passes']}
    require(set(manifest['passes']) <= {row[0] for row in PASSES.values()}
            and {'Object', 'Shadow'} <= pass_names, 'Unsupported or missing machinery pass')
    require(set(crop['passes']) == set(crop['visibility']) == pass_names, 'Crop pass inventory differs')
    inputs = crop['inputs']
    expected_inputs = {f'{folder}/{frame:04d}.png' for folder in pass_names for frame in range(1, 4*frames+1)}
    normalized = [Path(row['path']).as_posix() for row in inputs]
    require(len(normalized) == len(set(normalized)) and set(normalized) == expected_inputs,
            'Raw input inventory is incomplete or duplicated')
    hashes = dict(zip(normalized, (row['sha256'] for row in inputs)))
    comparisons = 0
    for folder in sorted(pass_names):
        require({p.name for p in (raw_source/folder).glob('*.png')}
                == {f'{frame:04d}.png' for frame in range(1, 4*frames+1)}, 'Raw frame sequence differs')
        require(set(crop['visibility'][folder]) == {f'{frame:04d}' for frame in range(1, 4*frames+1)},
                'Visibility does not cover every frame')
        entries = crop['passes'][folder]
        require(len(entries) == 4, 'Missing direction atlas')
        for index, entry in enumerate(entries):
            path = (ROOT/entry['path']).resolve()
            require(path == (source/f'direction-{index}/.Sheets'/PASSES[folder][1]).resolve(),
                    'Atlas direction or pass path differs')
            require(digest(path) == entry['sha256'], 'Packed atlas changed')
            sheet, depth, metadata = read_frame(path)
            require(sheet.shape[:2] == (height*rows, width*columns), 'Atlas dimensions differ')
            require(path.read_bytes()[25] == 6, 'Atlas lacks explicit RGBA channels')
            for frame in range(frames):
                number = index*frames+frame+1
                raw_path = raw_source/folder/f'{number:04d}.png'
                require(digest(raw_path) == hashes[f'{folder}/{number:04d}.png'], 'Raw frame changed')
                raw, raw_depth, raw_metadata = read_frame(raw_path)
                require(raw_path.read_bytes()[25] == 6 and raw.shape[:2] == (dimensions[1], dimensions[0]),
                        'Raw dimensions or channels differ')
                require(depth == raw_depth and metadata == raw_metadata, 'PNG depth or color metadata differs')
                bounds = _packer.visible_bounds(raw, raw_depth, folder)
                validate_bounds(bounds, dimensions, manifest, folder, number, raw_path, exception)
                _packer.validate_visibility(crop['visibility'][folder][f'{number:04d}'], bounds,
                    {'render_manifest_sha256': crop['source_manifest_sha256']}, folder, number, raw_path)
                if bounds:
                    require(min(bounds[0]-rect[0], bounds[1]-rect[1], rect[2]-bounds[2], rect[3]-bounds[3]) >= 2,
                            'Crop removes visible pixels or their two-pixel margin')
                x, y = frame % columns*width, frame//columns*height
                require(np.array_equal(raw[rect[1]:rect[3], rect[0]:rect[2]], sheet[y:y+height, x:x+width]),
                        'Packed channel bytes differ from raw render')
                comparisons += 1
    witness = {'crop_sha256': digest(crop_path), 'raw_manifest_sha256': digest(manifest_path),
                       'raw_channel_comparisons': comparisons, 'raw_pixel_equality': True,
                       'color_metadata_equality': True, 'registration': reg,
                       'bindings': {str(path): digest(path) for path in (crop_path, manifest_path, Path(reg['source']))}}
    if exception:
        exception.finish()
        witness['accepted_placeholder_exception'] = exception.receipt
        witness['bindings'].update(exception.bindings)
    return crop, reg, witness


def merge_catalogue(original, replacements):
    """Accept the generated one-row-per-machine grammar only; never evaluate Lua."""
    lines = original.splitlines(keepends=True)
    starts = [i for i, line in enumerate(lines) if line.strip() == 'return {']
    require(len(starts) == 1 and lines[-1].strip() == '}', 'Unrecognized catalogue structure')
    start = starts[0]
    number = r'-?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?'
    part = r'(?:base|motion|full)=\{width=\d+,height=\d+,scale='+number+r',shift=\{'+number+','+number+r'\},glow=(?:true|false)\}'
    grammar = r'\s*\{name="([a-z][a-z0-9-]*)",kind="[a-z-]+",mode="(?:native|native-full|worker|ambient|generator)",'+part+'(?:,'+part+r')*\},\s*'
    kept, seen = [], set()
    newline = '\r\n' if '\r\n' in original else '\n'
    for line in lines[start+1:-1]:
        match = re.fullmatch(grammar, line)
        require(match is not None, 'Unrecognized catalogue row; preserve it for manual review')
        name = match.group(1)
        require(name not in seen, 'Duplicate installed catalogue row')
        seen.add(name)
        kept.append(replacements[name]+newline if name in replacements else line)
    kept.extend(row+newline for name, row in replacements.items() if name not in seen)
    return ''.join(lines[:start+1]+kept+[lines[-1]])
