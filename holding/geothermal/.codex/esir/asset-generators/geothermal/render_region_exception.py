"""Exact-pixel exception for the user-accepted r3 placeholder lance shadows.

This never changes pixels or turns the original failed border check into a pass.
Other assets, render roles, passes and frame/crop edges retain their normal guards.
"""
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
KIND = 'thermal-lance-r3-placeholder-shadow'


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def require(condition, message):
    if not condition:
        raise ValueError(message)


def region_margins(bounds, dimensions, region):
    edges = (region[0]*dimensions[0], (1-region[3])*dimensions[1],
             region[2]*dimensions[0], (1-region[1])*dimensions[1])
    return (bounds[0]-edges[0], bounds[1]-edges[1], edges[2]-bounds[2], edges[3]-bounds[3])


class LanceShadowException:
    def __init__(self, reference, manifest_path, manifest):
        self.bindings = {}

        def bound(row):
            path = (ROOT/row['path']).resolve()
            require(path.is_file() and digest(path) == row['sha256'], 'Placeholder exception evidence changed')
            self.bindings[str(path)] = row['sha256']
            return path, json.loads(path.read_text(encoding='utf-8-sig'))

        path, record = bound(reference)
        require(record['schema'] == 1 and record['kind'] == KIND, 'Unknown placeholder exception')
        require(manifest['asset_name'] == record['asset_name'] == 'thermal-lance-rig'
                and manifest['geothermal_asset_role'] == record['asset_role'] == 'motion'
                and manifest['frames'] == 128 and manifest['directions'] == 4
                and manifest['animation_frames'] == 32, 'Placeholder exception is for another asset or role')
        require(record['render_manifest_sha256'] == digest(manifest_path), 'Placeholder exception is for another render')
        require(record['pass'] == 'Shadow' and record['edges'] == ['right'], 'Placeholder exception exceeds the accepted shadow edge')
        decision_path, decision = bound(record['decision'])
        completion_path, completion = bound(record['completion'])
        _, diagnostic = bound(record['diagnostic'])
        require(decision['decision'] == 'defer-further-renders'
                and decision['lance']['status'] == 'accepted-as-placeholder'
                and (ROOT/decision['lance']['retained_render']).resolve() == completion_path,
                'Missing user acceptance of this completed placeholder')
        require(completion['passed'] is True and completion['frames'] == 128,
                'Placeholder exception requires completed raw render custody')
        raw_root = Path(manifest_path).resolve().parent
        complete_bindings = {str(Path(p).resolve()): value for p, value in completion['bindings'].items()}
        require(complete_bindings.get(str(Path(manifest_path).resolve())) == record['render_manifest_sha256'],
                'Completion belongs to another render manifest')
        self.image_hashes = {}
        for row in completion['pass_images']:
            source = Path(row['path']).resolve()
            require(source.is_relative_to(raw_root), 'Completion image escapes the accepted raw render')
            key = source.relative_to(raw_root).as_posix()
            require(key not in self.image_hashes, 'Duplicate completed image')
            self.image_hashes[key] = row['sha256']
        expected = {f'{folder}/{number:04d}.png' for folder in ('Object', 'Shadow', 'Light A') for number in range(1, 129)}
        require(set(self.image_hashes) == expected, 'Placeholder exception requires all 384 completed images')
        require(Path(diagnostic['source']).resolve() == raw_root
                and diagnostic['render_region'] == manifest.get('geothermal_render_region'),
                'Border diagnostic belongs to another render region')
        for folder in ('Object', 'Light A'):
            row = diagnostic['passes'][folder]
            require(row['frames'] == 128 and row['failure_count'] == 0 and not row['failures'],
                    'Placeholder exception does not cover body or glow clipping')
        shadow = diagnostic['passes']['Shadow']
        self.failures = {row['frame']: row for row in shadow['failures']}
        require(shadow['frames'] == shadow['failure_count'] == len(shadow['failures']) == 128
                and set(self.failures) == set(range(1, 129)), 'Incomplete shadow diagnostic')
        for row in self.failures.values():
            require(row['depth'] == 16 and len(row['margins']) == 4
                    and [i for i, value in enumerate(row['margins']) if value < 2] == [2],
                    'Diagnostic includes an unaccepted edge or precision')
        self.checked = set()
        self.accepted = set()
        self.receipt = {'path': str(path), 'sha256': digest(path), 'kind': KIND,
                        'acceptance': 'user-accepted-placeholder', 'render_region_guard_passed': False,
                        'pass': 'Shadow', 'edges': ['right'], 'frames': 128,
                        'decision': {'path': str(decision_path), 'sha256': digest(decision_path)}}

    def check_source(self, folder, number, path):
        key = f'{folder}/{number:04d}.png'
        require(key in self.image_hashes and digest(path) == self.image_hashes[key],
                'Accepted placeholder raw pixels changed')
        self.checked.add(key)

    def accept(self, folder, number, bounds, margins):
        require(folder == 'Shadow' and number in self.failures,
                'Motion clips its render region outside the accepted shadow exception')
        row = self.failures[number]
        require(list(bounds) == row['bounds'] and all(math.isclose(a, b, rel_tol=0, abs_tol=1e-9)
                for a, b in zip(margins, row['margins'])), 'Shadow border differs from accepted diagnostic')
        self.accepted.add(number)

    def finish(self):
        require(self.checked == set(self.image_hashes) and self.accepted == set(self.failures),
                'Placeholder exception was not fully replayed')


def load_exception(reference, manifest_path, manifest):
    return LanceShadowException(reference, manifest_path, manifest) if reference else None


def validate_bounds(bounds, dimensions, manifest, folder, number, path, exception=None):
    if exception:
        exception.check_source(folder, number, path)
    if not bounds:
        return
    require(min(bounds[0], bounds[1], dimensions[0]-bounds[2], dimensions[1]-bounds[3]) >= 2,
            'Source frame clips at an edge')
    region = manifest.get('geothermal_render_region')
    if region:
        margins = region_margins(bounds, dimensions, region)
        if min(margins) < 2:
            require(exception is not None, 'Motion clips its render region')
            exception.accept(folder, number, bounds, margins)
