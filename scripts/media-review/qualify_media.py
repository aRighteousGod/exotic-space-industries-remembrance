"""Retain reproducible MP4 fixtures and exercise real RV comparisons and persistence."""
import argparse
from pathlib import Path
import subprocess
import shutil
import time
import uuid

from PIL import Image

import media_review as app
from media_core import identity, load_source, read_json, run_process, write_json
from qualify_viewer import query
from rv_bridge import control
from test_media_review import encode_fixture, fixture_frames
from tooling import ROOT, locate_tools, register, storage


def verify_vfr_guard(review_path, tools):
    review = app.load_review({'review': str(review_path)})
    if not any(s.get('variable_rate') for s in review['sources']):
        raise ValueError('The playback guard check requires a variable timestamp input')
    # Exercise the application's ordinary play API too, bypassing the ESIR command.
    query(review, tools, '(rv.commands.play(), rv.commands.isPlaying())')
    time.sleep(0.3)
    response = app.execute({'action': 'control', 'review': str(review_path), 'command': 'status'})
    assert response['playing'] is False, response
    write_json(Path(review['directory']) / 'vfr-guard-qualification.json', {
        'status': 'passed', 'ordinary_play_api_stopped': True, 'response': response,
        'boundary': 'Exact source-frame inspection; continuous VFR timing remains unverified'})
    return response


def verify_unicode_path(output, clip):
    folder = output / 'Windows spaces 日本語'
    folder.mkdir(exist_ok=True)
    target = folder / 'numbered clip 日本語.mp4'
    if not target.exists():
        shutil.copyfile(clip, target)
    if identity(target)['sha256'] != identity(clip)['sha256']:
        raise ValueError('Existing Unicode fixture differs; preserve it for investigation')
    prepared = app.execute({'action': 'prepare', 'name': 'Windows spaces and Unicode path qualification',
                            'sources': [{'kind': 'video', 'path': str(target)}]})
    review_path = prepared['review']
    responses = []
    try:
        app.execute({'action': 'open', 'review': review_path})
        for index in (0, 17):
            response = app.execute({'action': 'control', 'review': review_path,
                                    'command': 'seek', 'selection': {'indices': [index]}})
            assert response['evaluated_source_frame'] == index + 1, response
            assert Path(response['evaluated_media'][0]) == target, response
            responses.append(response)
        app.execute({'action': 'close', 'review': review_path})
        reopened = app.execute({'action': 'open', 'review': review_path})
        assert reopened['evaluated_source_frame'] == 18, reopened
        responses.append(reopened)
    finally:
        app.execute({'action': 'close', 'review': review_path})
    return {'status': 'passed', 'review': review_path, 'responses': responses}


def native_derivative(source, path, tools):
    width, height = source['dimensions']
    command = [tools['ffmpeg'], '-nostdin', '-hide_banner', '-loglevel', 'error', '-f', 'rawvideo', '-pixel_format', 'rgb24',
               '-video_size', f'{width}x{height}', '-framerate', '60', '-i', 'pipe:0', '-c:v', 'libx264', '-crf', '0',
               '-pix_fmt', 'yuv444p', '-threads', '2', str(path)]
    with path.with_suffix('.encoder.log').open('wb') as log:
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stderr=log)
        try:
            previous, raw = None, None
            for index in source['timeline']['input_indices']:
                if previous != index:
                    with Image.open(source['frames'][index]['path']) as image:
                        raw = image.convert('RGB').tobytes()
                    previous = index
                process.stdin.write(raw)
            process.stdin.close()
            if process.wait(timeout=180):
                raise RuntimeError('Native H.264/YUV444 derivative encoding failed')
        finally:
            if process.poll() is None:
                process.terminate()
    write_json(path.with_suffix('.mapping.json'), {'source': source['spec'], 'identities': source['identities'],
               'derivative': identity(path), 'fps': 60, 'mapping': source['timeline']['input_indices'],
               'terminal_hold_ticks': 2, 'role': 'Review derivative; original PNGs remain authoritative', 'encoder': tools['records']['ffmpeg']})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--viewer', action='store_true')
    parser.add_argument('--foam', action='store_true')
    parser.add_argument('--resume', type=Path)
    parser.add_argument('--vfr-review', type=Path, help='Recheck the playback guard on an existing VFR review')
    args = parser.parse_args()
    tools = locate_tools()
    if args.vfr_review:
        app.execute({'action': 'open', 'review': str(args.vfr_review)})
        try:
            verify_vfr_guard(args.vfr_review, tools)
        finally:
            app.execute({'action': 'close', 'review': str(args.vfr_review)})
        print(str(args.vfr_review.parent / 'vfr-guard-qualification.json'))
        return
    if args.resume:
        output = args.resume.resolve(strict=True)
        if not output.is_relative_to(ROOT / 'output/media-review/qualification'):
            raise ValueError('Resume only a managed media qualification directory')
        result = read_json(output / 'qualification.json')
        run = {'id': result['housekeeping_id']}
        clips = [output / name for name in ('constant.mp4', 'fractional.mp4', 'variable.mp4')]
        if (output / 'foam-h264-yuv444.mp4').exists():
            clips.append(output / 'foam-h264-yuv444.mp4')
    else:
        output = ROOT / 'output/media-review/qualification' / uuid.uuid4().hex
        run = register(ROOT, output, 'protected-evidence', scenario='media-qualification')
        fixture_frames(output)
        clips = [encode_fixture(output, tools, variable, fractional) for variable, fractional in ((False, False), (False, True), (True, False))]
        result = {'schema_version': 1, 'output': str(output), 'housekeeping_id': run['id'], 'clips': [], 'reviews': []}
        write_json(output / 'qualification.json', result)
    if args.foam and not args.resume:
        native = load_source({'kind': 'native', 'run': '7e07b5ef5fba41dd979e81639da8e127'}, ROOT, tools)
        derivative = output / 'foam-h264-yuv444.mp4'
        native_derivative(native, derivative, tools)
        clips.append(derivative)
    for clip in clips:
        previous = next((r for r in result['reviews'] if app.load_review({'review': r['review']})['sources'][0]['path'] == str(clip)), None)
        if previous and previous.get('status') == 'passed':
            continue
        source = load_source({'kind': 'video', 'path': str(clip)}, ROOT, tools)
        result['clips'].append({'path': str(clip), 'identity': identity(clip), 'frames': len(source['frames']),
                               'variable_rate': source['variable_rate'], 'codec': source['codec'], 'pixel_format': source['pixel_format']})
        if not args.viewer:
            continue
        if previous:
            review_path = previous['review']
            from rv_bridge import is_running
            existing = app.load_review({'review': review_path})
            if existing.get('viewer') and not is_running(existing['viewer']['pid']):
                existing['viewer'] = None
                app.save_review(existing)
            app.execute({'action': 'close', 'review': review_path})
            record = previous
            record['commands'] = []
        else:
            prepared = app.execute({'action': 'prepare', 'name': 'Tool qualification: ' + clip.stem,
                                    'sources': [{'kind': 'video', 'path': str(clip)}]})
            review_path = prepared['review']
            record = {'review': review_path, 'commands': []}
            result['reviews'].append(record)
        write_json(output / 'qualification.json', result)
        app.execute({'action': 'open', 'review': review_path})
        for index in [0, len(source['frames']) - 1, 1, len(source['frames']) // 2, 0]:
            response = app.execute({'action': 'control', 'review': review_path, 'command': 'seek', 'selection': {'indices': [index]}})
            assert response['sources'][0]['index'] == index
            if source['variable_rate']:
                assert Path(response['evaluated_media'][0]).name == f'frame-{index:08d}.png'
            else:
                assert response['evaluated_source_frame'] == index + 1, response
            record['commands'].append(response)
        if not source['variable_rate']:
            app.execute({'action': 'control', 'review': review_path, 'command': 'play'})
            samples = []
            for delay in (0.11, 0.17, 0.19):
                time.sleep(delay)
                samples.append(app.execute({'action': 'control', 'review': review_path, 'command': 'status'}))
            record['playback_sample'] = app.execute({'action': 'control', 'review': review_path, 'command': 'pause'})
            record['playback_samples'] = samples
            assert any(s['frame'] != 1 for s in samples), samples
        else:
            try:
                app.execute({'action': 'control', 'review': review_path, 'command': 'play'})
                raise AssertionError('VFR unqualified playback must not be normalized silently')
            except RuntimeError as error:
                assert 'Variable timestamp' in str(error)
            record['ordinary_play_guard'] = verify_vfr_guard(review_path, tools)
            record['continuous_timing'] = 'unverified; playback disabled, exact decoded frames available'
        app.execute({'action': 'control', 'review': review_path, 'command': 'annotate', 'text': 'ESIR tool qualification marker'})
        app.execute({'action': 'control', 'review': review_path, 'command': 'snapshot', 'name': 'qualification-view-' + uuid.uuid4().hex[:8] + '.png'})
        app.execute({'action': 'close', 'review': review_path})
        app.execute({'action': 'open', 'review': review_path})
        review = app.load_review({'review': review_path})
        annotations = query(review, tools, "[(p,rv.commands.getStringProperty(p)) for n in rv.commands.nodesOfType('RVPaint') for p in rv.commands.properties(n) if p.endswith('.text')]")
        assert 'ESIR tool qualification marker' in annotations, annotations
        record['annotation_roundtrip'] = annotations
        app.execute({'action': 'close', 'review': review_path})
        record['status'] = 'passed'
        write_json(output / 'qualification.json', result)
    if args.viewer and not result.get('windows_unicode_path'):
        result['windows_unicode_path'] = verify_unicode_path(output, clips[0])
    result['status'] = 'passed'
    result['boundary'] = 'Scripted viewer and decoder qualification; continuous-motion appearance unverified'
    write_json(output / 'qualification.json', result)
    registry = storage(ROOT, 'status', run_id=run['id'])
    if registry['status'] == 'running':
        storage(ROOT, 'complete', run_id=run['id'])
    elif registry['status'] != 'success':
        raise ValueError('Qualification registry needs investigation: ' + registry['status'])
    storage(ROOT, 'close', run_id=run['id'])
    print(str(output / 'qualification.json'))


if __name__ == '__main__':
    main()
