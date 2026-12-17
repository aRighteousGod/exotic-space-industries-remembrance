"""Host-only launcher boundary tests; no addon, Blender or user environment mutation."""
import hashlib
import json
import os
from pathlib import Path
import sys
import unittest
import uuid

sys.path.insert(0, str(Path(__file__).resolve().parent))
import run_flip


class LauncherTests(unittest.TestCase):
    def setUp(self):
        base = Path(os.environ.get('ESIR_FLIP_TEST_ROOT', 'output/flip-tests')).resolve()
        self.root = base / ('case with spaces ' + uuid.uuid4().hex[:8])
        self.root.mkdir(parents=True)
        self.workspace = self.root/'other workspace'
        self.workspace.mkdir()
        self.output = self.workspace/'managed'
        self.output.mkdir()
        self.addon = self.root/'addon location/flip_fluids_addon'
        self.addon.mkdir(parents=True)
        self.library = self.addon/'__init__.py'
        self.library.write_text('# fixture, never executed')
        self.script = self.workspace/'job script.py'
        self.script.write_text('# fixture')
        executable = Path(sys.executable)
        def row(path):
            return {'path':str(path),'sha256':run_flip.digest(path)}
        self.profile = self.root/'profile.json'
        self.data = {'schema_version':1,'backend':run_flip.BACKEND,'package_type':'full',
                     'workspace':str(self.workspace),'managed_roots':[str(self.output)],
                     'addon_root':str(self.addon.parent),'executables':{
                         'bake':dict(row(executable),version='2.93.18')},
                     'verified_files':[row(self.library)],'evidence':[]}
        self.save()

    def tearDown(self):
        # The caller's staging owner retires generated fixtures at closeout.
        pass

    def save(self):
        self.profile.write_text(json.dumps(self.data))

    def prepare(self):
        return run_flip.plan(self.profile, 'job script.py', 'managed/result', 'bake', [])

    def test_relocated_plan_is_nonmutating(self):
        before = set(self.root.rglob('*'))
        record = self.prepare()
        self.assertEqual(record['cwd'], str(self.workspace))
        self.assertEqual(record['command'][9], str(self.script))
        self.assertEqual(before, set(self.root.rglob('*')))

    def test_changed_missing_and_unsupported_toolchain(self):
        self.library.write_text('changed')
        with self.assertRaises(ValueError): self.prepare()
        self.library.unlink()
        with self.assertRaises(ValueError): self.prepare()
        self.data['backend']='unsupported';self.save()
        with self.assertRaisesRegex(ValueError,'Unsupported'): self.prepare()

    def test_modern_backend_keeps_exact_version_boundary(self):
        self.data['backend'] = run_flip.MODERN_BACKEND
        self.data['package_type'] = 'source'
        self.data['executables']['bake']['version'] = '5.3.0'
        self.save()
        record = self.prepare()
        self.assertEqual(record['backend'], run_flip.MODERN_BACKEND)
        self.assertTrue(record['shipping_eligible_source'])
        self.data['executables']['bake']['version'] = '5.1.1'
        self.save()
        with self.assertRaisesRegex(ValueError, 'Unsupported executable version'):
            self.prepare()

    def test_existing_and_outside_output(self):
        (self.output/'result').mkdir()
        with self.assertRaises(ValueError): self.prepare()
        with self.assertRaises(ValueError):
            run_flip.plan(self.profile, str(self.script), str(self.root/'outside'), 'bake', [])

    def test_child_failure_and_success_leave_environment_unchanged(self):
        before = dict(os.environ)
        record = self.prepare()
        record['command']=[sys.executable,'-c','import sys; sys.exit(7)']
        with self.assertRaises(RuntimeError): run_flip.run(record)
        self.assertEqual(dict(os.environ), before)
        self.assertEqual(json.loads(Path(record['receipt']).read_text())['exit_code'],7)
        record = run_flip.plan(self.profile, str(self.script), 'managed/success', 'bake', [])
        record['command']=[sys.executable,'-c',
            'import os,pathlib; assert os.environ["BLENDER_USER_CONFIG"]; pathlib.Path(os.environ["BLENDER_USER_CONFIG"]).joinpath("marker").touch(); pathlib.Path('+repr(record['output'])+').mkdir()']
        self.assertEqual(run_flip.run(record)['exit_code'],0)
        self.assertEqual(dict(os.environ), before)


if __name__ == '__main__':
    unittest.main()
