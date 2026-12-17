"""Verify a successfully closed lance continuation before admitting the next job.

This establishes raw render custody only. Material, composed motion, native and
user acceptance remain separate. The failed original attempts stay failed.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path

from machinery_recovery import digest, inspect_png, validate_receipt

ROOT = Path(__file__).resolve().parents[4]


def validate(active_path):
    active = json.loads(active_path.read_text(encoding='utf-8-sig'))
    assert active['status'] == 'success' and active['task_open'] is False, 'Lance run is not successfully closed'
    assert active['cleanup_status'] == 'ready' and active['summary']['exit_code'] == 0
    registry_path = ROOT / '.factorio-qc/housekeeping' / (active['run_id'] + '.json')
    registry = json.loads(registry_path.read_text(encoding='utf-8-sig'))
    assert registry['status'] == 'success' and registry['task_open'] is False
    assert registry['engine_version'] == '2.1.24' and registry['cleanup_status'] == 'ready'
    assert all(digest(path) == expected for path, expected in active['bindings'].items()), 'Bound recovery input changed'
    role = Path(active['output']) / 'motion'
    journal_path = role / 'frame-journal.json'
    journal = json.loads(journal_path.read_text())
    contract = journal['contract']
    prior_path = Path(contract['receipt'])
    assert digest(prior_path) == contract['receipt_sha256']
    prior, base = validate_receipt(prior_path)
    assert sorted(map(int, journal['complete'])) == list(range(1, 129)), 'Incomplete motion inventory'
    assert sorted(map(int, journal['adopted'])) == prior['complete_motion_frames']
    assert journal['folders'] == ['Object', 'Shadow', 'Light A']
    manifest_path = role / 'factorio-preset-render-manifest.json'
    manifest = json.loads(manifest_path.read_text())
    assert manifest['frames'] == 128 and manifest['directions'] == 4 and manifest['animation_frames'] == 32
    assert manifest['preflight']['passed'] and manifest['preflight']['framing_checked_poses'] == 128
    assert manifest['geothermal_source_sha256'] == prior['prepared_sha256']
    assert manifest['geothermal_render_generator_sha256'] == prior['frozen_renderer_sha256']
    assert manifest['geothermal_asset_role'] == 'motion'
    assert Path(manifest['source']).resolve() == Path(prior['prepared']).resolve()
    assert manifest['ortho_scale'] == base['ortho_scale'] and not manifest['auto_ortho_scale']
    assert manifest['scene']['render_quality'] == base['scene']['render_quality']
    resources = manifest['scene']['render_resources']
    assert resources['cpu']['threads'] == 14 and resources['cpu']['reserve_percent'] == 12.5
    assert resources['cycles_device']['selected'] == 'CUDA' and resources['cycles_device']['scene_device'] == 'GPU'
    assert not resources['cycles_device']['include_cpu']
    recovery = manifest['geothermal_recovery']
    assert all(recovery[key] == value for key, value in contract.items())
    assert recovery['adopted_complete_frames'] == prior['complete_motion_frames']
    assert recovery['newly_rendered_frames_this_invocation'] == prior['missing_motion_frames']
    log_path = Path(active['evidence']) / 'render.log'
    log = log_path.read_text()
    dimensions = base['scene']['render_quality']['output_dimensions']
    checked = []
    for folder in journal['folders']:
        assert {p.stem for p in (role / folder).glob('*.png')} == {f'{frame:04d}' for frame in range(1, 129)}
        for frame in range(1, 129):
            path = role / folder / f'{frame:04d}.png'
            row = journal['complete'][str(frame)][folder]
            assert digest(path) == row['sha256'], 'Completed pass changed: ' + str(path)
            assert inspect_png(path, dimensions) == {key: row[key] for key in ('width', 'height', 'depth')}
            if frame in prior['complete_motion_frames']:
                assert row['sha256'] == prior['frames'][folder][str(frame)]['sha256']
                assert journal['adopted'][str(frame)]['sources'][folder] == prior['frames'][folder][str(frame)]
            else:
                assert "Saved: '" + str(path) + "'" in log
            checked.append({'path': str(path), 'sha256': row['sha256']})
    for frame in prior['missing_motion_frames']:
        assert "Saved: '" + str(role / f'Composite{frame:04d}.png') + "'" in log
        assert json.dumps({'recovered_frame': frame, 'remaining': 128-frame}) in log
    return {'schema': 1, 'observed_utc': datetime.now(timezone.utc).isoformat(),
            'run_id': active['run_id'], 'passed': True, 'frames': 128, 'pass_images': checked,
            'adopted_frames': prior['complete_motion_frames'], 'new_frames': prior['missing_motion_frames'],
            'bindings': {str(p): digest(p) for p in [active_path, registry_path, prior_path, journal_path, manifest_path, log_path]},
            'appearance_acceptance': False,
            'scope': 'Closed native Blender render, exact source/quality/camera, complete PNG/hash/log custody. Composition, material and continuous/native review remain pending.'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--active', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    assert not args.receipt.exists(), 'Retain an existing completion receipt'
    result = validate(args.active)
    args.receipt.write_text(json.dumps(result, indent=2) + '\n', encoding='utf8')
    print(json.dumps({key: result[key] for key in ('run_id', 'passed', 'frames', 'appearance_acceptance')}))
