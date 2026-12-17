"""Host checks for CPU budgeting and pipeline resource-option forwarding."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'esir-asset-pipeline/scripts'))
from render_resources import thread_budget, blender_cli_threads
from run_asset_pipeline import build_static_command, build_procedural_command, build_preset_command


class ResourceTests(unittest.TestCase):
    def test_reserve_and_small_machines(self):
        self.assertEqual(thread_budget(16), 14)
        self.assertEqual(thread_budget(16, 25), 12)
        self.assertEqual(thread_budget(2), 1)
        self.assertEqual(thread_budget(1), 1)

    def test_requested_limit_cannot_consume_reserve(self):
        self.assertEqual(thread_budget(16, requested=4), 4)
        self.assertEqual(thread_budget(16, requested=16), 14)
        for invalid in (0, 100, -1, float('nan')):
            with self.assertRaises(ValueError):
                thread_budget(16, invalid)
        with self.assertRaises(ValueError):
            thread_budget(16, requested=-1)

    def test_cli_boundary(self):
        self.assertEqual(blender_cli_threads(['blender', '-t', '4', '--', '--threads', '16']), 4)
        self.assertIsNone(blender_cli_threads(['blender', '--threads', '0', '--']))
        self.assertIsNone(blender_cli_threads(['blender', '--', '-t', '4']))

    def test_pipeline_forwarding_and_hybrid_rejection(self):
        for name, builder in [('render_static', build_static_command), ('render_procedural', build_procedural_command), ('render_preset', build_preset_command)]:
            section = {'enabled': True, 'test_cube': True, 'test_asset': 'machine',
                       'cycles_compute_device': 'cpu', 'cpu_reserve_percent': 25, 'cpu_threads': 4}
            spec = {'asset_name': 'test', name: section}
            command = builder(spec)
            for flag, value in [('--cycles-compute-device', 'cpu'), ('--cpu-reserve-percent', '25'), ('--cpu-threads', '4')]:
                self.assertEqual(command[command.index(flag)+1], value)
            section['cycles_include_cpu'] = True
            with self.assertRaises(ValueError):
                builder(spec)


if __name__ == '__main__':
    unittest.main()
