import unittest
from frameworkgraph import inventory,ROOT
class Mock:
    images={ROOT:1}
    def libraries(self,p):
        if p==ROOT:return [{'path':'/a','weak':False},{'path':'/weak','weak':True}]
        if p=='/a':return [{'path':ROOT,'weak':False},{'path':'/b','weak':False}]
        return None
    def imports(self,p):return {'status':'empty_undefined_range','imports':[]}
class TestGraph(unittest.TestCase):
    def test_closure(self):
        r=inventory(Mock(),{'/a'})
        self.assertEqual(r['node_count'],3)
        self.assertEqual(set(r['not_listed_in_target_cache']),{ROOT,'/b'})
        self.assertNotIn('/weak',r['nodes'])
        self.assertEqual(r['nodes']['/b']['depth'],2)
        self.assertEqual(r['nodes']['/b']['status'],'not_listed_in_donor_cache')
if __name__=='__main__':unittest.main()
