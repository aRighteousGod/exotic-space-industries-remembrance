"""Adversarial export checks; synthetic PNGs only, no Blender or shipping writes."""
import copy
import json
from pathlib import Path
import struct
import shutil
import subprocess
import sys
import unittest
import uuid

import numpy as np

from machinery_export import ROOT, PASSES, digest, merge_catalogue, registration, validate_role
from png_frames import pack_frames, read_frame, write_frame
from render_region_exception import KIND, load_exception, region_margins, validate_bounds

HERE = Path(__file__).resolve().parent
CATALOGUE = ROOT/'exotic-space-industries-remembrance/prototypes/geothermal-motion-assets.lua'


class ExportChecks(unittest.TestCase):
    def setUp(self):
        parent = ROOT/'output/meshy/geothermal/mex'
        parent.mkdir(parents=True, exist_ok=True)
        self.root = parent/uuid.uuid4().hex[:12]
        self.root.mkdir()
        self.addCleanup(self.cleanup_fixture)
        self.asset = {'name': 'export-fixture', 'mode': 'native-full', 'kind': 'assembling-machine'}
        self.source = self.root/'prepared.blend'
        self.source.write_bytes(b'Synthetic source identity; never loaded by Blender')

    def cleanup_fixture(self):
        parent = (ROOT/'output/meshy/geothermal/mex').resolve()
        if self.root.resolve().parent != parent or self.root.is_symlink() or self.root.is_junction():
            raise ValueError('Fixture cleanup escaped its owned directory')
        shutil.rmtree(self.root)

    def fixture(self, role='base'):
        count, columns, rows = (1, 1, 1) if role == 'base' else (32, 8, 4)
        raw, packed = self.root/(role+'-raw'), self.root/(role+'-packed')
        raw.mkdir();packed.mkdir()
        self.asset[role], self.asset[role+'_raw'] = str(packed), str(raw)
        manifest = {'kind': 'factorio_preset_render', 'asset_name': self.asset['name'],
            'geothermal_asset_role': role, 'dry_run': False, 'preflight_only': False,
            'directions': 4, 'animation_frames': count, 'frames': 4*count,
            'preflight': {'passed': True, 'framing': {'framing_risk': False}, 'framing_checked_poses': 4*count},
            'normalization': {'enabled': False}, 'auto_ortho_scale': False, 'auto_prep': {'enabled': False},
            'rotation_denominator': 4, 'factorio_direction_count': 4, 'back_equals_front': False,
            'rolling_stock_sloped': False, 'rolling_stock_ramp_yaw_pairs': False, 'unit_directions': None,
            'source': str(self.source), 'geothermal_source_sha256': digest(self.source),
            'geothermal_render_generator_sha256': 'a'*64, 'quality': 'ultra',
            'scene': {'render_quality': {'profile': 'ultra', 'output_dimensions': [10, 10], 'samples': 4096}},
            'initial_angle': 0, 'ortho_scale': 5, 'tile_size': 64, 'resolved_lighting': {'sun': 1.15},
            'resolved_material_lift': {'enabled': False}, 'preset_blend': 'factorioRenderingPreset_v4.blend',
            'passes': ['object', 'shadow']}
        manifest_path = raw/'factorio-preset-render-manifest.json'
        manifest_path.write_text(json.dumps(manifest))
        crop = {'source_manifest_sha256': digest(manifest_path), 'asset_role': role, 'split_directions': True,
            'directions': 4, 'animation_frames': count, 'frames': count*4, 'alpha_placeholder': False,
            'columns': columns, 'rows': rows, 'source_dimensions': [10, 10], 'crop': [1, 1, 9, 9],
            'frame_width': 8, 'frame_height': 8, 'scale': 16, 'shift': [0, 0],
            'passes': {}, 'visibility': {}, 'inputs': []}
        metadata = [(b'gAMA', struct.pack('>I', 45455)), (b'sRGB', b'\0')]
        for folder in ('Object', 'Shadow'):
            paths = []
            for frame in range(1, count*4+1):
                data = np.zeros((10, 10, 8), dtype=np.uint8)
                data[3:7, 3:7] = [80, frame, 90, 31, 100, 33, 255, 255]
                path = raw/folder/f'{frame:04d}.png'
                write_frame(path, data, 16, metadata);paths.append(path)
                crop['inputs'].append({'path': str(path.relative_to(raw)), 'sha256': digest(path)})
            crop['visibility'][folder] = {f'{frame:04d}': {'state': 'visible'} for frame in range(1, count*4+1)}
            crop['passes'][folder] = []
            for index in range(4):
                path = packed/f'direction-{index}/.Sheets'/PASSES[folder][1]
                pack_frames(paths[index*count:(index+1)*count], path, columns, rows, crop=crop['crop'])
                crop['passes'][folder].append({'path': str(path), 'sha256': digest(path)})
        self.save_crop(packed, crop)
        return raw, packed, manifest, crop

    def save_crop(self, packed, crop):
        (packed/'crop-manifest.json').write_text(json.dumps(crop))

    def mutate_sheet(self, crop, change):
        entry = crop['passes']['Object'][0]
        path = Path(entry['path'])
        data, depth, metadata = read_frame(path)
        data, depth, metadata = change(data, depth, metadata)
        write_frame(path, data, depth, metadata)
        entry['sha256'] = digest(path)

    def test_valid_original_precision(self):
        self.fixture()
        _, _, witness = validate_role(self.asset, 'base')
        self.assertEqual(witness['raw_channel_comparisons'], 8)

    def accepted_lance(self):
        """Tiny original-precision pixels with the actual exception's 128-pose shape."""
        self.asset.update(name='thermal-lance-rig', mode='worker')
        raw, packed, manifest, crop = self.fixture('motion')
        manifest['passes'].append('light-alpha')
        manifest['geothermal_render_region'] = [0, 0, .75, 1]
        manifest_path = raw/'factorio-preset-render-manifest.json'
        manifest_path.write_text(json.dumps(manifest))
        crop['source_manifest_sha256'] = digest(manifest_path)
        crop['inputs'] = []
        for folder in PASSES:
            paths = []
            for number in range(1, 129):
                source = raw/('Object' if folder == 'Light A' else folder)/f'{number:04d}.png'
                data, depth, metadata = read_frame(source)
                if folder != 'Shadow':
                    pixel = data[3, 3].copy();data[:] = 0;data[3:5, 3:5] = pixel
                path = raw/folder/f'{number:04d}.png'
                write_frame(path, data, depth, metadata);paths.append(path)
                crop['inputs'].append({'path': path.relative_to(raw).as_posix(), 'sha256': digest(path)})
            crop['visibility'][folder] = {f'{n:04d}': {'state': 'visible'} for n in range(1, 129)}
            crop['passes'][folder] = []
            for index in range(4):
                path = packed/f'direction-{index}/.Sheets'/PASSES[folder][1]
                pack_frames(paths[index*32:(index+1)*32], path, 8, 4, crop=crop['crop'])
                crop['passes'][folder].append({'path': str(path), 'sha256': digest(path)})
        completion = self.root/'completion.json'
        completion.write_text(json.dumps({'passed': True, 'frames': 128,
            'bindings': {str(manifest_path): digest(manifest_path)},
            'pass_images': [{'path': str(raw/row['path']), 'sha256': row['sha256']} for row in crop['inputs']]}))
        decision = self.root/'decision.json'
        decision.write_text(json.dumps({'decision': 'defer-further-renders',
            'lance': {'status': 'accepted-as-placeholder', 'retained_render': str(completion)}}))
        diagnostic = self.root/'diagnostic.json'
        diagnostic.write_text(json.dumps({'source': str(raw), 'render_region': manifest['geothermal_render_region'],
            'passes': {**{k: {'frames': 128, 'failure_count': 0, 'failures': []} for k in ('Object', 'Light A')},
                'Shadow': {'frames': 128, 'failure_count': 128, 'failures': [
                    {'frame': n, 'bounds': [3, 3, 7, 7], 'margins': [3, 3, .5, 3], 'depth': 16} for n in range(1, 129)]}}}))
        record = {'schema': 1, 'kind': KIND, 'asset_name': 'thermal-lance-rig', 'asset_role': 'motion',
            'render_manifest_sha256': digest(manifest_path), 'pass': 'Shadow', 'edges': ['right'],
            **{key: {'path': str(path), 'sha256': digest(path)} for key, path in
               [('completion', completion), ('decision', decision), ('diagnostic', diagnostic)]}}
        path = self.root/'exception.json';path.write_text(json.dumps(record))
        reference = {'path': str(path), 'sha256': digest(path)}
        crop['render_region_exception'] = load_exception(reference, manifest_path, manifest).receipt
        self.save_crop(packed, crop)
        return raw, packed, manifest, crop, path

    def test_render_region_is_rechecked_without_exception(self):
        raw, packed, manifest, crop = self.fixture()
        manifest['geothermal_render_region'] = [0, 0, .75, 1]
        path = raw/'factorio-preset-render-manifest.json';path.write_text(json.dumps(manifest))
        crop['source_manifest_sha256'] = digest(path);self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'clips its render region'):
            validate_role(self.asset, 'base')

    def test_accepted_exception_requires_original_completed_pixels(self):
        raw, packed, _, crop, _ = self.accepted_lance()
        _, _, witness = validate_role(self.asset, 'motion')
        self.assertEqual(witness['raw_channel_comparisons'], 384)
        self.assertFalse(witness['accepted_placeholder_exception']['render_region_guard_passed'])
        path = raw/'Shadow/0001.png'
        data, depth, metadata = read_frame(path);data[3, 3, 1] ^= 1;write_frame(path, data, depth, metadata)
        next(row for row in crop['inputs'] if row['path'] == 'Shadow/0001.png')['sha256'] = digest(path)
        self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'Accepted placeholder raw pixels changed'):
            validate_role(self.asset, 'motion')

    def test_missing_or_modified_exception_is_rejected(self):
        _, packed, _, crop, path = self.accepted_lance()
        reference = crop.pop('render_region_exception');self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'clips its render region'):
            validate_role(self.asset, 'motion')
        crop['render_region_exception'] = reference;self.save_crop(packed, crop)
        path.write_text(path.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'evidence changed'):
            validate_role(self.asset, 'motion')

    def test_exception_cannot_expand_its_pass_or_asset(self):
        raw, _, manifest, _, path = self.accepted_lance()
        record = json.loads(path.read_text());record['pass'] = 'Object';path.write_text(json.dumps(record))
        with self.assertRaisesRegex(ValueError, 'exceeds the accepted shadow edge'):
            load_exception({'path': str(path), 'sha256': digest(path)}, raw/'factorio-preset-render-manifest.json', manifest)
        record['pass'] = 'Shadow';path.write_text(json.dumps(record));manifest['asset_name'] = 'another-machine'
        with self.assertRaisesRegex(ValueError, 'another asset or role'):
            load_exception({'path': str(path), 'sha256': digest(path)}, raw/'factorio-preset-render-manifest.json', manifest)

    def test_exception_retains_source_edge_and_other_pass_guards(self):
        raw, _, manifest, crop, _ = self.accepted_lance()
        exception = load_exception(crop['render_region_exception'], raw/'factorio-preset-render-manifest.json', manifest)
        with self.assertRaisesRegex(ValueError, 'Source frame clips'):
            validate_bounds((3, 3, 9, 7), (10, 10), manifest, 'Shadow', 1, raw/'Shadow/0001.png', exception)
        with self.assertRaisesRegex(ValueError, 'outside the accepted shadow exception'):
            validate_bounds((3, 3, 7, 7), (10, 10), manifest, 'Object', 1, raw/'Object/0001.png', exception)
        with self.assertRaisesRegex(ValueError, 'not fully replayed'):
            exception.finish()

    def test_exception_keeps_all_evidence_bindings_live(self):
        _, _, _, crop, path = self.accepted_lance()
        record = json.loads(path.read_text());decision = Path(record['decision']['path'])
        decision.write_text(decision.read_text()+' ')
        with self.assertRaisesRegex(ValueError, 'evidence changed'):
            validate_role(self.asset, 'motion')

    def test_packer_replays_exact_exception(self):
        raw, _, _, crop, path = self.accepted_lance()
        visible = self.root/'visibility.json'
        visible.write_text(json.dumps({'render_manifest_sha256': crop['source_manifest_sha256'], 'passes': crop['visibility']}))
        target = self.root/'repacked'
        command = [sys.executable, '-B', str(HERE/'pack-render.py'), '--source', str(raw), '--output', str(target),
                   '--split-directions', '--visibility', str(visible)]
        refused = subprocess.run(command, capture_output=True, text=True)
        self.assertNotEqual(refused.returncode, 0);self.assertFalse(target.exists())
        accepted = subprocess.run(command+['--render-region-exception', str(path)], capture_output=True, text=True)
        self.assertEqual(accepted.returncode, 0, accepted.stderr)
        self.asset['motion'] = str(target)
        _, _, witness = validate_role(self.asset, 'motion')
        self.assertEqual(witness['raw_channel_comparisons'], 384)

    def test_exception_reaches_export_and_native_candidate(self):
        self.accepted_lance();self.fixture('base')
        declaration = self.root/'declaration.json';declaration.write_text(json.dumps({'machines': [self.asset]}))
        target = self.root/'export'
        result = subprocess.run([sys.executable, '-B', str(HERE/'integrate-machinery-motion.py'),
            '--declaration', str(declaration), '--output-dir', str(target)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        sys.path.insert(0, str(ROOT/'scripts/qc/geothermal-presentation'))
        import machinery_candidate
        candidate = machinery_candidate.load(target)
        self.assertEqual(len(candidate['placeholder_exceptions']), 1)
        self.assertEqual(candidate['placeholder_exceptions'][0]['kind'], KIND)

    def test_low_byte_change_rejected(self):
        _, packed, _, crop = self.fixture()
        def change(data, depth, metadata):
            data[0, 0, 1] ^= 1
            return data, depth, metadata
        self.mutate_sheet(crop, change);self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'channel bytes'):
            validate_role(self.asset, 'base')

    def test_depth_reduction_rejected(self):
        _, packed, _, crop = self.fixture()
        self.mutate_sheet(crop, lambda data, depth, meta: (data[:, :, ::2].copy(), 8, meta))
        self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'depth or color'):
            validate_role(self.asset, 'base')

    def test_color_metadata_loss_rejected(self):
        _, packed, _, crop = self.fixture()
        self.mutate_sheet(crop, lambda data, depth, meta: (data, depth, []))
        self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'depth or color'):
            validate_role(self.asset, 'base')

    def test_crop_registration_rejected(self):
        _, packed, _, crop = self.fixture()
        crop['shift'][0] = .01;self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'source origin'):
            validate_role(self.asset, 'base')

    def test_raw_input_change_rejected(self):
        raw, _, _, _ = self.fixture()
        (raw/'Object/0001.png').write_bytes((raw/'Object/0002.png').read_bytes())
        with self.assertRaisesRegex(ValueError, 'Raw frame changed'):
            validate_role(self.asset, 'base')

    def test_missing_input_rejected(self):
        _, packed, _, crop = self.fixture()
        crop['inputs'].pop();self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'input inventory'):
            validate_role(self.asset, 'base')

    def test_duplicate_input_rejected(self):
        _, packed, _, crop = self.fixture()
        crop['inputs'][-1] = crop['inputs'][0];self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'input inventory'):
            validate_role(self.asset, 'base')

    def test_direction_reordering_rejected(self):
        _, packed, _, crop = self.fixture()
        crop['passes']['Object'][0], crop['passes']['Object'][1] = crop['passes']['Object'][1], crop['passes']['Object'][0]
        self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'direction or pass'):
            validate_role(self.asset, 'base')

    def test_animation_reordering_rejected(self):
        _, packed, _, crop = self.fixture('motion')
        def change(data, depth, meta):
            first = data[:8, :8].copy()
            data[:8, :8] = data[:8, 8:16];data[:8, 8:16] = first
            return data, depth, meta
        self.mutate_sheet(crop, change);self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'channel bytes'):
            validate_role(self.asset, 'motion')

    def test_native_layout_rejected(self):
        _, packed, _, crop = self.fixture()
        crop['columns'] = 8;self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'native line_length'):
            validate_role(self.asset, 'base')

    def test_source_drift_rejected(self):
        self.fixture();self.source.write_bytes(b'Changed source')
        with self.assertRaisesRegex(ValueError, 'Prepared source changed'):
            validate_role(self.asset, 'base')

    def test_recropped_visible_pixels_rejected(self):
        raw, packed, _, crop = self.fixture()
        crop['crop'] = [4, 1, 9, 9];crop['frame_width'] = 5;crop['shift'] = [.75, 0]
        for folder, entries in crop['passes'].items():
            for index, entry in enumerate(entries):
                pack_frames([raw/folder/f'{index+1:04d}.png'], entry['path'], 1, 1, crop=crop['crop'])
                entry['sha256'] = digest(entry['path'])
        self.save_crop(packed, crop)
        with self.assertRaisesRegex(ValueError, 'visible pixels'):
            validate_role(self.asset, 'base')

    def test_paired_registration_mismatch_stops_before_staging(self):
        self.fixture('base')
        raw, packed, manifest, crop = self.fixture('motion')
        manifest['initial_angle'] = 90
        path = raw/'factorio-preset-render-manifest.json';path.write_text(json.dumps(manifest))
        crop['source_manifest_sha256'] = digest(path);self.save_crop(packed, crop)
        self.asset['mode'] = 'native'
        declaration = self.root/'declaration.json';declaration.write_text(json.dumps({'machines': [self.asset]}))
        destination = self.root/'staged'
        result = subprocess.run([sys.executable, '-B', str(HERE/'integrate-machinery-motion.py'),
            '--declaration', str(declaration), '--output-dir', str(destination)], capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Base/motion source, projection', result.stderr)
        self.assertFalse(destination.exists())

    def test_registration_distinguishes_camera_quality_and_source(self):
        _, _, manifest, _ = self.fixture()
        base = registration(manifest, 'base', self.asset['name'])
        for field, value in [('initial_angle', 90), ('ortho_scale', 4), ('geothermal_render_generator_sha256', 'b'*64)]:
            with self.subTest(field=field):
                changed = dict(manifest, **{field: value})
                self.assertNotEqual(base, registration(changed, 'base', self.asset['name']))
        changed = copy.deepcopy(manifest);changed['scene']['render_quality']['samples'] = 256
        self.assertNotEqual(base, registration(changed, 'base', self.asset['name']))
        other = self.root/'other.blend';other.write_bytes(b'Other source')
        changed = dict(manifest, source=str(other), geothermal_source_sha256=digest(other))
        self.assertNotEqual(base, registration(changed, 'base', self.asset['name']))

    def test_partial_catalogue_preserves_installed_bytes(self):
        original = CATALOGUE.read_bytes().decode('utf8')
        self.assertEqual(merge_catalogue(original, {}), original)
        added = '    {name="export-fixture",kind="assembling-machine",mode="native-full",full={width=4,height=4,scale=16,shift={0,0},glow=false}},'
        merged = merge_catalogue(original, {'export-fixture': added})
        original_rows = [line for line in original.splitlines(keepends=True) if '{name=' in line]
        self.assertTrue(all(line in merged for line in original_rows))
        self.assertEqual(merged.count('name="export-fixture"'), 1)

    def test_unknown_or_duplicate_catalogue_fails_closed(self):
        original = CATALOGUE.read_bytes().decode('utf8')
        row = next(line for line in original.splitlines(keepends=True) if '{name=' in line)
        with self.assertRaisesRegex(ValueError, 'Duplicate'):
            merge_catalogue(original.replace(row, row+row), {})
        with self.assertRaisesRegex(ValueError, 'Unrecognized catalogue row'):
            merge_catalogue(original.replace(row, row+'    unexpected_lua(),\n'), {})

    def test_complete_cli_staging_preserves_shipping_and_rejects_reuse(self):
        self.fixture('full')
        declaration = self.root/'declaration.json'
        declaration.write_text(json.dumps({'machines': [self.asset]}))
        destination = self.root/'staged'
        original = digest(CATALOGUE)
        cmd = [sys.executable, '-B', str(HERE/'integrate-machinery-motion.py'), '--declaration', str(declaration), '--output-dir', str(destination)]
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout+result.stderr)
        receipt = json.loads((destination/'integration-receipt.json').read_text())
        self.assertEqual(len(receipt['files']), 9)
        self.assertFalse(receipt['executed']);self.assertFalse(receipt['native_acceptance'])
        self.assertEqual(receipt['assets'][0]['raw_channel_comparisons'], 256)
        self.assertEqual(digest(CATALOGUE), original)
        result = subprocess.run(cmd, capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('Retain existing staging', result.stderr)


if __name__ == '__main__':
    unittest.main()
