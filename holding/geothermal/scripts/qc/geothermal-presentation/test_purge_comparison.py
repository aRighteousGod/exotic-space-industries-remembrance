"""Reject changed native traces and mismatched comparison inputs."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('compare_purge',Path(__file__).with_name('compare-purge.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class Comparison(unittest.TestCase):
    def setUp(self):
        trace={'supplied':60,'remaining':.024,'consumed':59.976,'damage':400,
               'damage_before_refill':198,'last_damage_tick':1250,
               'debits':[{'tick':180,'amount':.392}],
               'launches':[{'tick':180,'position':{'x':1,'y':0}}],
               'impacts':[{'tick':190,'position':{'x':9,'y':0}}],
               'effects':{'initial':1,'recurring':1,'ground':3,'sterilize':3}}
        self.left={'run_id':'a'*32,'catalogue_sha256':'a'*64,'parity':trace,
                   'catalogue':{'implementation':[{'path':'owner','sha256':'source'}],
                                'purge':{'impact_radius':3.5,'foam':{'revision':'preview'}},
                                'files':[{'target':'turret.png','sha256':'unchanged'}]}}
        self.right=copy.deepcopy(self.left)
        self.right.update(run_id='b'*32,catalogue_sha256='b'*64)
        self.right['catalogue']['purge']['foam']['revision']='ultra'

    def test_equal_combat_with_different_foam_passes(self):
        self.assertTrue(module.compare_runs(self.left,self.right)['passed'])

    def test_changed_damage_cadence_and_duplicate_effect_fail(self):
        for key,value in (('damage',401),('debits',[{'tick':181,'amount':.392}]),
                          ('effects',{'initial':2,'recurring':1,'ground':3,'sterilize':3})):
            candidate=copy.deepcopy(self.right);candidate['parity'][key]=value
            with self.subTest(key=key):self.assertFalse(module.compare_runs(self.left,candidate)['passed'])

    def test_changed_implementation_radius_and_turret_art_reject(self):
        for mutate in (lambda r:r['implementation'].clear(),
                       lambda r:r['purge'].update(impact_radius=4),
                       lambda r:r['files'][0].update(sha256='changed'),
                       lambda r:r['files'].append({'target':'extra-turret.png','sha256':'extra'})):
            candidate=copy.deepcopy(self.right);mutate(candidate['catalogue'])
            with self.assertRaises(ValueError):module.compare_runs(self.left,candidate)


if __name__=='__main__':unittest.main()
