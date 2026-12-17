"""Host-only rejection tests for native motion evidence; no rendering or native jobs."""
import copy
import json
from pathlib import Path
import runpy
import unittest
from unittest.mock import MagicMock, patch
import uuid

TOOLS=Path(__file__).resolve().parent
ROOT=TOOLS.parents[3]
RUN='a'*32


class NativeMotionEvidenceTests(unittest.TestCase):
    def test_rejects_inconsistent_receipts_and_timelines_before_reading_images(self):
        receipt={'passed':True,'run_id':RUN,'input_hash':'source-sha','engine_version':'2.1.24',
                 'frames':[{'kind':'foam-playback','sample':i,'tick':10+i*3,'path':f'{i}.png'}
                           for i in range(3)]}
        result={key:value for key,value in receipt.items() if key!='frames'}
        cases=[
            ('result-run',lambda r,s:s.update(run_id='b'*32),'identity'),
            ('receipt-run',lambda r,s:r.update(run_id='b'*32),'identity'),
            ('input-hash',lambda r,s:s.update(input_hash='different'),'identity'),
            ('engine',lambda r,s:s.update(engine_version='2.1.25'),'identity'),
            ('failed',lambda r,s:s.update(passed=False),'identity'),
            ('missing-sample',lambda r,s:r['frames'].pop(1),'samples'),
            ('duplicate-sample',lambda r,s:r['frames'][1].update(sample=0),'samples'),
            ('partial-samples',lambda r,s:r['frames'][1].pop('sample'),'samples'),
            ('bool-sample',lambda r,s:r['frames'][1].update(sample=True),'samples'),
            ('duplicate-tick',lambda r,s:r['frames'][1].update(tick=10),'timeline|ticks'),
            ('reversed-tick',lambda r,s:r['frames'][1].update(tick=9),'timeline|ticks'),
            ('float-tick',lambda r,s:r['frames'][1].update(tick=13.0),'integer'),
            ('bool-tick',lambda r,s:r['frames'][1].update(tick=True),'integer'),
            ('duplicate-path',lambda r,s:r['frames'][1].update(path='0.png'),'filename'),
        ]
        for tool in ('inspect-purge-motion.py','review-purge-native.py'):
            for label,mutate,message in cases:
                with self.subTest(tool=tool,case=label):
                    test_receipt,test_result=copy.deepcopy(receipt),copy.deepcopy(result)
                    mutate(test_receipt,test_result)
                    contents={'reports/geothermal-visual.receipt.json':test_receipt,
                              'reports/visual-result.json':test_result}
                    archive=MagicMock()
                    archive.__enter__.return_value=archive
                    archive.read.side_effect=lambda name:json.dumps(contents[name]).encode()
                    output=ROOT/'output'/('motion-rejection-'+uuid.uuid4().hex)
                    argv=[str(TOOLS/tool),'--run',RUN]
                    if tool.startswith('inspect-'):argv+=['--output',str(output)]
                    with patch('sys.argv',argv),patch('zipfile.ZipFile',return_value=archive):
                        with self.assertRaisesRegex(ValueError,message):
                            runpy.run_path(str(TOOLS/tool),run_name='__main__')
                    self.assertFalse(output.exists())


if __name__=='__main__':
    unittest.main()
