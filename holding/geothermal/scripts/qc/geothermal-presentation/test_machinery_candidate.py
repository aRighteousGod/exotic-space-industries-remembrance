"""Host rejection/staging checks using synthetic original-precision exports."""
import json
from pathlib import Path
import subprocess
import sys
import unittest

from luaparser import ast

from machinery_candidate import CATALOGUE, GRAPHICS_SOURCE, ROOT, digest, load, stage, verify_log, verify_staged
import test_machinery_export as export_checks
sys.path.insert(0, str(ROOT/'scripts/qc/native-tests'))
import runner

HERE = Path(__file__).resolve().parent


class MachineryCandidate(unittest.TestCase):
    def setUp(self):
        self.fixture = export_checks.ExportChecks('test_valid_original_precision')
        self.fixture.setUp();self.addCleanup(self.fixture.doCleanups)
        self.fixture.fixture('full')
        self.root = self.fixture.root
        declaration = self.root/'declaration.json'
        declaration.write_text(json.dumps({'machines': [self.fixture.asset]}))
        self.bundle = self.root/'staged'
        result = subprocess.run([sys.executable, '-B', str(export_checks.HERE/'integrate-machinery-motion.py'),
            '--declaration', str(declaration), '--output-dir', str(self.bundle)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.receipt_path = self.bundle/'integration-receipt.json'
        self.receipt = json.loads(self.receipt_path.read_text())

    def write_receipt(self):
        self.receipt_path.write_text(json.dumps(self.receipt))

    def test_private_stage_uses_shipping_functions_and_preserves_shipping(self):
        original = digest(ROOT/CATALOGUE)
        helper,evidence=self.root/'helper',self.root/'evidence';helper.mkdir();evidence.mkdir()
        record=stage(self.bundle,helper,evidence,runner)
        self.assertEqual(len(record['files']),8)
        self.assertEqual(record['frames'],680)
        text=(helper/'data-final-fixes.lua').read_text()
        source=GRAPHICS_SOURCE.read_text()
        fragment=source[source.index('local function motion_layers('):source.index('function model.apply()')]
        self.assertIn(fragment,text)
        self.assertIn('local ei_graphics_7_path="__esir-qc-native-tests__/"',text)
        ast.parse(text);ast.parse((HERE/'visual-machinery-motion.lua').read_text())
        verify_staged(record)
        verify_log('ESIR_MACHINERY_DRAFT '+record['receipt_sha256']+' asset=export-fixture frames=32',record)
        self.assertEqual(digest(ROOT/CATALOGUE),original)
        self.assertTrue(all(Path(row['path']).is_relative_to(helper) for row in record['staged']))

    def test_changed_atlas_rejected(self):
        image=Path(next(row['source'] for row in self.receipt['files'] if row['source'].endswith('.png')))
        image.write_bytes(image.read_bytes()+b'drift')
        with self.assertRaisesRegex(ValueError,'Exported file changed'):load(self.bundle)

    def test_catalogue_registration_change_rejected(self):
        entry=next(row for row in self.receipt['files'] if Path(row['target']).as_posix()==CATALOGUE)
        path=Path(entry['source']);path.write_text(path.read_text().replace('full={width=8,','full={width=9,'))
        entry['sha256']=digest(path);self.write_receipt()
        with self.assertRaisesRegex(ValueError,'Catalogue dimensions'):load(self.bundle)

    def test_unrelated_export_target_rejected(self):
        row=dict(self.receipt['files'][0]);row['target']='unrelated/extra.png'
        self.receipt['files'].append(row);self.write_receipt()
        with self.assertRaisesRegex(ValueError,'Unrelated export'):load(self.bundle)

    def test_multiple_families_rejected(self):
        row=dict(self.receipt['assets'][0]);row['name']='other-machine'
        self.receipt['assets'].append(row);self.write_receipt()
        with self.assertRaisesRegex(ValueError,'one machinery family'):load(self.bundle)

    def test_wrong_owner_mode_rejected(self):
        entry=next(row for row in self.receipt['files'] if Path(row['target']).as_posix()==CATALOGUE)
        path=Path(entry['source']);path.write_text(path.read_text().replace('mode="native-full"','mode="generator"'))
        entry['sha256']=digest(path);self.write_receipt()
        with self.assertRaisesRegex(ValueError,'clock owner'):load(self.bundle)

    def test_private_drift_and_missing_native_witness_rejected(self):
        helper,evidence=self.root/'helper',self.root/'evidence';helper.mkdir();evidence.mkdir()
        record=stage(self.bundle,helper,evidence,runner)
        with self.assertRaisesRegex(ValueError,'resolved machinery'):verify_log('',record)
        path=Path(record['staged'][0]['path']);path.write_bytes(path.read_bytes()+b'drift')
        with self.assertRaisesRegex(ValueError,'Private machinery file changed'):verify_staged(record)


class CapturePlans(unittest.TestCase):
    def command(self,*args):
        return subprocess.run([sys.executable,'-B',str(HERE/'render.py'),
            '--engine',str(ROOT/'.factorio-qc/engine-2.1.24/bin/x64/factorio.exe'),
            '--asset','machinery-motion','--plan',*args],capture_output=True,text=True)

    def test_plan_has_full_motion_and_contexts(self):
        result=self.command('--draft-bundle','output/not-yet-exported-machinery')
        self.assertEqual(result.returncode,0,result.stderr)
        plan=json.loads(result.stdout)
        self.assertEqual((plan['frames'],plan['surfaces'],plan['samples_per_context'],plan['duration_ticks']),(680,8,85,420))

    def test_missing_draft_and_mixed_modes_rejected(self):
        for args in ([],['--draft-bundle','output/none','--connector-matrix'],
                     ['--draft-bundle','output/none','--bloom-pulse-only']):
            with self.subTest(args=args):self.assertNotEqual(self.command(*args).returncode,0)


if __name__=='__main__':unittest.main()
