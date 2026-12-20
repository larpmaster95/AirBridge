import unittest
from ios12_imports import report

class FakeGraph:
    images={"A","B"}
    def resolve(self,path,name):
        if path=="A" and name=="present":return "declared_via_reexport","B"
        return "incomplete_graph",None

def sample():
    return dict(status="ok",dependencies=[dict(path="A",weak=False),dict(path="C",weak=True)],
       imports=[dict(provider="A",name="present",weak=False),
                dict(provider="C",name="optional",weak=False),dict(provider="A",name="weak",weak=True)])

class TestReport(unittest.TestCase):
    def test_optional(self):
        r=report(FakeGraph(),sample())
        self.assertEqual((r["required"],r["matched"],r["missing_required_libraries"]),(1,1,[]))
    def test_required(self):
        s=sample()
        s['dependencies'].append(dict(path="C",weak=False))
        r=report(FakeGraph(),s)
        self.assertEqual(r["missing_required_libraries"],["C"])
        self.assertEqual(r["unconfirmed_required_symbols"],["optional"])
    def test_unknown_ordinal(self):
        s=sample()
        s['imports'][0]['provider']=None
        self.assertEqual(report(FakeGraph(),s)['matched'],0)
    def test_empty(self):
        s=sample()
        s["imports"]=[]
        with self.assertRaises(ValueError):report(FakeGraph(),s)
