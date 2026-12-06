import json
from pathlib import Path
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lead-user-research" / "scripts"))
from transfer_propagation import analogs, forecasts, population, evaluate, dashboard, FILE
from study_fingerprint import canonical_digest, evidence_fingerprint


def reg():
    return dict(need_key="N1", sampling_frame="eligible operators", recruitment_rule="separate",
                population="operators", need_definition="interruption", mainstream_measure="incidents",
                lead_measure="advanced incidents", period_unit="MONTH", coverage_rule="same denominator",
                confounders="seasonality", rejection_rule="no gain", horizon=1, first_origin=4,
                min_train=3, ridge=.01, threshold=.5, min_brier_gain=.01)


def row(p):
    return dict(period=p, evidence_refs=["E1"],
                mainstream=dict(count=(p%2)*8, eligible=10, available=p, source_key="M", evidence_refs=["E1"]),
                lead=dict(count=((p+1)%2)*8, eligible=10, available=p, source_key="L", evidence_refs=["E2"]))


def cohort(g, p):
    return dict(group=g, stratum="s", participant_key=p, episode_key=p,
                need_observed=g!="COMPARISON", independent_recruitment=True,
                lu_ref="LU1" if g=="LEAD" else None, exposure="x", constraint="c",
                outcome="o", evidence_refs=["E1"])


class TestTransferPropagation(unittest.TestCase):
    def test_group_contrasts_and_duplicate(self):
        rows = [cohort(g, str(i)) for i,g in enumerate(("LEAD","CURRENT_NEED","COMPARISON"))]
        self.assertEqual(population(rows, {"E1"}, {"LU1"})["matched_strata"], 1)
        self.assertEqual(population(rows[:2], {"E1"}, {"LU1"})["status"], "RECRUIT_MISSING_GROUPS")
        with self.assertRaises(ValueError):
            population(rows+[rows[0]], {"E1"}, {"LU1"})
        with self.assertRaises(ValueError):
            population(rows, {"E1"}, set())

    def test_analog_rejects_structural_mismatch(self):
        d = dict(domain_key="D", abstraction="a", relationship="r", break_condition="b",
                 referral_route="route", disanalogy="d", adaptation="a",
                 dimensions={k:dict(status="SUPPORTED", evidence_refs=["E1"]) for k in
                             ("relationship","constraint_intensity","incentive","access","target_fit")})
        self.assertEqual(analogs([d], {"E1"})["counts"]["INVESTIGATE"], 1)
        d["dimensions"]["relationship"]["status"]="CONTRADICTED"
        self.assertEqual(analogs([d], {"E1"})["counts"]["REJECT"], 1)

    def test_forecast_no_future_leakage(self):
        series = [row(i) for i in range(12)]
        before = forecasts(reg(), series, {"E1","E2"})
        series[9]["mainstream"]["count"] = 1
        after = forecasts(reg(), series, {"E1","E2"})
        a = before["scored"][0]
        b = after["scored"][0]
        self.assertEqual((a["baseline"],a["augmented"]), (b["baseline"],b["augmented"]))
        self.assertTrue(before["pending"])
        self.assertGreater(len(before["scored"]), 0)
        self.assertAlmostEqual(before["brier_gain"], before["baseline_brier"]-before["augmented_brier"])
        series[4]["lead"]["available"] = 5
        skipped = forecasts(reg(), series, {"E1","E2"})["skipped"]
        self.assertIn({"origin":4,"reason":"PREDICTORS_UNAVAILABLE"}, skipped)

    def test_invalid_denominator_and_channel(self):
        series = [row(i) for i in range(6)]
        series[0]["mainstream"]["eligible"] = 0
        with self.assertRaises(ValueError):
            forecasts(reg(), series, {"E1","E2"})
        series[0] = row(0)
        series[0]["lead"]["source_key"] = "M"
        with self.assertRaises(ValueError):
            forecasts(reg(), series, {"E1","E2"})

    def test_integrated_packet_and_staleness(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            for name, value in {"evidence.json":[{"evidence_id":"E1"},{"evidence_id":"E2"}],
                                "lu_episodes.json":[{"lu_id":"LU1","status":"QUALIFIED"}]}.items():
                (root/name).write_text(json.dumps(value))
            r=reg()
            packet=dict(version=1, evidence_digest=evidence_fingerprint(root), registration=r,
                        registration_digest=canonical_digest(r), cohorts=[], analogs=[],
                        series=[row(i) for i in range(9)])
            result=evaluate(root,packet)
            self.assertEqual(result["authority"],"ANALYTICAL_ONLY")
            self.assertIn("Analytical only",dashboard(result))
            packet["registration"]["horizon"]=2
            with self.assertRaises(ValueError):
                evaluate(root,packet)
            packet["registration_digest"]=canonical_digest(packet["registration"])
            (root/"evidence.json").write_text("[]")
            with self.assertRaises(ValueError):
                evaluate(root,packet)

    def test_packaged_mirror(self):
        for rel in ("scripts/transfer_propagation.py","references/transfer-propagation.md"):
            self.assertEqual((ROOT/"lead-user-research"/rel).read_bytes(),
                             (ROOT/"skills"/"lead-user-research"/rel).read_bytes())


if __name__ == "__main__":
    unittest.main()
