"""Exercise the assigned real viewer and retain its responses. No other sessions."""
import argparse
from pathlib import Path
import traceback
import time

from media_core import read_json, run_process, write_json
from media_review import load_review, save_review
from rv_bridge import close_viewer, control, environment, is_running, open_viewer
from tooling import locate_tools


def query(review, tools, expression):
    output = run_process([tools['rvpush'], '-tag', review['viewer']['tag'], 'py-eval-return', expression],
                         env=environment(review), timeout=30).decode('utf-8', 'replace')
    return output.strip()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--review', required=True)
    parser.add_argument('--rebuild', action='store_true')
    parser.add_argument('--diagnose', action='store_true')
    args = parser.parse_args()
    review = load_review({'review': args.review})
    tools = locate_tools()
    directory = Path(review['directory'])
    if args.diagnose:
        original = review['sources'][0]['frames'][0].get('path')
        for expr in ["rv.commands.sequenceOfFile(" + repr(original) + ")",
                     "[(n,rv.commands.sourceMediaInfo(n)) for n in rv.commands.nodesOfType('RVFileSource')]",
                     "rv.extra_commands.sourceMetaInfoAtFrame(rv.commands.frame())"]:
            print(query(review, tools, expr))
        return
    if args.rebuild:
        if review.get('viewer') and is_running(review['viewer']['pid']):
            close_viewer(review, tools)
        review['viewer'] = None
        save_review(review)
        # Keep failed qualification sessions for diagnosis; never touch source media.
        for name in ('session.rv', 'viewer-state.json'):
            path = directory / name
            if path.exists():
                target = directory / (str(time.time_ns()) + '-superseded-' + name)
                for attempt in range(20):
                    try:
                        path.rename(target)
                        break
                    except PermissionError:
                        if attempt == 19:
                            raise
                        time.sleep(0.25)
    rows = []
    try:
        rows.append({'open': open_viewer(review, tools)})
        save_review(review)
        commands = [
            {'command': 'seek', 'selection': {'samples': [48]}},
            {'command': 'step', 'direction': 1}, {'command': 'sample', 'direction': 1},
            {'command': 'sample', 'direction': -1},
            *[{'command': 'zoom', 'value': value} for value in (1, 2, 4, 'fit')],
            *[{'command': 'speed', 'value': value} for value in (0.25, 0.5, 1, 2, 1)],
            {'command': 'pan', 'value': [0.0, 0.0]},
            *[{'command': 'bookmark', 'phase': phase} for phase in ('startup', 'sustained', 'starvation-tail', 'restart', 'final-tail')],
            {'command': 'loop', 'selection': {'interval': ['0', '139/12']}},
            {'command': 'seek', 'selection': {'samples': [263]}},
            {'command': 'seek', 'selection': {'samples': [48]}},
            {'command': 'save'}]
        for command in commands:
            response = control(review, command, tools)
            rows.append({'command': command, 'response': response})
            if command == {'command': 'seek', 'selection': {'samples': [48]}}:
                assert response['frame'] == 97, response
                assert response['sources'][0]['tick'] == 12529, response
                assert any(Path(p).name == 'purge-playback-048.png' for p in response['evaluated_media']), response
        rows.append({'media_info': query(review, tools, "[(n,rv.commands.sourceMediaInfo(n)) for n in rv.commands.nodesOfType('RVFileSource')]")})
        save_review(review)
        close_viewer(review, tools)
        save_review(review)
        reopened = open_viewer(review, tools)
        assert reopened['frame'] == 97 and reopened['end'] == 695 and reopened['fps'] == 60, reopened
        assert any(Path(p).name == 'purge-playback-048.png' for p in reopened['evaluated_media']), reopened
        rows.append({'reopened': reopened})
        save_review(review)
        write_json(directory / 'viewer-qualification.json', {'status': 'scripted-controls-passed', 'rows': rows,
                   'visual_playback': 'unverified', 'ordinary_annotations': 'unverified'})
        print(str(directory / 'viewer-qualification.json'))
    except Exception:
        write_json(directory / 'viewer-qualification.json', {'status': 'failed', 'rows': rows, 'error': traceback.format_exc()})
        save_review(review)
        raise


if __name__ == '__main__':
    main()
