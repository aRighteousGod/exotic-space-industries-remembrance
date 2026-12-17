"""Reject catalogue uncertainty before alpha replay can restore retired sprites."""
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import Mock

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[3]
spec=importlib.util.spec_from_file_location("alpha_replay",HERE/"integrate-alpha.py")
alpha=importlib.util.module_from_spec(spec)
spec.loader.exec_module(alpha)
PART='base={width=2,height=2,scale=0.5,shift={0,-0.5},glow=false}'
ROW='{name="survey-station",kind="assembling-machine",mode="native",'+PART+'},'


class InstalledMotionCatalogue(unittest.TestCase):
    def parse(self,text):
        return alpha.installed_motion_names(Mock(read_text=Mock(return_value=text)))

    def test_generated_records_and_comments(self):
        self.assertEqual(self.parse('-- file map\nreturn {\n'
            '    '+ROW+'\n'
            '    -- {name="not-a-row"}\n'
            '    {name="binary-turbine",kind="generator",mode="generator",'
            'motion={width=3,height=4,scale=5e-1,shift={-1.25,2e+0},glow=true}},\n}\n'),
            {"survey-station","binary-turbine"})

    def test_valid_empty_catalogue(self):
        self.assertEqual(self.parse('-- empty\nreturn {\n}\n'),set())

    def test_alternative_row_format_is_rejected_not_ignored(self):
        for row in (ROW.replace('{name=','{ name='),ROW.replace('{name=','{name = '),
                    '{name="survey-station",kind="assembling-machine"},'):
            with self.subTest(row=row),self.assertRaisesRegex(AssertionError,"catalogue row"):
                self.parse('return {\n'+row+'\n}\n')

    def test_duplicate_family_fails(self):
        with self.assertRaisesRegex(AssertionError,"Duplicate"):
            self.parse('return {\n'+ROW+'\n'+ROW+'\n}\n')

    def test_multiple_records_on_one_line_fail(self):
        other=ROW.replace('survey-station','another-machine')
        with self.assertRaisesRegex(AssertionError,"catalogue row"):
            self.parse('return {\n'+ROW+' '+other+'\n}\n')

    def test_missing_or_duplicate_wrapper_fails(self):
        for text in ('','-- only comments\n','return {\n','return {\nreturn {\n}\n','return {\n}\nreturn {\n}\n'):
            with self.subTest(text=text),self.assertRaises(AssertionError):
                self.parse(text)

    def test_code_after_catalogue_fails(self):
        with self.assertRaisesRegex(AssertionError,"Unexpected content"):
            self.parse('return {\n}\nprint("unexpected")\n')


if __name__=="__main__":unittest.main()
