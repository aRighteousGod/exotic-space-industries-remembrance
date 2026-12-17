"""Host checks for preserving witnessed frames across interrupted recovery."""
import json
import copy
from pathlib import Path
import shutil
import sys
import unittest
import uuid
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
sys.path.insert(0,str(HERE))
from machinery_recovery import digest,frozen_program,validate_receipt
from purge_render_journal import FrameJournal


class AdoptionTests(unittest.TestCase):
    def setUp(self):
        self.root=ROOT/'output/geothermal-completion-r1/recovery-host-tests'/uuid.uuid4().hex
        self.root.mkdir(parents=True)
        self.target=self.root/'target';self.target.mkdir()
        self.folders=('Object','Shadow','Light A')
        self.sources={}
        for folder in self.folders:
            path=self.root/(folder+'.png');path.write_bytes(('witnessed '+folder).encode())
            self.sources[folder]={'path':str(path),'sha256':digest(path)}
        self.contract={'prepared_sha256':'fixture'}
        self.witness={'log_sha256':'fixture-completion-witness'}
        self.inspect=lambda path:{'width':2,'height':2,'depth':16}
        self.journal=FrameJournal(self.target,self.contract,self.folders,range(1,3))

    def tearDown(self):
        assert self.root.resolve().is_relative_to((ROOT/'output/geothermal-completion-r1/recovery-host-tests').resolve())
        shutil.rmtree(self.root)

    def test_adopt_then_reopen_preserves_bytes_and_provenance(self):
        self.journal.adopt(1,self.sources,self.witness,self.inspect)
        resumed=FrameJournal(self.target,self.contract,self.folders,range(1,3))
        self.assertEqual(resumed.pending(),[2])
        self.assertEqual(resumed.record['adopted']['1']['evidence'],self.witness)
        for folder,source in self.sources.items():
            self.assertEqual(digest(resumed.frame_path(folder,1)),source['sha256'])

    def test_partial_identical_copy_is_recoverable(self):
        path=self.journal.frame_path('Object',1);path.parent.mkdir()
        shutil.copyfile(self.sources['Object']['path'],path)
        self.journal.adopt(1,self.sources,self.witness,self.inspect)
        self.assertEqual(self.journal.pending(),[2])

    def test_changed_source_rejected_without_copy(self):
        Path(self.sources['Shadow']['path']).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'source changed'):
            self.journal.adopt(1,self.sources,self.witness,self.inspect)
        self.assertFalse(self.journal.frame_path('Object',1).exists())

    def test_conflicting_target_preserved_and_rejected(self):
        path=self.journal.frame_path('Object',1);path.parent.mkdir();path.write_bytes(b'other work')
        with self.assertRaisesRegex(ValueError,'Different unjournaled frame'):
            self.journal.adopt(1,self.sources,self.witness,self.inspect)
        self.assertEqual(path.read_bytes(),b'other work')

    def test_missing_pass_or_witness_rejected(self):
        with self.assertRaises(ValueError):self.journal.adopt(1,{},self.witness,self.inspect)
        with self.assertRaises(ValueError):self.journal.adopt(1,self.sources,{},self.inspect)

    def test_complete_frame_cannot_be_adopted_again(self):
        self.journal.adopt(1,self.sources,self.witness,self.inspect)
        with self.assertRaises(ValueError):self.journal.adopt(1,self.sources,self.witness,self.inspect)

    def test_contract_change_rejected(self):
        with self.assertRaisesRegex(ValueError,'inputs changed'):
            FrameJournal(self.target,{'prepared_sha256':'changed'},self.folders,range(1,3))

    def test_changed_adopted_output_rejected_on_resume(self):
        self.journal.adopt(1,self.sources,self.witness,self.inspect)
        self.journal.frame_path('Shadow',1).write_bytes(b'changed')
        with self.assertRaisesRegex(ValueError,'Recorded frame changed'):
            FrameJournal(self.target,self.contract,self.folders,range(1,3))


class RecoveryChainTests(unittest.TestCase):
    def setUp(self):
        self.root=ROOT/'output/geothermal-completion-r1/recovery-host-tests'/uuid.uuid4().hex
        self.root.mkdir(parents=True)
        self.receipt=json.loads((ROOT/'output/geothermal-completion-r1/lance-recovery-r2-interrupted.json').read_text())

    def tearDown(self):
        assert self.root.resolve().is_relative_to((ROOT/'output/geothermal-completion-r1/recovery-host-tests').resolve())
        shutil.rmtree(self.root)

    def validate(self,value=None):
        path=self.root/'receipt.json';path.write_text(json.dumps(value or self.receipt))
        return validate_receipt(path)

    def test_complete_chained_witnesses(self):
        receipt,_=self.validate()
        self.assertEqual(receipt['complete_motion_frames'],list(range(1,78)))
        self.assertEqual(receipt['missing_motion_frames'],list(range(78,129)))

    def test_prefix_gap_rejected(self):
        self.receipt['complete_motion_frames'].remove(60)
        with self.assertRaises(AssertionError):self.validate()

    def test_changed_evidence_hashes_rejected(self):
        for field in ('receipt','journal','contract','qualification'):
            value=copy.deepcopy(self.receipt);value['recovery_parent'][field+'_sha256']='0'*64
            with self.subTest(field=field),self.assertRaises(AssertionError):self.validate(value)

    def test_missing_final_compositor_witness_rejected(self):
        path=self.root/'partial.log'
        path.write_text(Path(self.receipt['role_log']).read_text().replace('Composite0077.png','incomplete0077.png'))
        self.receipt.update(role_log=str(path),role_log_sha256=digest(path))
        with self.assertRaisesRegex(AssertionError,'compositor'):self.validate()

    def test_relocated_journal_rejected_even_with_new_hash(self):
        chain=self.receipt['recovery_parent'];value=json.loads(Path(chain['journal']).read_text())
        value['adopted']['1']['sources']['Object']['sha256']='0'*64
        path=self.root/'journal.json';path.write_text(json.dumps(value))
        chain.update(journal=str(path),journal_sha256=digest(path))
        # Moving the journal itself must also fail its canonical output mapping.
        with self.assertRaises(AssertionError):self.validate()

    def test_forged_adoption_provenance_rejected(self):
        text=Path(self.receipt['recovery_parent']['journal']).read_text()
        parsed=json.loads(text);parsed['adopted']['1']['sources']['Object']['sha256']='0'*64
        original_loads=json.loads
        # Inject a malformed decoded record without touching retained evidence.
        with patch('machinery_recovery.json.loads',side_effect=lambda value:copy.deepcopy(parsed) if value==text else original_loads(value)):
            with self.assertRaisesRegex(AssertionError,'Adopted provenance'):self.validate()

    def test_changed_qualified_quality_rejected(self):
        chain=self.receipt['recovery_parent'];value=json.loads(Path(chain['qualification']).read_text())
        value['scene']['render_quality']['profile']='final'
        path=self.root/'qualification.json';path.write_text(json.dumps(value))
        chain.update(qualification=str(path),qualification_sha256=digest(path))
        with self.assertRaises(AssertionError):self.validate()

    def test_changed_historical_wrapper_rejected(self):
        chain=self.receipt['recovery_parent'];path=self.root/'changed-wrapper.py'
        path.write_text(Path(chain['wrapper']).read_text()+'\n# changed\n');chain['wrapper']=str(path)
        with self.assertRaisesRegex(AssertionError,'Historical recovery'):self.validate()


if __name__=='__main__':
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromModule(sys.modules[__name__]))
    if not result.wasSuccessful():raise SystemExit(1)
    receipt_path=ROOT/'output/geothermal-completion-r1/machinery-r4-interrupted-r1.json'
    receipt,base=validate_receipt(receipt_path)
    program=frozen_program(receipt['frozen_renderer'])
    assert program.co_filename==receipt['frozen_renderer']
    print(json.dumps({'host_tests':result.testsRun,'retained_contract':'pass',
        'adopted_frames':len(receipt['complete_motion_frames']),
        'missing_frames':len(receipt['missing_motion_frames']),
        'prepared_sha256':receipt['prepared_sha256']}))
