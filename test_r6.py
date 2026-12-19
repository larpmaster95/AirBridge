import copy
import json
import pathlib
import unittest
from generate_audit import render
from verify_r6 import BRIDGES

ROOT=pathlib.Path(__file__).resolve().parent
class R6Tests(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((ROOT/'audit_candidates.json').read_text())
    def test_actual_candidate_counts(self):
        rows=self.data['rows']
        self.assertEqual(len(rows),28)
        self.assertEqual(sum('launchd' in r['origins'] for r in rows),24)
        self.assertEqual(sum('SpringBoard' in r['origins'] for r in rows),5)
        self.assertEqual({r['name'] for r in rows if 'SpringBoard' in r['origins']},BRIDGES-{'_timespec_get'})
    def test_header_matches(self):
        self.assertEqual(render(self.data),(ROOT/'audit_candidates.h').read_text())
    def test_reject_duplicate(self):
        self.data['rows'].append(copy.deepcopy(self.data['rows'][0]))
        with self.assertRaises(ValueError): render(self.data)
    def test_reject_bad_symbol(self):
        self.data['rows'][0]['name']='bad"'
        with self.assertRaises(ValueError): render(self.data)
    def test_reject_unexpected_provider(self):
        self.data['rows'][0]['provider']='/unexpected'
        with self.assertRaises(ValueError): render(self.data)
    def test_six_provided_labels(self):
        source=(ROOT/'compat_objc.m').read_text()+(ROOT/'compat_time.c').read_text()
        for bridge in BRIDGES:
            self.assertIn('__asm("'+bridge+'")',source)
if __name__=='__main__':
    unittest.main()
