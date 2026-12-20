import unittest
from cacheabi import exports
from r19_model import World
from r19_config import selected,NAMES,CHOICES

class Fixture:
    def __init__(self,items):
        self.items=items
    def node(self,path):
        return self.items.get(path,("unlisted",[],set(),{}))
    def table(self,path):
        return ("ok",[("A","a",False),("A","b",True)]) if path=="client" else ("empty_undefined_range",[])

def node(names=(), children=(), forwards=None):
    return ("ok",[dict(path=x,reexport=True,weak=False) for x in children],set(names),forwards or {})

class TestR19(unittest.TestCase):
    def test_choices(self):
        self.assertEqual(len(set(tuple(selected(i)) for i in range(32))),32)
        self.assertEqual({p for v in NAMES.values() for p in v},set(CHOICES.values()))
        with self.assertRaises(ValueError):selected(32)
    def test_alias(self):
        a={}; names=exports(b'\0\1_foo\0\x08\x07\x08\1_bar\0\0',a)
        self.assertEqual((names,a),(['_foo'],{'_foo':(1,'_bar')}))
    def test_bad_alias(self):
        for v in (b'\x03\x08\0\0\0',b'\x03\x08\1a\0'):
            with self.assertRaises(ValueError):exports(b'\0\1_foo\0\x08'+v,{})
    def test_forward_across_volumes(self):
        new=Fixture({'A':node(["a"],forwards={'a':('B','b')}),'B':node(['b'])})
        old=Fixture({'B':node(['a'])})
        self.assertEqual(World(new).lookup('A','a'),('found','B'))
        self.assertEqual(World(new,old,["B"]).lookup("A","a"),("absent",None))
    def test_separate_executable_version(self):
        new=Fixture({"client":node([],["A"]),"A":node(["a"])})
        old=Fixture({"client":node([],["B"]),"B":node(["b"])})
        self.assertEqual(World(new,old,["client"]).closure("client"),({"client","B"},{"B":"unlisted"}))
        self.assertEqual(World(new,old,["client","B"]).closure("client"),({"client","B"},{}))
    def test_cycle(self):
        self.assertEqual(World(Fixture({'A':node([],["B"]),'B':node([],["A"])})).lookup('A','x')[0],"absent")
    def test_missing_provider(self):
        self.assertEqual(World(Fixture({})).lookup('A','a')[0],"unknown")
    def test_reference_and_optional(self):
        new=Fixture({'client':node([],["A"]),'A':node([],["B"]),'B':node(["a","b"])})
        old=Fixture({'B':node()})
        ref={v:World(v) for v in [old,new]}
        self.assertEqual(ref[new].report('client',ref)['unique_lost_names'],0)
        r=World(new,old,["B"]).report("client",ref)
        self.assertEqual(r["counts"],dict(lost=1,optional=1))
        self.assertEqual(r["lost"],{"client":[("A","a")]})
    def test_native_missing(self):
        new=Fixture({'client':node([],["A"]),'A':node()})
        w=World(new)
        self.assertEqual(w.report("client",{new:w})['counts']['native_unconfirmed'],1)
    def test_weak_dependency(self):
        g=Fixture({'x':('ok',[dict(path="y",weak=True)],set(),{})})
        self.assertEqual(World(g).closure('x'),({'x'},{}))
