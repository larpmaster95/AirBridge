"""Exercise the full evidence package and prove that altered inputs fail closed."""
import copy
import csv
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from r19 import read,validate,check_files
from r19_package import package

class TestRelease(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path('evidence')
        if not cls.root.is_dir():raise unittest.SkipTest("Requires macOS evidence")
        cls.data=read(cls.root/'comparison.json')
        cls.source=read(cls.root/'xnu.json')

    def test_export(self):
        with tempfile.TemporaryDirectory() as t:
            out=Path(t)/"R19 with spaces"
            package(self.root,out,"50640058993")
            check_files(out)
            with (out/'matrix.csv').open(encoding='utf8',newline='') as f:
                cases=[row for row in csv.DictReader(f)]
            self.assertEqual(len(cases),65)
            self.assertEqual(len(set(u['Case'] for u in cases)),65)
            (out/"matrix.csv").write_text("modified")
            with self.assertRaises(ValueError):check_files(out)
    def test_wrong_device(self):
        copy1=copy.deepcopy(self.data)
        copy1["manifest"]["volumes"]["donor"]["supported"].append("iPad4,1")
        with self.assertRaises(ValueError):validate(copy1,self.source)
    def test_fake_source_zero(self):
        src=copy.deepcopy(self.source)
        next(iter(src.values()))["controls"]["task_info"]=0
        with self.assertRaises(ValueError):validate(self.data,src)
    def test_omitted_case(self):
        c=copy.deepcopy(self.data)
        c['results']['variants'].pop()
        with self.assertRaises(ValueError):validate(c,self.source)
    def test_damaged_record(self):
        c=copy.deepcopy(self.data)
        c['results']['variants'][0]['clients']['launchd']['records']+=1
        with self.assertRaises(ValueError):validate(c,self.source)
    def test_wrong_base(self):
        c=copy.deepcopy(self.data)
        c['results']['legacy_base']['paths'].pop()
        with self.assertRaises(ValueError):validate(c,self.source)
