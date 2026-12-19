import struct,unittest
import importaudit as a

class TestImports(unittest.TestCase):
    def binary(self, weak=False):
        name=b'/usr/lib/libSystem.B.dylib\0'; name=name.ljust((len(name)+7)//8*8,b'\0')
        dep=struct.pack('<6I',0xc,24+len(name),24,0,0,0)+name
        symoff=32+len(dep)+24; stroff=symoff+16
        table=struct.pack('<6I',2,24,symoff,1,stroff,6)
        header=struct.pack('<8I',0xfeedfacf,a.ARM64,0,2,2,len(dep+table),0x80,0)
        return header+dep+table+struct.pack('<IBBHQ',1,1,0,0x100+(0x40 if weak else 0),0)+b'\0_foo\0'
    def test_import(self):
        r=a.parse_imports(self.binary())
        self.assertEqual(r['imports'],[{'name':'_foo','provider':'/usr/lib/libSystem.B.dylib','ordinal':1,'weak':False}])
    def test_weak(self): self.assertTrue(a.parse_imports(self.binary(True))['imports'][0]['weak'])
    def test_trunc(self):
        with self.assertRaises(ValueError): a.parse_imports(self.binary()[:-1])
    def test_fat(self):
        m=self.binary(); blob=struct.pack('>7I',0xcafebabe,1,a.ARM64,0,28,len(m),0)+m
        self.assertEqual(a.parse_imports(blob)['imports'][0]['name'],'_foo')
    def test_flat(self):
        m=bytearray(self.binary());struct.pack_into('<I',m,24,0)
        self.assertIsNone(a.parse_imports(m)['imports'][0]['provider'])

class TestGraph(unittest.TestCase):
    def graph(self):
        g=a.Graph.__new__(a.Graph)
        nodes={'/a':('ok',{'_direct'},['/b']),'/b':('ok',{'_reexport'},['/a']),
               '/c':('no_export_trie',set(),['/b'])}
        g.images={k:0 for k in nodes}
        g.node=lambda n:nodes.get(n,('provider_not_listed',set(),[]))
        self.addCleanup(g.resolve.cache_clear)
        return g
    def test_direct(self): self.assertEqual(self.graph().resolve('/a','_direct'),('declared_direct','/a'))
    def test_reexport(self): self.assertEqual(self.graph().resolve('/a','_reexport'),('declared_via_reexport','/b'))
    def test_cycle(self): self.assertEqual(self.graph().resolve('/a','_absent'),('not_declared',None))
    def test_unknown(self): self.assertEqual(self.graph().resolve('/c','_absent'),('incomplete_graph',None))
    def test_absent(self): self.assertEqual(self.graph().resolve('/no','_absent'),('provider_not_listed',None))
    def test_compare(self):
        r={'name':'_missing','provider':'/a','ordinal':1,'weak':False}
        x={'/launchd':{'binary_status':'ok','dependencies':[],'imports':[dict(r,status='declared_direct')]}}
        y={'/launchd':{'binary_status':'ok','dependencies':[],'imports':[dict(r,status='not_declared')]}}
        self.assertEqual(a.compare(x,y)['binaries']['/launchd']['counts'],{'strong_missing_candidate':1})
if __name__=='__main__':unittest.main()
