"""Synthetic final-render receipt checks; no renderer or shipping changes."""
import copy
import importlib.util
import json
from pathlib import Path
import shutil
import sys
import unittest
import uuid

import numpy as np

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('bloom_render', HERE/'validate-bloom-pulse-render.py')
module = importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
from png_frames import write_frame


class BloomRenderChecks(unittest.TestCase):
    def setUp(self):
        parent = module.ROOT/'output/meshy/geothermal/brt';parent.mkdir(parents=True, exist_ok=True)
        self.root = parent/uuid.uuid4().hex[:12];self.root.mkdir()
        self.addCleanup(self.cleanup)
        self.prepared = self.root/'prepared.blend';self.prepared.write_bytes(b'fixture')
        row = {'name': 'root', 'animation_speed': .12, 'passes': ['object', 'shadow'], 'ortho_scale': 5, 'initial_angle': 0}
        for name in ('source', 'metadata', 'prior_manifest'):
            path = self.root/name;path.write_bytes(b'retained-'+name.encode())
            row[name], row[name+'_sha256'] = str(path), module.digest(path)
        self.plan = {'quality': 'final', 'cpu_threads': 14, 'cpu_reserve_percent': 12.5,
            'motion_frames': 32, 'directions': 1, 'parallel_jobs': 1, 'generator_sha256': 'a'*64, 'rows': [row]}
        self.write('plan.json', self.plan)
        self.write('prepared.json', {'input': row, 'asset': 'root', 'output_sha256': module.digest(self.prepared),
            'generator_sha256': 'a'*64, 'animation_frames': 32, 'animation_speed': .12})
        self.process = {'status': 'exited', 'exit_code': 0, 'blender_threads': 14, 'affinity_monitor': False,
            'child_environment': {'OIDN_NUM_THREADS': '14', 'OIDN_SET_AFFINITY': '0'},
            'command': ['blender.exe', '--threads', '14', '--', '--input', str(self.prepared),
                '--output-dir', str(self.root), '--asset-name', 'mantle-bloom-root', '--asset-role', 'full',
                '--quality', 'final', '--frames', '32', '--animation-frames', '32', '--directions', '1',
                '--cpu-threads', '14', '--cycles-compute-device', 'cuda', '--no-normalize', '--no-auto-ortho-scale']}
        self.write('process.json', self.process)
        self.manifest = {'asset_name': 'mantle-bloom-root', 'geothermal_asset_role': 'full', 'dry_run': False,
            'preflight_only': False, 'frames': 32, 'animation_frames': 32, 'directions': 1,
            'preflight': {'passed': True, 'framing_checked_poses': 32, 'framing': {'framing_risk': False}},
            'source': str(self.prepared), 'geothermal_source_sha256': module.digest(self.prepared),
            'geothermal_render_generator_sha256': module.digest(HERE/'render-geothermal.py'),
            'ortho_scale': 5, 'initial_angle': 0, 'auto_ortho_scale': False, 'normalization': {'enabled': False},
            'quality': 'final', 'passes': ['object', 'shadow'],
            'scene': {'render_quality': module.resolve_quality({'quality': 'final'}) | {'output_dimensions': [4, 4]},
                      'render_resources': {'cpu': {'threads': 14, 'threads_mode': 'FIXED', 'reserve_percent': 12.5},
                          'cycles_device': {'selected': 'CUDA', 'scene_device': 'GPU', 'include_cpu': False}}}}
        self.write('factorio-preset-render-manifest.json', self.manifest)
        for folder in ('Object', 'Shadow'):
            for frame in range(1, 33):
                write_frame(self.root/folder/f'{frame:04d}.png', np.full((4, 4, 8), frame, dtype=np.uint8), 16)

    def write(self, name, value):
        (self.root/name).write_text(json.dumps(value))

    def cleanup(self):
        parent = (module.ROOT/'output/meshy/geothermal/brt').resolve()
        assert self.root.resolve().parent == parent and not self.root.is_junction() and not self.root.is_symlink()
        shutil.rmtree(self.root)

    def validate(self):
        return module.validate(self.root/'plan.json', 'root', self.root, self.prepared, self.root/'process.json')

    def test_complete_inventory(self):
        result = self.validate()
        self.assertEqual(len(result['images']), 64);self.assertFalse(result['appearance_acceptance'])

    def test_selected_quality_required(self):
        self.manifest['scene']['render_quality']['settings']['samples'] = 16
        self.write('factorio-preset-render-manifest.json', self.manifest)
        with self.assertRaisesRegex(AssertionError, 'Selected quality'):
            self.validate()

    def test_gpu_only_required(self):
        self.manifest['scene']['render_resources']['cycles_device']['include_cpu'] = True
        self.write('factorio-preset-render-manifest.json', self.manifest)
        with self.assertRaises(AssertionError):self.validate()

    def test_native_thread_limit_required(self):
        self.manifest['scene']['render_resources']['cpu']['threads'] = 16
        self.write('factorio-preset-render-manifest.json', self.manifest)
        with self.assertRaises(AssertionError):self.validate()

    def test_different_child_output_rejected(self):
        index = self.process['command'].index('--output-dir')+1
        self.process['command'][index] = str(self.root/'other');self.write('process.json', self.process)
        with self.assertRaises(AssertionError):self.validate()

    def test_source_drift_rejected(self):
        self.prepared.write_bytes(b'changed')
        with self.assertRaises(AssertionError):self.validate()

    def test_missing_frame_rejected(self):
        (self.root/'Object/0032.png').unlink()
        with self.assertRaises(AssertionError):self.validate()

    def test_eight_bit_frame_rejected(self):
        write_frame(self.root/'Object/0001.png', np.ones((4, 4, 4), dtype=np.uint8), 8)
        with self.assertRaisesRegex(AssertionError, 'dimensions or channels'):
            self.validate()

    def test_projection_drift_rejected(self):
        self.manifest['initial_angle'] = 90;self.write('factorio-preset-render-manifest.json', self.manifest)
        with self.assertRaises(AssertionError):self.validate()

    def test_enabled_monitor_rejected(self):
        self.process['affinity_monitor'] = True;self.write('process.json', self.process)
        with self.assertRaises(AssertionError):self.validate()


if __name__ == '__main__':
    unittest.main()
