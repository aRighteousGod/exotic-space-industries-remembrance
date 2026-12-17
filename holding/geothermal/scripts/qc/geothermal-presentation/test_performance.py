"""Admission tests for native graphics CSV intervals; no performance claim."""
import csv
import hashlib
from pathlib import Path
import unittest
import uuid
from performance import METRICS,summarize,summarize_cleanup


class PerformanceWindow(unittest.TestCase):
    def setUp(self):
        self.scratch=Path(__file__).resolve().parents[3]/'output/geothermal-nexus-ultra-r1/managed/tests'/('performance-'+uuid.uuid4().hex)
        self.scratch.mkdir(parents=True)
        self.path=self.scratch/'render performance.csv'

    def write(self,rows):
        with self.path.open('w',newline='') as stream:
            writer=csv.DictWriter(stream,fieldnames=METRICS)
            writer.writeheader();writer.writerows(rows)
        return {'sha256':hashlib.sha256(self.path.read_bytes()).hexdigest(),'clean_exit':0,
                'terminal_observed_seconds':45,'warm_observed':{'elapsed_seconds':10}}

    def rows(self,count=1000):
        row={key:0. for key in METRICS}
        row.update({'cpu-frame':20.,'sprite-count':100,'draw-call-count':20})
        return [dict(row) for _ in range(count)]

    def test_contiguous_tail_keeps_zero_counters_and_slow_frames(self):
        rows=self.rows()
        rows[700]['cpu-frame']=400.
        rows[700]['gpu-draw-engine']=250.
        result=summarize(self.path,self.write(rows))
        self.assertEqual(result['metrics']['gpu-draw-engine']['maximum'],250.)
        self.assertEqual(result['metrics']['cpu-frame']['maximum'],400.)
        self.assertEqual(result['last_row_zero_based'],949)
        self.assertGreaterEqual(result['sample_seconds_from_cpu_frame'],10.)

    def test_loading_gap_cannot_join_short_gameplay_blocks(self):
        rows=self.rows()
        rows[700]['sprite-count']=0
        with self.assertRaisesRegex(ValueError,'contiguous'):
            summarize(self.path,self.write(rows))

    def test_short_window_hash_and_warmup_fail_closed(self):
        capture=self.write(self.rows(100))
        with self.assertRaisesRegex(ValueError,'contiguous'):
            summarize(self.path,capture)
        capture=self.write(self.rows())
        capture['sha256']='wrong'
        with self.assertRaisesRegex(ValueError,'unchanged'):
            summarize(self.path,capture)
        capture=self.write(self.rows())
        capture['terminal_observed_seconds']=15
        with self.assertRaisesRegex(ValueError,'warmed'):
            summarize(self.path,capture)

    def test_malformed_and_ambiguous_tail_cannot_fall_back(self):
        for bad in (float('nan'),'not-a-counter'):
            rows=self.rows();rows[-1]['gpu-frame']=bad
            with self.assertRaisesRegex(ValueError,'performance'):
                summarize(self.path,self.write(rows))
        rows=self.rows()
        for row in rows[-60:]:row['sprite-count']=0
        with self.assertRaisesRegex(ValueError,'non-gameplay'):
            summarize(self.path,self.write(rows))

    def test_large_outlier_is_retained_or_rejects_ambiguous_window(self):
        rows=self.rows();rows[900]['cpu-frame']=40000
        with self.assertRaisesRegex(ValueError,'overshoot|contiguous'):
            summarize(self.path,self.write(rows))

    def test_cleanup_keeps_owner_cost_and_rejects_missing_samples(self):
        record={'run_id':'synthetic','input_hash':'test','engine':'2.1.24','source_unchanged':True,
                'repetitions':2,'dispatches':4,'population':17,'budget':16,'empty_samples':2}
        rows=['kind\trepetition\tdispatch\tretired\tduration']
        for repetition in (1,2):
            rows.extend((f'drain\t{repetition}\t1\t16\t0.010 ms',f'drain\t{repetition}\t2\t1\t0.002 ms'))
        rows.extend(('empty\t1\t1\t0\t0.001 ms','empty\t2\t1\t0\t0.000 ms'))
        self.path.write_text('\n'.join(rows)+'\n')
        result=summarize_cleanup(self.path,record,'synthetic','test')
        self.assertEqual(result['per_dispatch']['maximum'],.010)
        self.assertEqual(result['complete_drain']['median'],.012)
        native_rows=[row.replace('\t0.0','\tDuration: 0.0').replace(' ms','ms') for row in rows]
        self.path.write_text('\n'.join(native_rows)+'\n')
        native_result=summarize_cleanup(self.path,record,'synthetic','test')
        self.assertEqual(native_result['source_tsv_utf8'].encode('utf8'),self.path.read_bytes())
        self.assertEqual(hashlib.sha256(native_result['source_tsv_utf8'].encode('utf8')).hexdigest(),native_result['tsv_sha256'])
        for key in ('per_dispatch','complete_drain','empty_control'):
            self.assertEqual(native_result[key],result[key])
        for broken in (rows[:-1],rows[:2]+rows[3:],
                       [row.replace('16\t0.010','17\t0.010') for row in rows],
                       [row.replace('0.010 ms','NaN ms') for row in rows]):
            self.path.write_text('\n'.join(broken)+'\n')
            with self.assertRaises(ValueError):
                summarize_cleanup(self.path,record,'synthetic','test')
        self.path.write_text('\n'.join(rows)+'\n')
        with self.assertRaisesRegex(ValueError,'identity'):
            summarize_cleanup(self.path,record,'different','test')


if __name__=='__main__':unittest.main()
