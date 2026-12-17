"""Shipping captures must inspect installed media, never silently install drafts."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from purge_shipping import verify_media, native_assertions

ROOT=Path(__file__).resolve().parents[3]
sys.path.insert(0,str(ROOT/'scripts/qc/native-tests'))
import runner


class Shipping(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='purge-shipping-',dir=ROOT/'output')
        self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        self.graphics=self.root/'exotic-space-industries-remembrance-graphics-7/graphics'
        self.graphics.mkdir(parents=True)
        (self.graphics/'body.png').write_bytes(b'qualified fixture pixels')
        self.catalogue={'purge':{'direction_count':64,'body':'body.png'},
            'files':[{'target':'body.png','sha256':hashlib.sha256((self.graphics/'body.png').read_bytes()).hexdigest()}]}

    def test_installed_hash_and_boundaries(self):
        self.assertEqual(len(verify_media(self.root,self.catalogue)),1)
        for target in ('../outside.png',str(self.root/'outside.png')):
            changed=copy.deepcopy(self.catalogue);changed['files'][0]['target']=target
            with self.assertRaisesRegex(ValueError,'Invalid'):verify_media(self.root,changed)
        changed=copy.deepcopy(self.catalogue);changed['files']*=2
        with self.assertRaisesRegex(ValueError,'repeated'):verify_media(self.root,changed)
        (self.graphics/'body.png').write_bytes(b'changed pixels')
        with self.assertRaisesRegex(ValueError,'differs'):verify_media(self.root,self.catalogue)
        (self.graphics/'body.png').unlink()
        with self.assertRaises(FileNotFoundError):verify_media(self.root,self.catalogue)

    def test_loaded_catalogue_and_native_paths(self):
        assertions=native_assertions(self.catalogue,runner.lua)
        self.assertNotIn('.apply(',assertions)
        self.assertNotIn('.apply_stream(',assertions)
        for changed in ('none','catalogue','path'):
            catalogue=copy.deepcopy(self.catalogue['purge'])
            if changed=='catalogue':catalogue['direction_count']=16
            prefix='__esir-qc-native-tests__/graphics/' if changed=='path' else '__exotic-space-industries-remembrance-graphics-7__/graphics/'
            script=self.root/(changed+'.lua')
            script.write_text('local accepted='+runner.lua(catalogue)+'\n'
                'function require() return {purge=accepted} end\nfunction log() end\n'
                'data={raw={["fluid-turret"]={["ei-geothermal-purge-turret"]={filename="'+prefix+'body.png"}},stream={},explosion={}}}\n'
                +assertions,encoding='utf8')
            result=subprocess.run([str(ROOT/'.tools/lua-5.4.8/lua54.exe'),str(script)],capture_output=True,text=True)
            with self.subTest(changed=changed):self.assertEqual(result.returncode==0,changed=='none',result.stderr)

    def test_plan_uses_full_catalogue_and_rejects_mutating_probes(self):
        (self.root/'native-catalogue.json').write_text(json.dumps(self.catalogue))
        command=[sys.executable,'-B',str(ROOT/'scripts/qc/geothermal-presentation/render.py'),
            '--engine','unused-for-plan','--asset','purge','--shipping-bundle',str(self.root),'--plan']
        planned=subprocess.run(command,capture_output=True,text=True,check=True)
        plan=json.loads(planned.stdout)
        self.assertEqual(plan['frames'],176)
        self.assertEqual(plan['directions'],'8 chassis / 64 aim')
        self.assertIsNone(plan['draft_bundle'])
        for extra in (['--fit-probe'],['--draft-bundle',str(self.root)]):
            result=subprocess.run(command+extra,capture_output=True,text=True)
            with self.subTest(extra=extra):self.assertNotEqual(result.returncode,0)

    def test_action_free_cosmetic_stream_is_followed_through_profile(self):
        self.catalogue['purge']['foam']={'target_pullback':.75}
        assertions=native_assertions(self.catalogue,runner.lua)
        for variant in ('valid','missing-profile','missing-stream','gameplay-action'):
            profile={} if variant=='missing-profile' else {'prefix-ei-geothermal-purge-turret':
                {'data':{'stream':'ei-geothermal-sterilant-stream','visual':'bound-visual'}}}
            visual={'filename':'__exotic-space-industries-remembrance-graphics-7__/graphics/body.png'}
            if variant=='gameplay-action':visual['action']={'type':'direct'}
            streams={} if variant=='missing-stream' else {'bound-visual':visual}
            raw={'fluid-turret':{'ei-geothermal-purge-turret':{}},'stream':streams,
                 'explosion':{},'mod-data':profile}
            script=self.root/(variant+'.lua')
            script.write_text('local accepted='+runner.lua(self.catalogue['purge'])+'\n'
                'function require(name) if name:find("geothermal-config",1,true) then return {purge_foam_profile_prefix="prefix-"} end return {purge=accepted} end\n'
                'function log() end\ndata={raw='+runner.lua(raw)+'}\n'+assertions,encoding='utf8')
            result=subprocess.run([str(ROOT/'.tools/lua-5.4.8/lua54.exe'),str(script)],capture_output=True,text=True)
            with self.subTest(variant=variant):self.assertEqual(result.returncode==0,variant=='valid',result.stderr)


if __name__=='__main__':unittest.main()
