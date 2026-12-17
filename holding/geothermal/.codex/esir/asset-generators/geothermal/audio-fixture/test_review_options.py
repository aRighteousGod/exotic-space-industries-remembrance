"""Candidate custody and refusals before a native run can be allocated."""
import hashlib
from pathlib import Path
import tempfile
import unittest

import run


class ReviewOptions(unittest.TestCase):
    def test_shipping_default(self):
        self.assertIsNone(run.collapse_candidate(None,None))

    def test_half_specified_refuses(self):
        for args in ((Path("candidate.ogg"),None),(None,"0"*64)):
            with self.subTest(args=args),self.assertRaises(AssertionError):
                run.collapse_candidate(*args)

    def test_exact_candidate_and_refusals(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"candidate.ogg"
            path.write_bytes(b"OggSfixture")
            sha=hashlib.sha256(path.read_bytes()).hexdigest()
            result=run.collapse_candidate(path,sha.upper())
            self.assertEqual(result["sha256"],sha)
            self.assertEqual(result["source"],str(path.resolve()))
            self.assertEqual(result["filename"],"__esir-qc-native-tests__/sounds/mantle-collapse.ogg")
            for wrong in ("bad","0"*64):
                with self.subTest(wrong=wrong),self.assertRaises(AssertionError):
                    run.collapse_candidate(path,wrong)
            path.write_bytes(b"not an Ogg")
            with self.assertRaises(AssertionError):
                run.collapse_candidate(path,hashlib.sha256(path.read_bytes()).hexdigest())

    def test_missing_refuses(self):
        with self.assertRaises(FileNotFoundError):
            run.collapse_candidate(Path(__file__).with_name("absent-candidate.ogg"),"0"*64)


if __name__=="__main__":
    unittest.main()
