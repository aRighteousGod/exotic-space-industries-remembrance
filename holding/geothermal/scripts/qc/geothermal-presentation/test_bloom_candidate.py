"""Host-only rejection checks; synthetic atlases are never native evidence."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from PIL import Image
from luaparser import ast

from bloom_candidate import ORGANS, digest, load, stage, verify_log, verify_staged

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner


class BloomCandidate(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(prefix='bloom-candidate-host-',dir=ROOT/'output')
        self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name)
        self.bundle=self.root/'bundle';self.bundle.mkdir()
        self.helper=self.root/'helper';self.helper.mkdir()
        self.evidence=self.root/'evidence';self.evidence.mkdir()
        self.catalogue={'schema':1,'organs':{}}
        for name in ORGANS:
            folder=self.bundle/name;folder.mkdir()
            parts={}
            for role in ('Object','Shadow','Light A'):
                path=folder/(role+'.png')
                Image.new('RGBA',(32,16),(80,100,90,255)).save(path)
                parts[role]={'path':path.name,'sha256':digest(path),'bit_depth':8}
            crop={'asset_role':'full','frames':32,'animation_frames':32,'directions':1,
                'columns':8,'rows':4,'split_directions':False,'split_groups':False,'groups':1,
                'alpha_placeholder':False,'frame_width':4,'frame_height':4,'scale':.5,'shift':[0,-.2],
                'passes':parts}
            path=folder/'crop-manifest.json';path.write_text(json.dumps(crop))
            self.catalogue['organs'][name]={'crop_manifest':str(path.relative_to(self.bundle)),
                'crop_manifest_sha256':digest(path)}
        self.save()

    def save(self):
        (self.bundle/'bloom-candidate.json').write_text(json.dumps(self.catalogue))

    def change_crop(self,update):
        path=self.bundle/'root/crop-manifest.json'
        crop=json.loads(path.read_text());update(crop);path.write_text(json.dumps(crop))
        self.catalogue['organs']['root']['crop_manifest_sha256']=digest(path);self.save()

    def test_private_stage_and_generated_lua(self):
        record=stage(self.bundle,self.helper,self.evidence,runner)
        self.assertEqual(len(record['staged']),15)
        verify_staged(record)
        ast.parse((self.helper/'data-final-fixes.lua').read_text())
        ast.parse(Path(__file__).with_name('visual-bloom.lua').read_text())
        self.assertEqual(set(path.name for path in self.evidence.glob('*crop-manifest.json')),
            {name+'-crop-manifest.json' for name in ORGANS})

    def test_missing_or_unknown_organs_rejected_before_writes(self):
        self.catalogue['organs']['other']=self.catalogue['organs'].pop('root');self.save()
        with self.assertRaises(AssertionError):stage(self.bundle,self.helper,self.evidence,runner)
        self.assertFalse((self.helper/'graphics').exists())

    def test_changed_manifest_or_atlas_rejected(self):
        path=self.bundle/'root/crop-manifest.json'
        original=path.read_bytes();path.write_bytes(original+b' ')
        with self.assertRaises(AssertionError):load(self.bundle)
        path.write_bytes(original)
        path=self.bundle/'furnace/Object.png';path.write_bytes(path.read_bytes()+b'changed')
        with self.assertRaises(AssertionError):stage(self.bundle,self.helper,self.evidence,runner)
        self.assertFalse((self.helper/'graphics').exists())

    def test_changed_dimensions_even_with_new_hash_rejected(self):
        path=self.bundle/'root/Object.png'
        Image.new('RGBA',(31,16)).save(path)
        self.change_crop(lambda crop:crop['passes']['Object'].update(sha256=digest(path)))
        with self.assertRaises(AssertionError):load(self.bundle)

    def test_wrong_roles_timing_or_unreviewed_crop_rejected(self):
        path=self.bundle/'root/crop-manifest.json';original=path.read_text()
        for key,value in (('asset_role','motion'),('animation_frames',16),('columns',4),
                          ('directions',4),('split_groups',True),('alpha_placeholder',True),('scale',float('nan'))):
            with self.subTest(key=key):
                path.write_text(original)
                self.change_crop(lambda crop:crop.update({key:value}))
                with self.assertRaises(AssertionError):load(self.bundle)

    def test_duplicate_stage_preserves_existing_files(self):
        record=stage(self.bundle,self.helper,self.evidence,runner)
        before={row['path']:digest(row['path']) for row in record['staged']}
        with self.assertRaises(AssertionError):stage(self.bundle,self.helper,self.evidence,runner)
        self.assertEqual(before,{path:digest(path) for path in before})

    def test_capture_tampering_and_missing_witness_rejected(self):
        record=stage(self.bundle,self.helper,self.evidence,runner)
        marker='ESIR_BLOOM_DRAFT '+record['catalogue_sha256']+' organs=5 frames=32'
        verify_log('Native: '+marker,record)
        for log in ('',marker.replace('organs=5','organs=4'),marker.replace(record['catalogue_sha256'],'other')):
            with self.assertRaises(AssertionError):verify_log(log,record)
        path=Path(record['staged'][0]['path']);path.write_bytes(path.read_bytes()+b'changed')
        with self.assertRaises(AssertionError):verify_staged(record)


class CapturePlan(unittest.TestCase):
    def command(self,*extra):
        return subprocess.run([sys.executable,'-B',str(Path(__file__).with_name('render.py')),
            '--engine',str(ROOT/'.factorio-qc/engine-2.1.24/bin/x64/factorio.exe'),
            '--asset','bloom','--plan',*extra],capture_output=True,text=True,cwd=ROOT)

    def test_default_and_pulse_plans_with_or_without_draft(self):
        for draft in ([],['--draft-bundle','output/not-yet-rendered-bloom']):
            for pulse,frames,units,surfaces in (([],418,2,8),(['--bloom-pulse-only'],110,0,2)):
                with self.subTest(draft=draft,pulse=pulse):
                    result=self.command(*draft,*pulse)
                    self.assertEqual(result.returncode,0,result.stderr)
                    plan=json.loads(result.stdout)
                    self.assertEqual((plan['frames'],plan['units'],plan['surfaces']),(frames,units,surfaces))

    def test_unrelated_options_rejected_before_native_staging(self):
        for extra in (['--connector-matrix'],['--foam-playback'],['--shipping-bundle','output/none'],
                      ['--asset','survey-station','--bloom-pulse-only']):
            with self.subTest(extra=extra):
                self.assertNotEqual(self.command(*extra).returncode,0)


if __name__=='__main__':unittest.main()
