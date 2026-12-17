"""Check HUD/viewport stability in one assigned RV review; preserve its playhead."""
import argparse
import ast
from fractions import Fraction
from pathlib import Path
import time

from media_core import write_json
from media_review import load_review, save_review
from qualify_viewer import query
from rv_bridge import close_viewer, control, open_viewer
from tooling import locate_tools


GEOMETRY = """(lambda m: {
    'frame': m.c.frame(), 'playing': m.c.isPlaying(), 'fps': m.c.fps(),
    'widgets': [(w.metaObject().className(), w.width(), w.height()) for w in
                [m.WINDOW, m.HUD, m.HUD.parentWidget(), m.WINDOW.centralWidget()]],
    'source_dimensions': [(m.c.sourceMediaInfo(n)['width'], m.c.sourceMediaInfo(n)['height'])
                          for n in m.c.sourcesAtFrame(m.c.frame())]
})(__import__('esir_review'))"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True)
    parser.add_argument('--output-name', required=True)
    parser.add_argument('--reopen', action='store_true', help='Load the maintained extension after saving the session')
    parser.add_argument('--record-only', action='store_true', help='Retain the old defect without asserting stability')
    parser.add_argument('--playback-seconds', type=float, default=0)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    review = load_review({'review': args.review})
    output = Path(review['directory']) / args.output_name
    if output.parent.resolve() != Path(review['directory']).resolve() or output.suffix != '.json' or output.exists():
        raise ValueError('Use a fresh JSON basename inside the assigned review')
    tools = locate_tools()
    before = control(review, {'command': 'status'}, tools)
    control(review, {'command': 'save'}, tools)
    if args.reopen:
        close_viewer(review, tools)
        save_review(review)
        open_viewer(review, tools)
        save_review(review)
    rows = []
    result = {'review_id': review['review_id'], 'extension': review['viewer']['extension'],
              'before': before, 'rows': rows, 'appearance': 'unverified'}
    try:
        # Exercise changing digit lengths, capture/HOLD, cutoff, restart and loop end.
        frames = [1, 2, 3, 19, 20, 21, 199, 200, 312, 455, 456, 552, 658, 659, 694, 695]
        for frame in frames:
            if not before['start'] <= frame <= before['end']:
                continue
            control(review, {'command': 'seek', 'selection': {'timeline_frames': [frame]}}, tools)
            rows.append({'mode': 'paused', **ast.literal_eval(query(review, tools, GEOMETRY))})
        if args.playback_seconds:
            control(review, {'command': 'speed', 'value': 1}, tools)
            control(review, {'command': 'seek', 'selection': {'timeline_frames': [before['in_frame']]}}, tools)
            control(review, {'command': 'play'}, tools)
            deadline = time.monotonic() + args.playback_seconds
            while time.monotonic() < deadline:
                rows.append({'mode': 'playing', **ast.literal_eval(query(review, tools, GEOMETRY))})
                time.sleep(0.25)
        geometries = {tuple(tuple(w) for w in row['widgets']) for row in rows}
        result['distinct_geometries'] = [list(g) for g in sorted(geometries)]
        result['stable'] = len(geometries) == 1
        if not args.record_only:
            assert result['stable'], 'Review layout changed with frame content'
            for row in rows:
                assert list(row['source_dimensions']) == [tuple(s['dimensions']) for s in review['sources']], row
            if args.playback_seconds:
                live = [r for r in rows if r['mode'] == 'playing']
                assert len({r['frame'] for r in live}) > 1 and all(r['playing'] for r in live), 'Playback did not advance'
                result['loop_wrap_observed'] = any(b['frame'] < a['frame'] for a, b in zip(live, live[1:]))
                assert result['loop_wrap_observed'], 'Exercise at least one complete loop'
        result['status'] = 'recorded' if args.record_only else 'passed'
    finally:
        control(review, {'command': 'pause'}, tools)
        control(review, {'command': 'seek', 'selection': {'timeline_frames': [before['frame']]}}, tools)
        control(review, {'command': 'speed', 'value': before['fps'] / float(Fraction(review['sources'][0]['fps']))}, tools)
        control(review, {'command': 'save'}, tools)
        if args.resume or before['playing']:
            control(review, {'command': 'play'}, tools)
        save_review(review)
        write_json(output, result)
    print({'status': result['status'], 'stable': result['stable'], 'samples': len(rows), 'output': str(output)})


if __name__ == '__main__':
    main()
