"""Media identities, exact presentation-time indexing, and headless inspection.

Source bytes and timestamps are authoritative. Viewer frames are a derived map.
No diagnostic in this module is an appearance or continuous-motion verdict.
"""
from bisect import bisect_right
from fractions import Fraction
import json
import hashlib
import runpy
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageDraw



def read_json(path):
    return json.loads(Path(path).read_text(encoding='utf-8-sig'))


def write_json(path, value):
    path = Path(path)
    pending = path.with_suffix(path.suffix + '.partial')
    pending.write_text(json.dumps(value, indent=2, ensure_ascii=False) + '\n', encoding='utf-8')
    pending.replace(path)


def run_process(command, **kwargs):
    result = subprocess.run([str(x) for x in command], capture_output=True, **kwargs)
    if result.returncode:
        error = result.stderr.decode('utf-8', 'replace') if isinstance(result.stderr, bytes) else result.stderr
        raise RuntimeError(f'{Path(command[0]).name} exited {result.returncode}: {error[-3000:]}')
    return result.stdout


def identity(path):
    path = Path(path).resolve(strict=True)
    return {'path': str(path), 'sha256': sha256(path), 'bytes': path.stat().st_size}


def verify_source(source):
    for item in source['identities']:
        path = Path(item['path'])
        if not path.is_file() or path.stat().st_size != item['bytes'] or sha256(path) != item['sha256']:
            raise ValueError('Source identity changed or is missing: ' + str(path))


def timeline(source):
    frames = source['frames']
    fps = Fraction(source['fps'])
    if source['kind'] in ('native', 'sequence'):
        mapped = []
        for row in frames:
            count = Fraction(row['duration']) * fps
            if count.denominator != 1 or count <= 0:
                raise ValueError('Image hold must be a positive integer number of frames at the declared timeline FPS')
            mapped.extend([row['index']] * int(count))
    else:
        mapped = list(range(len(frames)))
    return {'fps': str(fps), 'input_indices': mapped, 'first_frame': 1,
            'last_frame': len(mapped), 'duration': str(sum((Fraction(f['duration']) for f in frames), Fraction(0))),
            'timing': 'unverified-variable-rate-viewer' if source.get('variable_rate') else 'source-timing',
            'interpolation': False}


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(block)
    return digest.hexdigest()


def load_source(spec, root, tools):
    kind = spec.get('kind', 'video')
    if kind == 'native':
        # Explicit historical captures use the archived receipt format.
        adapter = runpy.run_path(str(Path(__file__).resolve().parents[2] / 'holding/geothermal/scripts/media-review/geothermal.py'))
        load_native, first_impact_tick = adapter['load_native'], adapter['first_impact_tick']
        archive, folder, receipt, result, records, hashes = load_native(root, spec['run'], spec.get('capture_kind', 'foam-playback'))
        ticks = [r['tick'] for r in records]
        frames = []
        identities = [identity(archive)]
        dimensions = None
        for index, row in enumerate(records):
            path = folder / Path(row['path']).name
            with Image.open(path) as image:
                if dimensions is None:
                    dimensions = list(image.size)
                if list(image.size) != dimensions:
                    raise ValueError('Capture dimensions changed within the sequence')
            identities.append({'path': str(path.resolve()), 'sha256': hashes[path.name], 'bytes': path.stat().st_size})
            frames.append({'index': index, 'sample': row.get('sample'), 'tick': row['tick'],
                           'time': str(Fraction(row['tick'] - ticks[0], 60)),
                           'duration': str(Fraction((ticks[index + 1] - row['tick']) if index + 1 < len(ticks) else 2, 60)),
                           'path': str(path.resolve()), 'sha256': hashes[path.name], 'observation': row})
        source = {'kind': kind, 'spec': spec, 'identities': identities, 'dimensions': dimensions,
                  'fps': '60', 'frames': frames, 'variable_rate': False,
                  'native': {'run_id': receipt['run_id'], 'engine_version': receipt['engine_version'],
                             'input_hash': receipt['input_hash'], 'catalogue_sha256': result.get('catalogue_sha256'),
                             'first_impact_tick': first_impact_tick(receipt, spec.get('capture_kind', 'foam-playback')),
                             'capture_result': 'passed', 'terminal_hold_ticks': 2},
                  'color': {'interpretation': 'sRGB screenshot; original PNG pixels authoritative'}}
    elif kind == 'sequence':
        manifest_path = Path(spec['path']).resolve(strict=True)
        manifest = read_json(manifest_path)
        fps = Fraction(str(manifest['fps']))
        if fps <= 0:
            raise ValueError('Sequence FPS must be positive')
        frames, identities, dimensions, current = [], [identity(manifest_path)], None, Fraction(0)
        for index, entry in enumerate(manifest['frames']):
            path = (manifest_path.parent / entry['path']).resolve(strict=True)
            duration = Fraction(str(entry.get('duration', 1 / fps)))
            if duration <= 0:
                raise ValueError('Frame duration must be positive')
            item = identity(path)
            if 'sha256' in entry and entry['sha256'] != item['sha256']:
                raise ValueError('Sequence frame hash mismatch')
            with Image.open(path) as image:
                if dimensions is None:
                    dimensions = list(image.size)
                if list(image.size) != dimensions:
                    raise ValueError('Sequence dimensions must agree')
            identities.append(item)
            frames.append({'index': index, 'path': str(path), 'sha256': item['sha256'],
                           'time': str(current), 'duration': str(duration), 'sample': entry.get('sample')})
            current += duration
        source = {'kind': kind, 'spec': spec, 'identities': identities, 'dimensions': dimensions,
                  'fps': str(fps), 'frames': frames, 'variable_rate': False,
                  'variable_capture_intervals': any(Fraction(f['duration']) != 1 / fps for f in frames)}
    elif kind == 'video':
        path = Path(spec['path']).resolve(strict=True)
        ffprobe = tools.get('ffprobe')
        if not ffprobe:
            raise ValueError('Pinned FFprobe is unavailable; run bootstrap and doctor')
        probe = json.loads(run_process([ffprobe, '-v', 'error', '-show_format', '-show_streams', '-show_frames',
                                        '-of', 'json', path], timeout=300))
        streams = [s for s in probe['streams'] if s['codec_type'] == 'video' and not s.get('disposition', {}).get('attached_pic')]
        if len(streams) != 1:
            raise ValueError('Choose media with exactly one video stream')
        stream = streams[0]
        time_base = Fraction(stream['time_base'])
        decoded = [r for r in probe.get('frames', []) if r.get('media_type') == 'video' and r['stream_index'] == stream['index']]
        if not decoded:
            raise ValueError('Video contains no decodable frames')
        pts = [int(r['best_effort_timestamp']) for r in decoded]
        if any(b <= a for a, b in zip(pts, pts[1:])):
            raise ValueError('Decoded presentation timestamps must be strictly increasing')
        fps = Fraction(stream.get('avg_frame_rate', '0/1'))
        if fps <= 0:
            fps = 1 / ((pts[1] - pts[0]) * time_base) if len(pts) > 1 else Fraction(1)
        frames = []
        for index, row in enumerate(decoded):
            if index + 1 < len(pts):
                duration = (pts[index + 1] - pts[index]) * time_base
            else:
                duration_ticks = int(row.get('duration', row.get('pkt_duration', 0)))
                duration = duration_ticks * time_base if duration_ticks > 0 else 1 / fps
            frames.append({'index': index, 'pts': pts[index], 'time_base': str(time_base),
                           'time': str((pts[index] - pts[0]) * time_base), 'duration': str(duration),
                           'key_frame': bool(row.get('key_frame')), 'picture_type': row.get('pict_type')})
        variable = len({f['duration'] for f in frames[:-1]}) > 1
        source = {'kind': kind, 'spec': spec, 'path': str(path), 'identities': [identity(path)],
                  'dimensions': [stream['width'], stream['height']], 'fps': str(fps), 'frames': frames,
                  'variable_rate': variable, 'stream_index': stream['index'], 'start_pts': pts[0],
                  'codec': stream.get('codec_name'), 'pixel_format': stream.get('pix_fmt'),
                  'color': {k: stream.get(k) for k in ('color_range', 'color_space', 'color_transfer', 'color_primaries')},
                  'side_data': stream.get('side_data_list', []), 'tags': stream.get('tags', {}),
                  'audio_streams': [s for s in probe['streams'] if s['codec_type'] == 'audio'],
                  'orientation': 'Raw stored pixels; automatic rotation disabled for evidence extraction'}
    else:
        raise ValueError('Source kind must be native, sequence, or video')
    if not source['frames']:
        raise ValueError('Empty sequence')
    source['timeline'] = timeline(source)
    return source


def select_frames(source, selection):
    """Exactly one selector. Times select the captured interval containing time."""
    keys = [k for k in ('indices', 'samples', 'ticks', 'times', 'timeline_frames', 'interval') if k in selection]
    if len(keys) != 1:
        raise ValueError('Use exactly one frame selector: indices, samples, ticks, times, timeline_frames, interval')
    key = keys[0]
    frames = source['frames']
    values = selection[key]
    if not isinstance(values, list) or not values:
        raise ValueError('Frame selector must be a nonempty array')
    selected = []
    times = [Fraction(f['time']) for f in frames]
    end = times[-1] + Fraction(frames[-1]['duration'])
    if key == 'interval':
        if len(values) != 2 or not 0 <= Fraction(str(values[0])) < Fraction(str(values[1])) <= end:
            raise ValueError('Interval must be an increasing half-open range inside source duration')
        lo, hi = map(lambda v: Fraction(str(v)), values)
        selected = [f['index'] for f in frames if Fraction(f['time']) < hi and Fraction(f['time']) + Fraction(f['duration']) > lo]
    else:
        for value in values:
            if key == 'times':
                time = Fraction(str(value))
                if not 0 <= time < end:
                    raise ValueError('Time is outside source coverage')
                index = bisect_right(times, time) - 1
            elif key == 'timeline_frames':
                if type(value) is not int or not 1 <= value <= len(source['timeline']['input_indices']):
                    raise ValueError('Timeline frame is outside coverage')
                index = source['timeline']['input_indices'][value - 1]
            elif key == 'indices':
                index = value
            else:
                field = 'sample' if key == 'samples' else 'tick'
                matches = [f['index'] for f in frames if f.get(field) is not None and f[field] == value]
                if type(value) is not int or len(matches) != 1:
                    raise ValueError('Requested sample/tick is unavailable or ambiguous')
                index = matches[0]
            if type(index) is not int or not 0 <= index < len(frames):
                raise ValueError('Requested frame is outside source coverage')
            selected.append(index)
    neighbors = selection.get('neighbors', 0)
    if type(neighbors) is not int or not 0 <= neighbors <= 8:
        raise ValueError('neighbors must be 0 through 8')
    return sorted({i for n in selected for i in range(max(0, n - neighbors), min(len(frames), n + neighbors + 1))})


def validate_crop(crop, dimensions):
    if crop is None:
        return [0, 0, *dimensions]
    if (not isinstance(crop, list) or len(crop) != 4 or any(type(v) is not int for v in crop)
            or not 0 <= crop[0] < crop[2] <= dimensions[0] or not 0 <= crop[1] < crop[3] <= dimensions[1]):
        raise ValueError('Crop must be integer left/top/right/bottom inside source pixels (right/bottom exclusive)')
    return crop


def extract_frames(source, indices, cache, ffmpeg):
    if any(type(i) is not int or not 0 <= i < len(source['frames']) for i in indices):
        raise ValueError('Invalid decoded frame index')
    indices = sorted(set(indices))
    if source['kind'] != 'video':
        return {i: Path(source['frames'][i]['path']) for i in indices}
    cache = Path(cache)
    cache.mkdir(parents=True, exist_ok=True)
    paths = {i: cache / f'frame-{i:08d}.png' for i in indices}
    receipt_path = cache / 'decoded.json'
    receipt = read_json(receipt_path) if receipt_path.exists() else {'source': source['identities'], 'frames': {}}
    if receipt['source'] != source['identities']:
        raise ValueError('Decoded cache belongs to a different source')
    missing = []
    for i, path in paths.items():
        if path.is_file():
            if str(i) not in receipt['frames'] or identity(path) != receipt['frames'][str(i)]:
                raise ValueError('Decoded cache changed; close this review to retire its cache before retrying')
        else:
            missing.append(i)
    # Decode in presentation order. Timestamp seeking alone is not a frame identity.
    for start in range(0, len(missing), 128):
        group = missing[start:start + 128]
        expression = '+'.join(f'eq(n\\,{i})' for i in group)
        pending = cache / 'extract-%08d.png'
        run_process([ffmpeg, '-nostdin', '-hide_banner', '-loglevel', 'error', '-noautorotate', '-i', source['path'],
                     '-map', f"0:{source['stream_index']}", '-vf', 'select=' + expression,
                     '-fps_mode', 'passthrough', '-frames:v', str(len(group)), '-start_number', '0',
                     '-threads', '2', pending], timeout=300)
        for ordinal, index in enumerate(group):
            temporary = cache / f'extract-{ordinal:08d}.png'
            if not temporary.is_file():
                raise ValueError('Decoder did not produce the selected frame')
            temporary.replace(paths[index])
            receipt['frames'][str(index)] = identity(paths[index])
        write_json(receipt_path, receipt)
    return paths


def pixel_change(left, right):
    a, b = np.asarray(left.convert('RGB'), dtype=np.int16), np.asarray(right.convert('RGB'), dtype=np.int16)
    if a.shape != b.shape:
        raise ValueError('Numerical comparison requires matching dimensions and crop coordinates')
    difference = np.abs(a - b)
    ys, xs = np.nonzero(np.any(difference > 8, axis=2))
    return {'mean_absolute_rgb_0_255': float(difference.mean()), 'changed_pixels_above_8': int(len(xs)),
            'changed_bounds_in_view': [int(xs.min()), int(ys.min()), int(xs.max() + 1), int(ys.max() + 1)] if len(xs) else None,
            'identical_pixels': bool(np.array_equal(a, b))}, Image.fromarray(difference.astype(np.uint8))


def make_panels(source, indices, paths, output, crop=None, zoom=1):
    crop = validate_crop(crop, source['dimensions'])
    if zoom not in (1, 2, 4):
        raise ValueError('Display zoom must be 1, 2, or 4')
    output = Path(output)
    width, height = (crop[2] - crop[0]) * zoom, (crop[3] - crop[1]) * zoom
    if width * height * 4 > 100_000_000:
        raise ValueError('Panel exceeds 100 million pixels; select a smaller crop or zoom')
    panels, records, previous, previous_index = [], [], None, None
    for start in range(0, len(indices), 4):
        group = indices[start:start + 4]
        panel = Image.new('RGB', (width * 2, (height + 48) * 2), (30, 36, 40))
        draw = ImageDraw.Draw(panel)
        for cell, index in enumerate(group):
            row = source['frames'][index]
            with Image.open(paths[index]) as image:
                view = image.convert('RGB').crop(crop)
                full_path = output / f'source-{index:08d}.png'
                image.save(full_path)
            crop_path = output / f'crop-{index:08d}.png'
            view.save(crop_path)
            delta = None
            if previous is not None:
                delta, _ = pixel_change(previous, view)
                delta.update(previous_index=previous_index, elapsed_seconds=str(Fraction(row['time']) - Fraction(source['frames'][previous_index]['time'])))
            x, y = cell % 2 * width, cell // 2 * (height + 48)
            panel.paste(view.resize((width, height), Image.Resampling.NEAREST), (x, y + 48))
            draw.text((x + 6, y + 5), f"Index {index} | sample {row.get('sample')} | tick {row.get('tick')}", fill='white')
            draw.text((x + 6, y + 24), f"t={float(Fraction(row['time'])):.6f}s | {row.get('observation', {}).get('phase', '')}", fill='white')
            records.append({'frame': row, 'full_scene': identity(full_path), 'crop': identity(crop_path), 'change': delta})
            previous, previous_index = view, index
        path = output / f'panel-{start // 4 + 1:03d}.png'
        panel.save(path)
        panels.append(identity(path))
    return {'frames': records, 'panels': panels, 'crop': crop, 'zoom': zoom,
            'appearance': 'unverified', 'continuous_motion': 'unverified',
            'limitations': ['Changes locate review intervals; they do not classify defects.',
                            'Uncaptured intervals remain unsampled; held frames are not new observations.']}


def comparison_alignment(left, right, offsets=None):
    def impact(source):
        if source.get('native', {}).get('first_impact_tick') is not None:
            return source['native']['first_impact_tick']
        values = [f.get('observation', {}).get('first_impact_tick') for f in source['frames']]
        return next((v for v in values if v is not None), None)
    if offsets is None:
        a, b = impact(left), impact(right)
        if a is None or b is None:
            raise ValueError('Specify two time offsets when both sources do not have first-impact metadata')
        offsets = [str(Fraction(a - left['frames'][0]['tick'], 60)), str(Fraction(b - right['frames'][0]['tick'], 60))]
        method = 'native-first-impact'
    else:
        if len(offsets) != 2:
            raise ValueError('Comparison needs two offsets in seconds')
        offsets = [str(Fraction(str(v))) for v in offsets]
        method = 'explicit-time-offsets'
    starts = [-Fraction(v) for v in offsets]
    ends = [Fraction(s['timeline']['duration']) - Fraction(v) for s, v in zip((left, right), offsets)]
    lo, hi = max(starts), min(ends)
    if hi <= lo:
        raise ValueError('Aligned sources have no overlapping coverage')
    return {'method': method, 'offsets': offsets, 'overlap': [str(lo), str(hi)],
            'source_coverage': [[str(a), str(b)] for a, b in zip(starts, ends)],
            'unmatched_coverage': 'Outside overlap belongs to one source only; no synthesized frames'}
