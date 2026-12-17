"""Reject repeated trials and changed controls in the matched presentation report."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('purge_performance_comparison',
    Path(__file__).with_name('summarize-purge-performance.py'))
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class MatchedTrials(unittest.TestCase):
    def setUp(self):
        self.staging=tempfile.TemporaryDirectory(prefix='test-purge-cost-',dir=module.ROOT/'output')
        self.addCleanup(self.staging.cleanup)
        self.root=Path(self.staging.name)
        self.rows={}
        for night,counts in ((False,(1,8,32)),(True,(32,))):
            for active in counts:
                for repetition in range(1,4):
                    for label in ('baseline','ultra'):
                        name=f"{'night' if night else 'day'}-{active}-{repetition}-{label}"
                        media=self.root/(label+'.png');media.write_bytes(label.encode())
                        digest=hashlib.sha256(media.read_bytes()).hexdigest()
                        self.rows[name]={'name':name,'run_id':hashlib.md5(name.encode()).hexdigest(),
                            'archive_sha256':'mock-only','catalogue_sha256':label,
                            'catalogue':{'implementation':['fixed'],
                                'purge':{'work_light':.6,'foam':{'revision':label}},
                                'files':[{'target':'turret.png','sha256':'fixed'},
                                         {'target':'graphics/foam-spine.png','sha256':digest,
                                          'source':str(media.relative_to(module.ROOT))}]},
                            'summary':{'metrics':{metric:{'median':1,'p95':2,'maximum':3,
                                'unit':'count' if metric.endswith('count') else 'milliseconds'}
                                for metric in module.METRICS},'cleanup':{'mock':True}}}

    def run_report(self):
        args=['report','--trials',str(self.root),'--output',str(self.root/'report')]
        with patch.object(module,'load_trial',side_effect=lambda folder,name,active,night:copy.deepcopy(self.rows[name])), \
                patch('sys.argv',args):
            module.main()

    def test_complete_distinct_trials_remain_unreviewed(self):
        self.run_report()
        report=json.loads((self.root/'report/comparison.json').read_text())
        self.assertEqual(len(report['trials']),24)
        self.assertEqual(len(report['comparisons']),4)
        self.assertTrue(report['performance_verdict'].startswith('unreviewed'))

    def test_repeated_evidence_rejects(self):
        self.rows['day-1-2-baseline']['run_id']=self.rows['day-1-1-baseline']['run_id']
        with self.assertRaisesRegex(ValueError,'Reused native trial'):self.run_report()

    def test_changed_light_or_turret_media_rejects(self):
        original=copy.deepcopy(self.rows)
        for change in ('light','media'):
            self.rows=copy.deepcopy(original)
            for name,row in self.rows.items():
                if name.endswith('ultra'):
                    if change=='light':row['catalogue']['purge']['work_light']=.7
                    else:row['catalogue']['files'][0]['sha256']='different'
            with self.subTest(change=change),self.assertRaisesRegex(ValueError,'fixed turret presentation'):
                self.run_report()


if __name__=='__main__':unittest.main()
