import copy
import unittest
from framework_report import analyze, framework, summarize, validate

A=framework("Foundation")
B=framework("CoreFoundation")
C=framework("CoreGraphics")
D=framework("CoreText")
E=framework("UIKit")

def edge(path,weak=False,reexport=False):
    return {"path":path,"weak":weak,"reexport":reexport}

def node(listed,*edges):
    return {"status":"ok","target_cache_listed":listed,"dependencies":list(edges)}

class ReportTests(unittest.TestCase):
    def setUp(self):
        self.nodes={A:node(True,edge(B),edge(C,True),edge(D,True)),
                    B:node(True,edge(A),edge(D,False,True)),
                    C:node(False,edge(E)),
                    D:node(False)}
        self.target={A,B}
        self.graph={"nodes":self.nodes,"node_count":4,"truncated":False,
                    "not_listed_in_target_cache":[C,D]}
        self.cache={"image_paths":[A,B],"image_count":2}

    def test_weak_only_and_mixed(self):
        r=summarize(self.nodes,self.target,A)
        self.assertEqual(r["strong_reachable_including_root"],3)
        self.assertEqual(r["strong_public_frameworks_not_listed"],[D])
        self.assertEqual(r["weak_only_reachable"],2)
        self.assertEqual(r["weak_only_not_listed"],2)

    def test_cycle_and_reexport(self):
        r=summarize(self.nodes,self.target,B)
        self.assertEqual(r["strong_reachable_including_root"],3)
        self.assertEqual(r["strong_not_listed"],1)

    def test_unknown_strong_leaf(self):
        self.nodes[B]["dependencies"].append(edge(E))
        r=summarize(self.nodes,self.target,A)
        self.assertEqual(r["strong_graph_unknown"],1)
        self.assertEqual(r["strong_not_listed"],2)

    def test_unknown_root(self):
        r=summarize(self.nodes,self.target,E)
        self.assertFalse(r["donor_graph_node_available"])
        self.assertEqual(r["strong_graph_unknown"],1)

    def test_direct_count_unique(self):
        self.nodes[A]["dependencies"].append(edge(B))
        r=summarize(self.nodes,self.target,A)
        self.assertEqual(r["direct_strong_dependency_count"],1)

    def test_inventory_disagreement(self):
        self.nodes[A]["target_cache_listed"]=False
        with self.assertRaises(ValueError): validate(self.graph,self.cache)

    def test_count_disagreement(self):
        self.cache["image_count"]=3
        with self.assertRaises(ValueError): validate(self.graph,self.cache)

    def test_invalid_edge(self):
        self.nodes[A]["dependencies"][0]["weak"]="false"
        with self.assertRaises(ValueError): validate(self.graph,self.cache)

    def test_gap_disagreement(self):
        self.graph["not_listed_in_target_cache"]=[]
        with self.assertRaises(ValueError): validate(self.graph,self.cache)

    def test_non_ok_node_unknown(self):
        self.nodes[B]["status"]="error"
        r=summarize(self.nodes,self.target,A)
        self.assertEqual(r["strong_graph_unknown"],1)

    def test_report_contract(self):
        r=analyze(self.graph,self.cache)
        self.assertEqual(r["bootability"],"not_assessed")
        self.assertEqual(r["frameworks"]["Foundation"]["strong_not_listed"],1)
        self.assertEqual(r["graph_nodes"],4)

if __name__=="__main__": unittest.main()
