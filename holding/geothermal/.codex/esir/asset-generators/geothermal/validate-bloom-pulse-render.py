"""Bind one completed organ render to its chosen source, quality and frame set."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

from machinery_recovery import digest, inspect_png

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT/'.codex/skills/meshy-blender-spritesheet/scripts'))
from render_quality import resolve_quality


def validate(spec_path, name, output, prepared, process_path):
    spec = json.loads(spec_path.read_text(encoding='utf-8-sig'))
    row = next(row for row in spec['rows'] if row['name'] == name)
    assert spec['quality'] == 'final' and spec['cpu_threads'] == 14 and spec['cpu_reserve_percent'] == 12.5
    assert spec['motion_frames'] == 32 and spec['directions'] == 1 and spec['parallel_jobs'] == 1
    for key in ('source', 'metadata', 'prior_manifest'):
        assert digest(row[key]) == row[key+'_sha256'], 'Retained organ input changed'
    preparation = json.loads(prepared.with_suffix('.json').read_text())
    assert preparation['input'] == row and preparation['asset'] == name
    assert preparation['output_sha256'] == digest(prepared)
    assert preparation['generator_sha256'] == spec['generator_sha256']
    assert preparation['animation_frames'] == 32 and preparation['animation_speed'] == row['animation_speed']
    process = json.loads(process_path.read_text())
    assert process['status'] == 'exited' and process['exit_code'] == 0
    assert process['blender_threads'] == 14 and process['affinity_monitor'] is False
    assert 0 < int(process['child_environment']['OIDN_NUM_THREADS']) <= 14
    assert process['child_environment']['OIDN_SET_AFFINITY'] == '0'
    command = process['command']
    def argument(flag):
        assert command.count(flag) == 1, 'Missing or repeated render argument: '+flag
        return command[command.index(flag)+1]
    assert Path(argument('--input')).resolve() == prepared.resolve()
    assert Path(argument('--output-dir')).resolve() == output.resolve()
    assert argument('--asset-name') == 'mantle-bloom-'+name and argument('--asset-role') == 'full'
    assert argument('--quality') == 'final' and argument('--frames') == argument('--animation-frames') == '32'
    assert argument('--directions') == '1' and argument('--threads') == argument('--cpu-threads') == '14'
    assert argument('--cycles-compute-device') == 'cuda'
    assert '--no-normalize' in command and '--no-auto-ortho-scale' in command
    manifest_path = output/'factorio-preset-render-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['asset_name'] == 'mantle-bloom-'+name and manifest['geothermal_asset_role'] == 'full'
    assert not manifest['dry_run'] and not manifest['preflight_only']
    assert manifest['frames'] == manifest['animation_frames'] == 32 and manifest['directions'] == 1
    assert manifest['preflight']['passed'] and manifest['preflight']['framing_checked_poses'] == 32
    assert not manifest['preflight']['framing']['framing_risk']
    assert Path(manifest['source']).resolve() == prepared.resolve()
    assert manifest['geothermal_source_sha256'] == digest(prepared)
    assert manifest['geothermal_render_generator_sha256'] == digest(Path(__file__).with_name('render-geothermal.py'))
    assert manifest['ortho_scale'] == row['ortho_scale'] and manifest['initial_angle'] == row['initial_angle']
    assert not manifest['auto_ortho_scale'] and manifest['normalization'] == {'enabled': False}
    assert manifest['quality'] == 'final'
    quality = manifest['scene']['render_quality']
    assert all(quality[key] == value for key, value in resolve_quality({'quality': 'final'}).items()), 'Selected quality differs'
    resources = manifest['scene']['render_resources']
    assert resources['cpu']['threads'] == 14 and resources['cpu']['threads_mode'] == 'FIXED'
    assert resources['cpu']['reserve_percent'] == 12.5
    assert resources['cycles_device']['selected'] == 'CUDA' and resources['cycles_device']['scene_device'] == 'GPU'
    assert resources['cycles_device']['include_cpu'] is False
    assert manifest['passes'] == row['passes']
    folders = {'object': 'Object', 'shadow': 'Shadow', 'light-alpha': 'Light A'}
    assert set(row['passes']) <= set(folders) and {'object', 'shadow'} <= set(row['passes'])
    images = []
    for native in row['passes']:
        folder = output/folders[native]
        assert {p.name for p in folder.glob('*.png')} == {f'{frame:04d}.png' for frame in range(1, 33)}
        for frame in range(1, 33):
            path = folder/f'{frame:04d}.png'
            image = inspect_png(path, quality['output_dimensions'])
            images.append({'path': str(path), 'sha256': digest(path), **image})
    return {'schema': 1, 'observed_utc': datetime.now(timezone.utc).isoformat(), 'passed': True,
            'asset': name, 'frames': 32, 'images': images, 'appearance_acceptance': False,
            'bindings': {str(path): digest(path) for path in (spec_path, prepared, prepared.with_suffix('.json'), process_path, manifest_path)},
            'scope': 'Completed native Blender render, selected source/projection/quality/resources and complete PNG inventory. Raw visibility, packing, native composition and user motion review remain separate.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('spec', 'output', 'prepared', 'process', 'receipt'):
        parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--asset', required=True)
    args = parser.parse_args()
    assert not args.receipt.exists(), 'Preserve existing validation evidence'
    result = validate(args.spec, args.asset, args.output, args.prepared, args.process)
    args.receipt.write_text(json.dumps(result, indent=2)+'\n', encoding='utf8')
    print(json.dumps({'passed': True, 'asset': args.asset, 'pass_images': len(result['images']), 'appearance_acceptance': False}))
