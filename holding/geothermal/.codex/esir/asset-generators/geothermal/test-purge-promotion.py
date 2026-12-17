"""Exact-catalogue promotion and the narrow user-directed appearance exception."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location('purge_integrator',HERE/'integrate-purge.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)


class Promotion(unittest.TestCase):
    def setUp(self):
        self.temporary=tempfile.TemporaryDirectory(prefix='purge-promote-',dir=module.ROOT/'output')
        self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name)
        self.original_root=module.ROOT
        self.patch=patch.object(module,'ROOT',self.root);self.patch.start();self.addCleanup(self.patch.stop)
        self.output=self.root/'output';self.output.mkdir()
        self.source=self.output/'body.png';self.source.write_bytes(b'exact reviewed bytes')
        evidence=self.output/'evidence.json';evidence.write_text('{}')
        self.evidence={'path':str(evidence.relative_to(self.root)),'sha256':module.digest(evidence)}
        self.record={'pilot':False,'purge':{'distinct_r5_field':.75,'foam':{'additional_splashes':[{},{}]}},
            'implementation':[self.evidence],'sources':[self.evidence],
            'files':[{'source':'output/body.png','target':'body.png','sha256':module.digest(self.source)}]}
        self.catalogue=self.output/'native-catalogue.json'
        self.catalogue.write_text(json.dumps(self.record))
        self.review={'catalogue_sha256':module.digest(self.catalogue),'reviewer':'main',
            'appearance_reviewers':['main','independent'],'native_behavior':'pass','native_appearance':'pass',
            'icon_appearance':'pass','native_behavior_evidence':self.evidence,
            'native_appearance_evidence':self.evidence,'impact_footprint_receipt':self.evidence,
            'gates':{key:{'verdict':'pass','evidence':[self.evidence]} for key in module.PROMOTION_GATES}}
        self.review_path=self.output/'review.json'

    def save_review(self):self.review_path.write_text(json.dumps(self.review))

    def test_exact_mode_never_rebuilds_or_rewrites_catalogue(self):
        self.save_review();before=self.catalogue.read_bytes()
        with patch.object(module,'stage',side_effect=AssertionError('must not rebuild')), \
                patch.object(module,'validate_impact_footprint') as footprint, \
                patch.object(sys,'argv',['integrate-purge.py','--promote-catalogue',str(self.catalogue),'--review',str(self.review_path)]):
            module.main();footprint.assert_called_once()
        self.assertEqual(self.catalogue.read_bytes(),before)
        self.assertFalse((self.root/'exotic-space-industries-remembrance-graphics-7').exists())

    def test_changed_source_and_escape_fail_before_any_copy(self):
        self.save_review()
        for change in ('source','escape'):
            record=copy.deepcopy(self.record)
            if change=='source':self.source.write_bytes(b'changed')
            else:
                self.source.write_bytes(b'exact reviewed bytes')
                record['files'][0]['target']='../escape.png'
            with patch.object(module,'validate_impact_footprint'),self.assertRaises(ValueError):
                module.promote(record,self.catalogue,self.review_path,True)
            self.assertFalse((self.root/'exotic-space-industries-remembrance-graphics-7').exists())

    def test_only_exact_user_exception_can_qualify_appearance(self):
        authorization=self.output/'decision.json'
        authorization.write_bytes((HERE/'purge-stream-exception.json').read_bytes())
        self.review['appearance_exception']={'id':'purge-stream-tip-overrun','decision':'deferred-by-user',
            'reason':'Retain known defect as directed','all_other_appearance_checks':'pass',
            'catalogue_sha256':self.review['catalogue_sha256'],
            'authorization':{'path':'output/decision.json','sha256':module.digest(authorization)}}
        self.review['native_appearance']='intentional-exception'
        self.review['gates']['foam_appearance']['verdict']='intentional-exception'
        module.review_verdict(self.review,'native_appearance');module.review_verdict(self.review,'foam_appearance')
        for gate in ('performance','native_behavior','frozen_states'):
            self.review['gates'][gate]['verdict']='intentional-exception'
            with self.assertRaises(ValueError):module.review_verdict(self.review,gate)
        self.review['appearance_exception']['catalogue_sha256']='wrong'
        with self.assertRaises(ValueError):module.review_verdict(self.review,'native_appearance')

    def test_footprint_reuse_keeps_native_identity_and_rejects_art_or_capture_changes(self):
        original=copy.deepcopy(self.record)
        names=['scripts/qc/geothermal-presentation/visual-purge-performance.lua',
            '.codex/esir/asset-generators/geothermal/integrate-purge.py',
            'scripts/qc/geothermal-presentation/visual-purge.lua',
            'exotic-space-industries-remembrance/prototypes/geothermal-purge.lua',
            'scripts/qc/geothermal-presentation/performance.py']
        original['implementation']=[{'path':name,'sha256':'a'*64} for name in names]
        binder='.codex/esir/asset-generators/geothermal/bind-purge-completion.py'
        original['sources'].append({'path':binder,'sha256':'a'*64})
        native=self.output/'original-native-catalogue.json'
        native.write_text(json.dumps(original))
        source={'path':str(native.relative_to(self.root)),'sha256':module.digest(native)}
        current=copy.deepcopy(original)
        for row in current['implementation'][:2]:row['sha256']='b'*64
        current['implementation'][4]['sha256']='b'*64
        current['sources'][-1]['sha256']='b'*64
        current['completion_binding']={'reason':'benchmark API correction and validator reuse'}
        def review(value):
            self.catalogue.write_text(json.dumps(value))
            return {'native_catalogue':source,'tooling_reuse':{
                'verdict':'pass','reviewers':['main','independent'],
                'catalogue_sha256':module.digest(self.catalogue),
                'native_catalogue_sha256':source['sha256'],
                'changed_implementation':sorted(names[:2]+[names[4]]),'changed_sources':[binder]}}
        receipt=review(current)
        self.assertEqual(module.footprint_native_catalogue_hash(current,self.catalogue,receipt),source['sha256'])
        for change in ('art','purge','sources','capture','gameplay','inventory','duplicate'):
            changed=copy.deepcopy(current)
            if change=='art':changed['files'][0]['sha256']='c'*64
            elif change=='purge':changed['purge']['distinct_r5_field']=1.5
            elif change=='sources':changed['sources'][0]['sha256']='c'*64
            elif change=='capture':changed['implementation'][2]['sha256']='c'*64
            elif change=='gameplay':changed['implementation'][3]['sha256']='c'*64
            elif change=='duplicate':changed['implementation'].append(copy.deepcopy(changed['implementation'][0]))
            else:changed['implementation'].pop()
            with self.subTest(change=change),self.assertRaises(ValueError):
                module.footprint_native_catalogue_hash(changed,self.catalogue,review(changed))
        for change in ('reviewers','current-hash','native-hash','changes'):
            receipt=review(current)
            key={'reviewers':'reviewers','current-hash':'catalogue_sha256',
                'native-hash':'native_catalogue_sha256','changes':'changed_implementation'}[change]
            receipt['tooling_reuse'][key]=['main'] if change=='reviewers' else [] if change=='changes' else 'wrong'
            with self.subTest(change=change),self.assertRaises(ValueError):
                module.footprint_native_catalogue_hash(current,self.catalogue,receipt)
        receipt=review(current)
        receipt['native_catalogue']=dict(source,sha256='c'*64)
        with self.assertRaisesRegex(ValueError,'changed'):
            module.footprint_native_catalogue_hash(current,self.catalogue,receipt)


if __name__=='__main__':unittest.main()
