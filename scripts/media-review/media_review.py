"""Shared ESIR media review commands. All outputs are local; no native jobs run."""
import argparse
from contextlib import contextmanager
from datetime import datetime, timezone
from fractions import Fraction
import json
import os
from pathlib import Path
import sys
import uuid

from PIL import Image

from media_core import (comparison_alignment, extract_frames, identity, load_source, make_panels,
                        pixel_change, read_json, select_frames, validate_crop, verify_source, write_json)
from tooling import HERE, ROOT, bootstrap, doctor, locate_tools, register, storage

ACTIONS = ('doctor', 'prepare', 'open', 'control', 'inspect', 'compare', 'record', 'export', 'close')


def now():
    return datetime.now(timezone.utc).isoformat()


def fresh_output(root, requested=None):
    path = Path(requested).resolve() if requested else Path(root) / 'output/media-review/reviews' / uuid.uuid4().hex
    if not path.is_relative_to((Path(root) / 'output').resolve()) or path.exists():
        raise ValueError('Use a fresh output directory inside repository output/')
    return path


def prepare(request, root, tools):
    specs = request.get('sources', [])
    if not 1 <= len(specs) <= 2:
        raise ValueError('Prepare one source, or two sources for comparison')
    sources = [load_source(spec, root, tools) for spec in specs]
    alignment = comparison_alignment(*sources, request.get('offsets')) if len(sources) == 2 else None
    output = fresh_output(root, request.get('output'))
    engine = sources[0].get('native', {}).get('engine_version', 'media-tools')
    run = register(root, output, 'protected-evidence', engine=engine, scenario='review-evidence')
    review = {'schema_version': 1, 'review_id': uuid.uuid4().hex, 'created_at': now(), 'updated_at': now(),
              'name': request.get('name', 'ESIR media review'), 'directory': str(output), 'repo': str(root),
              'sources': sources, 'alignment': alignment, 'toolchain': tools['records'],
              'evidence_run': run['id'], 'cache_run': None, 'viewer': None, 'inspections': [],
              'view': {'speed': 1, 'zoom': 'fit', 'comparison': 'side-by-side' if alignment else 'single'},
              'statuses': {'integrity': 'verified', 'native_capture': [s.get('native', {}).get('capture_result', 'unknown') for s in sources],
                           'appearance': 'unverified', 'continuous_motion': 'unverified'},
              'playback_observations': []}
    write_json(output / 'request.json', request)
    write_json(output / 'review.json', review)
    write_json(output / 'findings.json', {'schema_version': 1, 'review_id': review['review_id'], 'findings': []})
    return review


def load_review(request):
    path = Path(request['review']).resolve(strict=True)
    if path.is_dir():
        path /= 'review.json'
    review = read_json(path)
    if review.get('schema_version') != 1 or path.parent != Path(review['directory']).resolve():
        raise ValueError('Unsupported or relocated review manifest; prepare a new review against the intended sources')
    for source in review['sources']:
        verify_source(source)
    return review


@contextmanager
def review_lock(review):
    path = Path(review['directory']) / '.busy'
    try:
        descriptor = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        raise ValueError('Review has an active or interrupted command; inspect .busy before recovery') from None
    try:
        os.write(descriptor, str(os.getpid()).encode())
        os.close(descriptor)
        yield
    finally:
        path.unlink(missing_ok=True)


def save_review(review):
    review['updated_at'] = now()
    write_json(Path(review['directory']) / 'review.json', review)


def cache_for(review):
    if not review.get('cache_run'):
        path = Path(review['repo']) / 'output/media-review/cache' / uuid.uuid4().hex
        run = register(review['repo'], path, 'scratch', retained=[Path(review['directory']) / 'review.json'], scenario='decoded-frames')
        review['cache_run'] = run['id']
        review['cache_path'] = str(path)
        save_review(review)
    return Path(review['cache_path'])


def inspect(review, request, tools):
    source_index = request.get('source', 0)
    if type(source_index) is not int or not 0 <= source_index < len(review['sources']):
        raise ValueError('Invalid source index')
    source = review['sources'][source_index]
    selection = request.get('selection')
    if selection is None:
        # Scan diagnostics in bounded batches without retaining every frame as final evidence.
        ranked, previous, previous_index = [], None, None
        cache = cache_for(review) / str(source_index)
        for start in range(0, len(source['frames']), 64):
            indices = list(range(start, min(start + 64, len(source['frames']))))
            paths = extract_frames(source, indices, cache, tools.get('ffmpeg'))
            for i in indices:
                with Image.open(paths[i]) as image:
                    current = image.convert('RGB').crop(validate_crop(request.get('crop'), source['dimensions']))
                if previous is not None:
                    change, _ = pixel_change(previous, current)
                    ranked.append((change['mean_absolute_rgb_0_255'], i))
                previous, previous_index = current, i
        centers = [i for _, i in sorted(ranked, reverse=True)[:4]] or [0]
        selection = {'indices': centers, 'neighbors': 2}
    indices = select_frames(source, selection)
    paths = extract_frames(source, indices, cache_for(review) / str(source_index), tools.get('ffmpeg'))
    output = Path(review['directory']) / ('inspection-' + uuid.uuid4().hex[:12])
    output.mkdir()
    record = make_panels(source, indices, paths, output, request.get('crop'), request.get('zoom', 1))
    record.update(schema_version=1, review_id=review['review_id'], source=source_index, selection=selection,
                  toolchain=tools['records'], input_identities=source['identities'], inspected_at=now())
    write_json(output / 'inspection.json', record)
    review['inspections'].append({'path': str(output / 'inspection.json'), 'source': source_index, 'indices': indices})
    save_review(review)
    return {'inspection': str(output / 'inspection.json'), 'panels': [r['path'] for r in record['panels']], 'indices': indices}


def compare(review, request, tools):
    if len(review['sources']) != 2:
        raise ValueError('Comparison requires a review prepared with two sources')
    a, b = review['sources']
    alignment = comparison_alignment(a, b, request['offsets']) if 'offsets' in request else review['alignment']
    crop = request.get('crop')
    if a['dimensions'] != b['dimensions']:
        raise ValueError('Numerical comparison requires matching original dimensions; use viewer layout for different sizes')
    validate_crop(crop, a['dimensions'])
    lo, hi = map(Fraction, alignment['overlap'])
    times = request.get('times', [str(lo + (hi - lo) * Fraction(i, 8)) for i in range(8)])
    pairs = []
    for value in times:
        t = Fraction(str(value))
        if not lo <= t < hi:
            raise ValueError('Comparison timestamp is outside matched coverage')
        pairs.append([select_frames(s, {'times': [str(t + Fraction(offset))]})[0] for s, offset in zip((a, b), alignment['offsets'])])
    if not pairs:
        raise ValueError('Comparison needs at least one timestamp')
    decoded = [extract_frames(source, [pair[i] for pair in pairs], cache_for(review) / str(i), tools.get('ffmpeg'))
               for i, source in enumerate((a, b))]
    output = Path(review['directory']) / ('comparison-' + uuid.uuid4().hex[:12])
    output.mkdir()
    rows = []
    for ordinal, (value, pair) in enumerate(zip(times, pairs)):
        t = Fraction(str(value))
        images = []
        for source_index, (source, index) in enumerate(zip((a, b), pair)):
            with Image.open(decoded[source_index][index]) as image:
                images.append(image.convert('RGB').crop(validate_crop(crop, source['dimensions'])))
        stats, delta = pixel_change(*images)
        panel = Image.new('RGB', (images[0].width * 3, images[0].height))
        for x, image in enumerate([*images, delta]):
            panel.paste(image, (x * image.width, 0))
        path = output / f'comparison-{ordinal:03d}.png'
        panel.save(path)
        rows.append({'aligned_time': str(t), 'indices': pair, 'source_times': [s['frames'][i]['time'] for s, i in zip((a, b), pair)],
                     'statistics': stats, 'image': identity(path)})
    record = {'schema_version': 1, 'review_id': review['review_id'], 'alignment': alignment, 'crop': crop,
              'rows': rows, 'appearance': 'unverified', 'continuous_motion': 'unverified', 'toolchain': tools['records']}
    write_json(output / 'comparison.json', record)
    review['inspections'].append({'path': str(output / 'comparison.json'), 'kind': 'comparison'})
    save_review(review)
    return {'comparison': str(output / 'comparison.json'), 'images': [r['image']['path'] for r in rows]}


def record_finding(review, request):
    finding = dict(request['finding'])
    if not all(isinstance(finding.get(k), str) and finding[k].strip() for k in ('category', 'observation', 'reviewer')):
        raise ValueError('Finding needs category, observation, and reviewer')
    if finding.get('status', 'open') not in ('open', 'resolved'):
        raise ValueError('Finding status must be open or resolved')
    source_index = finding.get('source', 0)
    if type(source_index) is not int or not 0 <= source_index < len(review['sources']):
        raise ValueError('Invalid source index')
    source = review['sources'][source_index]
    indices = select_frames(source, finding['selection'])
    if 'region' in finding:
        validate_crop(finding['region'], source['dimensions'])
    finding.update(id=finding.get('id', uuid.uuid4().hex), status=finding.get('status', 'open'),
                   source=source_index, indices=indices, frames=[source['frames'][i] for i in indices], updated_at=now())
    path = Path(review['directory']) / 'findings.json'
    data = read_json(path)
    data['findings'] = [row for row in data['findings'] if row['id'] != finding['id']] + [finding]
    if request.get('playback_observation'):
        observation = dict(request['playback_observation'])
        if observation.get('actually_viewed') is not True or not observation.get('reviewer') or not observation.get('observation'):
            raise ValueError('Playback observation needs actually_viewed=true, reviewer, and concrete observation')
        select_frames(source, {'interval': observation['interval']})
        if observation.get('speed') not in (0.25, 0.5, 1, 2):
            raise ValueError('Playback observation needs a supported speed')
        observation.update(recorded_at=now(), source=source_index)
        review['playback_observations'].append(observation)
        review['statuses']['continuous_motion'] = 'observations-recorded; see exact coverage'
    write_json(path, data)
    review['statuses']['appearance'] = 'observations-recorded; see findings and coverage'
    save_review(review)
    return {'finding': finding, 'findings_path': str(path)}


def export_report(review):
    findings = read_json(Path(review['directory']) / 'findings.json')
    lines = [f"# {review['name']}", '', f"Review: `{review['review_id']}`", '',
             'Native capture results, inspected appearance, and motion observations are separate evidence.', '',
             '## Sources', '']
    for i, source in enumerate(review['sources']):
        lines.append(f"- Source {i}: {source['kind']}; {len(source['frames'])} captures/decoded frames; "
                     f"duration {source['timeline']['duration']} seconds; viewer timing {source['timeline']['timing']}.")
        original = source['identities'][0]
        lines.append(f"  Input: `{original['path']}`; SHA-256 `{original['sha256']}`; dimensions {source['dimensions']}.")
        if source.get('native'):
            lines.append(f"  Native receipt: run `{source['native']['run_id']}`, engine {source['native']['engine_version']}, "
                         f"result {source['native']['capture_result']}; original PNG identities retained in review.json.")
    if review.get('alignment'):
        lines += ['', '## Comparison alignment', '', 'Aligned time = source time minus offset.', '',
                  '```json', json.dumps(review['alignment'], indent=2), '```']
    lines += ['', '## Saved display', '', '```json', json.dumps(review['view'], indent=2), '```',
              '', 'Tool executables, inspection dependencies and source identities are recorded in review.json; '
              'each selected inspection/comparison records its toolchain and crop coordinates.']
    lines += ['', '## Findings', '']
    for row in findings['findings']:
        lines.append(f"- **{row['status']} / {row['category']}** — {row['observation']} "
                     f"(reviewer: {row['reviewer']}; source {row['source']}; indices {row['indices']})")
        lines.append('  Coverage: ' + '; '.join(f"index {f['index']}, sample {f.get('sample', 'unknown')}, "
                     f"tick {f.get('tick', 'unknown')}, time {f['time']} s" for f in row['frames']) + '.')
        if row.get('region'):
            lines.append(f"  Original-pixel region [left, top, right, bottom): {row['region']}.")
    if not findings['findings']:
        lines.append('No findings recorded. This does not imply acceptance.')
    lines += ['', '## Playback observations', '', json.dumps(review['playback_observations'], ensure_ascii=False, indent=2),
              '', '## Inspection evidence', '']
    lines += [f"- [{Path(row['path']).parent.name}]({Path(row['path']).relative_to(review['directory']).as_posix()})" for row in review['inspections']]
    lines += ['', '## Evidence boundary', '', json.dumps(review['statuses'], indent=2), '',
              'No new Factorio or Blender run is implied. Uncaptured intervals are unsampled.', '']
    path = Path(review['directory']) / 'report.md'
    path.write_text('\n'.join(lines), encoding='utf-8')
    return {'report': str(path), 'manifest': str(Path(review['directory']) / 'review.json'),
            'findings': str(Path(review['directory']) / 'findings.json'),
            'session': str(Path(review['directory']) / 'session.rv') if (Path(review['directory']) / 'session.rv').exists() else None}


def plan(request, root):
    action = request.get('action', 'prepare')
    if action not in ACTIONS:
        raise ValueError('Unknown action')
    sources = request.get('sources', [])
    indexed = []
    if request.get('review'):
        review = load_review(request)
        indexed = review['sources']
        sources = [s['spec'] for s in review['sources']]
    estimates = []
    if indexed:
        for source in indexed:
            width, height = source['dimensions']
            estimates.append({'dimensions': [width, height], 'frames': len(source['frames']),
                              'decoded_rgb_bytes_before_compression': width * height * 3 * len(source['frames']),
                              'one_full_resolution_rgb_frame_bytes': width * height * 3})
    else:
        for source in sources:
            path = Path(source['path']) if source.get('path') else None
            size = path.stat().st_size if path and path.is_file() else None
            estimates.append({'input_bytes': size, 'decoded_rgb_bytes_before_compression': None,
                              'reason': 'Dimensions/frame count are resolved by prepare; no decoder launched in plan mode'})
    return {'schema_version': 1, 'plan_only': True, 'action': action, 'inputs': sources,
            'commands': ['python -B scripts/media-review/media_review.py --request <request.json>',
                         'ffprobe for video indexing; ffmpeg for selected decoded frames',
                         'rvpush -tag esir-<review-id> for explicitly addressed viewer commands'],
            'storage': {'reserve_bytes': 10 * 1024 ** 3, 'sources': estimates, 'estimate': 'Decoded RGB frame: width * height * 3 bytes before PNG compression; selected evidence retained',
                        'cache': 'Registered separately from protected review records'},
            'outputs': ['review.json', 'findings.json', 'session.rv when opened', 'inspection/comparison PNG and JSON', 'report.md'],
            'launches': action == 'open', 'writes': False}


def execute(request, root=ROOT, plan_only=False):
    root = Path(root).resolve()
    if request.get('schema_version', 1) != 1:
        raise ValueError('Unsupported request schema')
    if plan_only:
        return plan(request, root)
    action = request.get('action', 'prepare')
    if action not in ACTIONS:
        raise ValueError('Unknown action: ' + action)
    if action == 'doctor':
        return doctor(root)
    tools = locate_tools(root)
    if action == 'prepare':
        review = prepare(request, root, tools)
        return {'review': str(Path(review['directory']) / 'review.json'), 'review_id': review['review_id'],
                'timelines': [s['timeline'] | {'input_indices': '<retained in manifest>'} for s in review['sources']]}
    review = load_review(request)
    with review_lock(review):
        if action == 'inspect':
            return inspect(review, request, tools)
        if action == 'compare':
            return compare(review, request, tools)
        if action == 'record':
            return record_finding(review, request)
        if action == 'export':
            if review.get('viewer'):
                from rv_bridge import control
                control(review, {'command': 'save'}, tools)
            return export_report(review)
        if action in ('open', 'control'):
            from rv_bridge import open_viewer, control
            if action == 'open' and (request.get('decoded_frames') or any(s.get('variable_rate') for s in review['sources'])):
                import copy
                viewer_sources = copy.deepcopy(review['sources'])
                for i, source in enumerate(viewer_sources):
                    if source['kind'] == 'video' and (request.get('decoded_frames') or source.get('variable_rate')):
                        paths = extract_frames(source, list(range(len(source['frames']))), cache_for(review) / str(i), tools.get('ffmpeg'))
                        for index, frame in enumerate(source['frames']):
                            frame['path'] = str(paths[index])
                        source['kind'] = 'sequence'
                        source['viewer_derivative'] = 'Decoded presentation frames; original MP4 and PTS remain authoritative'
                review['viewer_sources'] = viewer_sources
                save_review(review)
            result = open_viewer(review, tools) if action == 'open' else control(review, request, tools)
            save_review(review)
            return result
        if action == 'close':
            if review.get('viewer'):
                from rv_bridge import close_viewer
                close_viewer(review, tools)
            export_report(review)
            if review.get('cache_run'):
                storage(root, 'complete', run_id=review['cache_run'])
                storage(root, 'close', run_id=review['cache_run'])
                review['cache_run'] = None
            save_review(review)
            # Protected records remain available; closing only ends the task owner.
            if not review.get('evidence_closed'):
                storage(root, 'complete', run_id=review['evidence_run'])
                storage(root, 'close', run_id=review['evidence_run'])
                review['evidence_closed'] = True
                save_review(review)
            return {'closed': True, **export_report(review)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', nargs='?', choices=(*ACTIONS, 'bootstrap'))
    parser.add_argument('--request', type=Path)
    parser.add_argument('--repo', type=Path, default=ROOT)
    parser.add_argument('--review')
    parser.add_argument('--plan-only', action='store_true')
    parser.add_argument('--tool', choices=('ffmpeg', 'openrv'))
    parser.add_argument('--archive', type=Path)
    args = parser.parse_args()
    try:
        if args.action == 'bootstrap':
            if not args.tool:
                parser.error('bootstrap requires --tool')
            result = {'plan_only': True, 'tool': args.tool} if args.plan_only else bootstrap(args.tool, args.archive, args.repo)
        else:
            request = read_json(args.request) if args.request else {'action': args.action or 'doctor'}
            if args.action:
                request['action'] = args.action
            if args.review:
                request['review'] = args.review
            result = execute(request, args.repo, args.plan_only)
        print(json.dumps(result, ensure_ascii=False))
    except Exception as error:
        print(json.dumps({'overall_status': 'failed', 'error': str(error), 'type': type(error).__name__}, ensure_ascii=False))
        return 1
    return 0


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
