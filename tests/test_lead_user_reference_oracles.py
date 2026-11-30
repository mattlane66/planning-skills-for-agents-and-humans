"""Source-located Ward replay and independent graph enumeration; no empirical claims."""
import itertools
import math
import random
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lead-user-research"/"scripts"))
from quantitative_methods import ward, betweenness, semantic_neighbors

class ReferenceOracleTests(unittest.TestCase):
    def test_ward_1963_figure_one(self):
        # Ward (1963), p. 241, Fig. 1: five ratings and cumulative ESS.
        # DOI: 10.1080/01621459.1963.10500845.
        values=[1,7,2,9,12]
        out=ward([{"id":str(i+1),"vector":[x]} for i,x in enumerate(values)])
        cum=list(itertools.accumulate(m["delta_sse"] for m in out["merges"]))
        for got,want in zip(cum,[.50,2.50,13.17,86.80],strict=True):
            self.assertAlmostEqual(got,want,places=2)
        self.assertAlmostEqual(cum[-1],sum((x-sum(values)/len(values))**2 for x in values))
    def test_ward_against_explicit_sse(self):
        rng=random.Random(236)
        for _ in range(20):
            rows=[{"id":str(i),"vector":[rng.uniform(-4,4) for _ in range(3)]} for i in range(8)]
            groups={i:[r["vector"]] for i,r in enumerate(rows)}
            def sse(points):
                centers=[sum(c)/len(points) for c in zip(*points)]
                return sum(sum((v-u)**2 for v,u in zip(x,centers)) for x in points)
            for m in ward(rows)["merges"]:
                costs={(a,b):sse(groups[a]+groups[b])-sse(groups[a])-sse(groups[b])
                       for a,b in itertools.combinations(sorted(groups),2)}
                self.assertAlmostEqual(m["delta_sse"],min(costs.values()))
                a,b=m["left"],m["right"]
                self.assertAlmostEqual(costs[a,b],min(costs.values()))
                groups[m["id"]]=groups.pop(a)+groups.pop(b)
    def test_brandes_against_enumeration(self):
        # Brandes (2001), Theorem 6, DOI 10.1080/0022250X.2001.9990249.
        # Enumerate simple shortest paths directly, independent of dependency recursion.
        rng=random.Random(163)
        nodes=list("abcdef")
        for directed in (False,True):
            pairs=list(itertools.permutations(nodes,2) if directed else itertools.combinations(nodes,2))
            for _ in range(20):
                edges=[e for e in pairs if rng.random()<.30]
                arcs=set(edges)
                if not directed: arcs|={(b,a) for a,b in edges}
                raw=dict.fromkeys(nodes,0.)
                for s,t in pairs:
                    others=[x for x in nodes if x not in (s,t)]
                    for k in range(len(others)+1):
                        paths=[p for p in itertools.permutations(others,k)
                               if all(e in arcs for e in zip((s,*p),(*p,t)))]
                        if paths:
                            for v in others:
                                raw[v]+=sum(v in p for p in paths)/len(paths)
                            break
                out=betweenness(nodes,edges,directed)
                for v in nodes:
                    self.assertAlmostEqual(out["raw"][v],raw[v])
                    self.assertAlmostEqual(out["normalized"][v],raw[v]*(1 if directed else 2)/20)
    def test_cosine_reference(self):
        rows=[{"id":"a","vector":[2,1,-1]},{"id":"b","vector":[1,3,2]},
              {"id":"c","vector":[-2,-1,1]},{"id":"d","vector":[5,1,0]}]
        vectors={r["id"]:r["vector"] for r in rows}
        out=semantic_neighbors(rows,3)
        for a,x in vectors.items():
            expected={b:sum(u*v for u,v in zip(x,y))/math.sqrt(sum(u*u for u in x)*sum(v*v for v in y))
                      for b,y in vectors.items() if b!=a}
            self.assertEqual([r["id"] for r in out[a]],sorted(expected,key=lambda b:(-expected[b],b)))
            for r in out[a]: self.assertAlmostEqual(r["cosine"],expected[r["id"]])
