"""Known region/offset comparison and retained foam review evidence."""
from pathlib import Path
import argparse
import uuid

from PIL import Image, ImageDraw

import media_review as app
from media_core import read_json, write_json
from test_media_review import fixture_frames
from tooling import ROOT, register, storage


def viewer_checks(review):
    app.execute({'action': 'open', 'review': review})
    manifest = app.load_review({'review': review})
    selection = {'samples': [48]} if manifest['sources'][0]['kind'] == 'native' else {'indices': [8]}
    selected = app.execute({'action': 'control', 'review': review, 'command': 'seek', 'selection': selection})
    expected_frame = selected['frame']
    rows = []
    for mode in ('side-by-side', 'wipe', 'overlay', 'difference', 'side-by-side'):
        response = app.execute({'action': 'control', 'review': review, 'command': 'comparison', 'value': mode})
        assert response['frame'] == expected_frame, response
        rows.append(response)
    width, height = app.load_review({'review': review})['sources'][0]['dimensions']
    crop = [200, 220, 620, 480] if width == 800 else [120, 70, 155, 92]
    response = app.execute({'action': 'control', 'review': review, 'command': 'crop', 'value': crop})
    assert response['frame'] == expected_frame, response
    rows.append(response)
    app.execute({'action': 'control', 'review': review, 'command': 'snapshot', 'name': 'qualified-crop-' + uuid.uuid4().hex[:8] + '.png'})
    app.execute({'action': 'close', 'review': review})
    reopened = app.execute({'action': 'open', 'review': review})
    assert reopened['frame'] == expected_frame and reopened['view']['crop'] == crop, reopened
    rows.append(reopened)
    response = app.execute({'action': 'control', 'review': review, 'command': 'crop', 'value': None})
    assert response['frame'] == expected_frame, response
    rows.append(response)
    rows.append(app.execute({'action': 'control', 'review': review, 'command': 'comparison', 'value': 'side-by-side'}))
    app.execute({'action': 'export', 'review': review})
    app.execute({'action': 'close', 'review': review})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--foam-derivative')
    parser.add_argument('--viewer', action='store_true')
    parser.add_argument('--review', help='Recheck display controls and crop persistence on an existing comparison')
    args = parser.parse_args()
    if args.review:
        rows = viewer_checks(args.review)
        path = Path(app.load_review({'review': args.review})['directory']) / 'display-qualification.json'
        write_json(path, {'status': 'passed', 'rows': rows,
                         'boundary': 'Scripted controls and saved crop; inspect exported viewer PNG for rendered appearance'})
        print(str(path))
        return
    if not args.foam_derivative:
        parser.error('--foam-derivative is required when creating comparison fixtures')
    output = ROOT / 'output/media-review/comparison-qualification' / uuid.uuid4().hex
    run = register(ROOT, output, 'protected-evidence', scenario='comparison-qualification')
    paths = fixture_frames(output)
    revised = output / 'revised'
    revised.mkdir()
    changes = []
    for i, path in enumerate(paths[3:15]):
        with Image.open(path) as image:
            ImageDraw.Draw(image).rectangle((130, 78, 149, 87), fill=(20, 20, 240))
            changed = revised / f'changed-{i:03d}.png'
            image.save(changed)
            changes.append(changed)
    for name, frames in (('original', paths), ('revised', changes)):
        write_json(output / (name + '.json'), {'fps': 30, 'frames': [{'path': str(p)} for p in frames]})
    known = app.execute({'action': 'prepare', 'name': 'Qualification: known region and three-frame offset',
                         'sources': [{'kind': 'sequence', 'path': str(output / (name + '.json'))} for name in ('original', 'revised')],
                         'offsets': ['1/10', '0']})['review']
    comparison = app.execute({'action': 'compare', 'review': known, 'times': ['0', '1/5', '11/30'], 'crop': [120, 70, 155, 92]})
    for row in read_json(comparison['comparison'])['rows']:
        assert row['statistics']['changed_bounds_in_view'] == [10, 8, 30, 18], row
        assert row['statistics']['changed_pixels_above_8'] == 200, row
        assert row['indices'][0] - row['indices'][1] == 3, row
    result = {'known_comparison': known, 'known_region': comparison, 'housekeeping_id': run['id']}
    write_json(output / 'qualification.json', result)
    if args.viewer:
        result['known_viewer'] = viewer_checks(known)
    foam = app.execute({'action': 'prepare', 'name': 'Foam originals versus H.264/YUV444 review derivative',
                        'sources': [{'kind': 'native', 'run': '7e07b5ef5fba41dd979e81639da8e127'},
                                    {'kind': 'video', 'path': str(Path(args.foam_derivative).resolve(strict=True))}], 'offsets': ['1', '1']})['review']
    result['foam_review'] = foam
    write_json(output / 'qualification.json', result)
    result['foam_inspection'] = app.execute({'action': 'inspect', 'review': foam, 'selection': {'samples': [28, 30, 32, 48, 72, 119, 120, 144, 167, 168, 180, 215, 216, 240, 263]},
                                            'crop': [200, 220, 620, 480], 'zoom': 2})
    result['foam_comparison'] = app.execute({'action': 'compare', 'review': foam, 'times': ['-1', '0', '3/5', '3', '5', '7', '9', '21/2'],
                                            'crop': [200, 220, 620, 480]})
    if args.viewer:
        result['foam_viewer'] = viewer_checks(foam)
    result['status'] = 'passed'
    write_json(output / 'qualification.json', result)
    storage(ROOT, 'complete', run_id=run['id'])
    storage(ROOT, 'close', run_id=run['id'])
    print(str(output / 'qualification.json'))


if __name__ == '__main__':
    main()
