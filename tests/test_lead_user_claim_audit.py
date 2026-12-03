"""Claim-level citation audit; exact hash, review and confusion controls."""
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"lead-user-research"/"scripts"))
from claim_audit import audit_packet,score_audit
from study_fingerprint import canonical_digest

def fixture():
    sources=[{"source_ref":"https://example.test/a","excerpt":"Synthetic observation A.","locator":"p1"},
             {"source_ref":"https://example.test/b","excerpt":"Synthetic observation B.","locator":"p2"}]
    a,b=[s["source_ref"] for s in sources]
    basis={"basis_sha256":"fixture","originals":[{"source_ref":s["source_ref"],"origin_ref":s["source_ref"],
          "snapshot_capture":{"excerpt_sha256":canonical_digest(s["excerpt"]),"locator_sha256":canonical_digest(s["locator"]),
                              "acquisition_basis":"SYNTHETIC_FIXTURE"}} for s in sources]}
    packet={"basis_sha256":"fixture","execution_basis":"SYNTHETIC_FIXTURE","sources":sources,
            "claims":[{"claim_id":"C1","text":"Joint claim","citations":[a,b]},
                      {"claim_id":"C2","text":"Incorrect claim","citations":[a]},
                      {"claim_id":"C3","text":"Uncited claim","citations":[]}],
            "predictions":[{"claim_id":"C1","source_ref":a,"label":"SUPPORTS"},
                           {"claim_id":"C1","source_ref":b,"label":"UNRELATED"},
                           {"claim_id":"C2","source_ref":a,"label":"SUPPORTS"}]}
    frozen=audit_packet(basis,packet)[0]
    def review(i):
        return {"reviewer_id":str(i),"role":"PRIMARY","reviewer_kind":"HUMAN",
                "independence_receipt_sha256":"sha256:"+"a"*64,"audit_sha256":frozen["audit_sha256"],
                "pairs":[{"claim_id":"C1","source_ref":a,"label":"PARTIAL","reason":"Fixture partial"},
                         {"claim_id":"C1","source_ref":b,"label":"SUPPORTS","reason":"Fixture supports"},
                         {"claim_id":"C2","source_ref":a,"label":"CONTRADICTS","reason":"Fixture contradicts"}],
                "claims":[{"claim_id":c,"label":v,"reason":"Fixture review"} for c,v in
                          (("C1","SUPPORTED"),("C2","CONTRADICTED"),("C3","NOT_SUPPORTED"))]}
    return basis,packet,[review(1),review(2)]

class AuditTests(unittest.TestCase):
    def test_exact_metrics_and_unknown(self):
        basis,packet,reviews=fixture()
        r=score_audit(basis,packet,reviews)
        self.assertEqual(r["claim_counts"],{"SUPPORTED":1,"CONTRADICTED":1,"NOT_SUPPORTED":1})
        self.assertAlmostEqual(r["citation_presence"],2/3)
        self.assertAlmostEqual(r["supported_claim_coverage_lower"],1/3)
        self.assertEqual(r["supported_claim_coverage_lower"],r["supported_claim_coverage_upper"])
        self.assertEqual(r["prediction_confusion"],{"tp":0,"fp":2,"tn":0,"fn":1,"unscored":0,"precision":0.0,"recall":0.0})
        self.assertEqual(r["review_basis"],"DIAGNOSTIC_ONLY"); self.assertFalse(r["grade_promotion"])
        r=score_audit(basis,packet,reviews[:1])
        self.assertEqual(r["supported_claim_coverage_lower"],0)
        self.assertAlmostEqual(r["supported_claim_coverage_upper"],2/3)
        self.assertEqual(r["prediction_confusion"]["unscored"],3)

    def test_disagreement_and_tiebreak(self):
        b,p,rs=fixture()
        rs[1]["claims"][0]["label"]="UNKNOWN"
        r=score_audit(b,p,rs)
        self.assertEqual(r["claim_counts"]["UNRESOLVED"],1)
        third=json.loads(json.dumps(rs[0])); third.update(reviewer_id="3",role="TIE_BREAKER")
        r=score_audit(b,p,rs+[third])
        self.assertEqual(r["claim_counts"]["SUPPORTED"],1)
        self.assertAlmostEqual(r["claim_agreement"],2/3)

    def test_tampering_and_missing(self):
        for case in ("source","locator","claim","synthetic","missing","duplicate"):
            b,p,rs=fixture()
            if case=="source": p["sources"][0]["excerpt"]="Changed"
            elif case=="locator": p["sources"][0]["locator"]="Changed"
            elif case=="claim": p["claims"][0]["text"]="Changed"
            elif case=="synthetic": p["execution_basis"]="REVIEWER_ATTESTED_PUBLIC_CAPTURE"
            elif case=="missing": rs[0]["pairs"].pop()
            else: rs[1]["reviewer_id"]=rs[0]["reviewer_id"]
            with self.subTest(case=case),self.assertRaises(ValueError): score_audit(b,p,rs)

if __name__=="__main__": unittest.main()
