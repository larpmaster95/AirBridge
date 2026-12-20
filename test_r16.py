import struct,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from linkage16 import classic_names,inspect_file
from compare18 import survey,classify
from test_r14 import cache_file
from frameworkgraph import FrameworkCache
from importaudit import Graph
from graphics14 import image
import r16

BIND=b'\x11\x40_foo\0\x70\x08\x90\0'
REF=({"uuid":None,"install_name":None},[{"path":"/stub","weak":False,"reexport":False}],[{"name":"_foo"}])
def binary(stream=BIND,chains=False):
    a=struct.pack("<II16sQQQQIIII",25,72,b"__LINKEDIT",0x10000,0x1000,1024,len(stream),7,1,0,0)
    b=struct.pack("<12I",0x80000022,48,0,0,1024,len(stream),0,0,0,0,0,0)
    if chains:b=struct.pack("<4I",0x80000034,16,1024,len(stream))
    c=struct.pack("<6I",12,32,24,0,0,0)+b"/stub\0\0\0"
    return (struct.pack("<8I",0xfeedfacf,0x100000c,0,8,3,len(a+b+c),128,0)+a+b+c).ljust(1024,b"\0")+stream
class Loader(unittest.TestCase):
    def names(self,b,lazy=False):return classic_names(b,[("data",48,0,0)],["/stub"],lazy)
    def test_bind(self):self.assertEqual(self.names(BIND),({"_foo"},1))
    def test_lazy(self):self.assertEqual(self.names(BIND+BIND,True),({"_foo"},2))
    def test_reverse(self):self.assertEqual(self.names(BIND[:-1]+b'\x80\xf8'+b'\xff'*8+b'\x01\x90\0')[1],2)
    def test_bad(self):
        for b in (BIND[:-1],BIND[1:],b'\xd0',BIND.replace(b'\x70',b'\x72'),BIND.replace(b'\x08',b'\x30'),b'\x40X'):
            with self.assertRaises(ValueError):self.names(b)
    def test_headers(self):
        for sample,expected in [(binary(),"classic_names_covered"),(binary(b""),"no_classic_bind_operations"),(binary(chains=True),"chained_format_unassessed"),(binary(b"\xd0"),"unknown_bind_encoding"),(binary(BIND.replace(b'foo',b'bar')),"partial_classic_name_coverage")]:
            self.assertEqual(inspect_file(sample,REF)["status"],expected)
    def test_short(self):
        with self.assertRaises(ValueError):inspect_file(binary()[:-2],REF)
    def test_walk(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            cache_file(a);cache_file(b,False,"gap")
            root=image("AGXMetalA7")
            r=survey(FrameworkCache(a.read_bytes()),Graph(a.read_bytes()),Graph(b.read_bytes()),[root])[root]
            self.assertEqual(r["counts"],{"missing_name":1})
            self.assertEqual(r["distinct_strong_gaps"],1)
            self.assertEqual(r["strong_nodes"],2)
    def test_weak_unknown(self):
        self.assertEqual(classify("declared_direct","not_declared",True),"weak_difference")
        self.assertEqual(classify("provider_not_listed","not_declared",False),"unverified_donor")
        self.assertEqual(classify("declared_via_reexport","provider_not_listed",False),"missing_provider")

    def test_bound_qualified(self):
        r=inspect_file(binary(BIND[:-1]),REF)
        self.assertEqual(r["status"],"names_seen_without_explicit_end")
        self.assertEqual(r["reference_names_seen"],1)
        self.assertEqual(inspect_file(binary(BIND[:-1]+b"\x11"),REF)["status"],"unknown_bind_encoding")
    def test_kernel_leaf(self):
        with tempfile.TemporaryDirectory() as d:
            a,b=Path(d)/"a",Path(d)/"b"
            cache_file(a);cache_file(b,False,"gap")
            root=image("AGXMetalA7")
            with patch("compare18.KERNEL","/example/Graphics"):
                r=survey(FrameworkCache(a.read_bytes()),Graph(a.read_bytes()),Graph(b.read_bytes()),[root])[root]
            self.assertEqual(r["kernel_library_only"]["strong_missing_clients"],{"_foo":[root]})
