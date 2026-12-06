import json
from pathlib import Path
import sys
import tempfile
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lead-user-research" / "scripts"))
from transfer_propagation import analogs, forecasts, population, evaluate, dashboard, FILE, seal_prediction, score_prediction
from study_fingerprint import canonical_digest, evidence_fingerprint, study_fingerprint
from program_propagation import monitor, render_monitor
from propagation_ingest import FIELDS, parse_capture, stage, stage_batch, collect_batch
from transfer_followup import proposals, route_actions, select
from analog_discovery import open_plan, domain_review
from forecast_diagnostics import calibration, drift, dependence_sensitivity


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
                outcome="o", evidence_refs=["E"+p])


class TestTransferPropagation(unittest.TestCase):
    def test_group_contrasts_and_duplicate(self):
        rows = [cohort(g, str(i)) for i,g in enumerate(("LEAD","CURRENT_NEED","COMPARISON"))]
        self.assertEqual(population(rows, {"E0","E1","E2"}, {"LU1"})["matched_strata"], 1)
        self.assertEqual(population(rows[:2], {"E0","E1","E2"}, {"LU1"})["status"], "RECRUIT_MISSING_GROUPS")
        with self.assertRaises(ValueError):
            population(rows+[rows[0]], {"E0","E1","E2"}, {"LU1"})
        with self.assertRaises(ValueError):
            population(rows, {"E0","E1","E2"}, set())

    def test_duplicate_episode_identity_rejected(self):
        rows = [cohort("LEAD","0"),cohort("CURRENT_NEED","1")]
        rows[1]["episode_key"] = rows[0]["episode_key"]
        with self.assertRaisesRegex(ValueError,"duplicate cohort episode"):
            population(rows,{"E0","E1"},{"LU1"})
        rows[1] = cohort("LEAD","1")
        with self.assertRaisesRegex(ValueError,"duplicate qualified lead episode"):
            population(rows,{"E0","E1"},{"LU1"})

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
            for name, value in {"evidence.json":[{"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},{"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}],
                                "lu_episodes.json":[{"lu_id":"LU1","status":"QUALIFIED"}]}.items():
                (root/name).write_text(json.dumps(value))
            r=reg()
            packet=dict(version=1, evidence_digest=evidence_fingerprint(root), registration=r,
                        registration_digest=canonical_digest(r), cohorts=[], analogs=[],
                        series=[row(i) for i in range(9)])
            result=evaluate(root,packet)
            self.assertEqual(result["authority"],"ANALYTICAL_ONLY")
            self.assertIn("Analytical only",dashboard(result))
            sealed = seal_prediction(root,packet,8)
            self.assertEqual(score_prediction(root,packet,sealed,sealed["digest"])["status"],"PENDING")
            packet["series"].append(row(9))
            scored = score_prediction(root,packet,sealed,sealed["digest"])
            self.assertEqual(scored["status"],"SCORED_LOCAL_RECEIPT")
            self.assertAlmostEqual(scored["losses"]["climatology"],
                (sealed["receipt"]["prediction"]["climatology"]-scored["outcome"])**2)
            self.assertAlmostEqual(scored["losses"]["augmented"],(sealed["receipt"]["prediction"]["augmented"]-scored["outcome"])**2)
            with self.assertRaises(ValueError):
                score_prediction(root,packet,sealed,"wrong")
            packet["series"][0]["mainstream"]["count"]=3
            with self.assertRaises(ValueError):
                score_prediction(root,packet,sealed,sealed["digest"])
            packet["registration"]["horizon"]=2
            with self.assertRaises(ValueError):
                evaluate(root,packet)
            packet["registration_digest"]=canonical_digest(packet["registration"])
            (root/"evidence.json").write_text("[]")
            with self.assertRaises(ValueError):
                evaluate(root,packet)

    def test_sealed_vintage_binds_evidence_and_source_contents(self):
        import copy
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            evidence=[{"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                      {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]
            sources=[{"source_id":"SRC1","note":"original"},{"source_id":"SRC2"}]
            (root/"evidence.json").write_text(json.dumps(evidence))
            (root/"sources.json").write_text(json.dumps(sources))
            (root/"lu_episodes.json").write_text("[]")
            r=reg()
            packet=dict(version=1,evidence_digest=evidence_fingerprint(root),registration=r,
                        registration_digest=canonical_digest(r),cohorts=[],analogs=[],series=[row(i) for i in range(9)])
            sealed=seal_prediction(root,packet,8)
            self.assertEqual(sealed["receipt"]["version"],2)
            packet["series"].append(row(9))
            evidence.append({"evidence_id":"E3","evidence_basis":"EVENT_LOG","source_id":"SRC3"})
            sources.append({"source_id":"SRC3"})
            def refresh():
                (root/"evidence.json").write_text(json.dumps(evidence))
                (root/"sources.json").write_text(json.dumps(sources))
                packet["evidence_digest"]=evidence_fingerprint(root)
            refresh()
            score=score_prediction(root,packet,sealed,sealed["digest"])
            self.assertEqual(score["vintage_provenance"],"BOUND_EVIDENCE_AND_SOURCES")
            evidence[0]["note"]="revised"
            refresh()
            with self.assertRaisesRegex(ValueError,"sealed evidence or source"):
                score_prediction(root,packet,sealed,sealed["digest"])
            del evidence[0]["note"]
            sources[0]["note"]="revised"
            refresh()
            with self.assertRaisesRegex(ValueError,"sealed evidence or source"):
                score_prediction(root,packet,sealed,sealed["digest"])
            legacy=copy.deepcopy(sealed)
            legacy["receipt"]["version"]=1
            del legacy["receipt"]["vintage_evidence"]
            legacy["digest"]=canonical_digest(legacy["receipt"])
            self.assertEqual(score_prediction(root,packet,legacy,legacy["digest"])["vintage_provenance"],
                             "LEGACY_SERIES_ONLY")

    def test_synthetic_signal_gain_and_null(self):
        # Generate a lead signal independent of the current mainstream rate.
        # Target in the next period equals this signal exactly.
        import random
        rng = random.Random(317)
        lead = [rng.randrange(2) for _ in range(100)]
        rows = [row(i) for i in range(100)]
        for i,r in enumerate(rows):
            r["lead"]["count"] = 10*lead[i]
            r["mainstream"]["count"] = 10*lead[i-1] if i else 0
        registration = {**reg(), "first_origin": 30, "min_train": 20, "seasonal_period": 12}
        result = forecasts(registration,rows,{"E1","E2"})
        self.assertLess(result["augmented_brier"], .01)
        self.assertGreater(result["brier_gain"], .1)
        self.assertGreater(result["persistence_brier"], result["augmented_brier"])
        # Constant lead predictor adds no information; ridge should allocate zero weight.
        for r in rows:
            r["lead"]["count"] = 0
        null = forecasts(registration,rows,{"E1","E2"})
        self.assertAlmostEqual(null["brier_gain"],0)
        self.assertEqual(null["status"],"NO_MINIMUM_GAIN")

    def test_registered_mainstream_history_and_block_coverage(self):
        rows = [row(i) for i in range(65)]
        for i, r in enumerate(rows):
            r["mainstream"]["count"] = 10*((i//2)%2)
            r["lead"]["count"] = 0
        registration = {**reg(), "first_origin":20, "min_train":10,
                        "history_lags":[1], "evaluation_block_size":8}
        result = forecasts(registration, rows, {"E1","E2"})
        self.assertLess(result["baseline_brier"], .01)
        self.assertAlmostEqual(result["brier_gain"], 0)
        self.assertGreater(result["climatology_brier"], .1)
        blocks = result["evaluation_blocks"]
        self.assertEqual(sum(b["scored"] for b in blocks),len(result["scored"]))
        self.assertEqual(sum(b["pending"] for b in blocks),len(result["pending"]))
        self.assertEqual(blocks[0]["start"],20)
        self.assertTrue(blocks[0]["complete"])
        self.assertFalse(blocks[-1]["complete"])
        rows[19]["mainstream"]["available"] = 21
        changed = forecasts(registration, rows, {"E1","E2"})
        self.assertIn({"origin":20,"reason":"PREDICTORS_UNAVAILABLE"}, changed["skipped"])
        self.assertFalse(changed["evaluation_blocks"][0]["complete"])
        for invalid in ({"history_lags":[1,1]}, {"history_lags":[0]},
                        {"evaluation_block_size":0}, {"seasonal_period":0}):
            with self.assertRaises(ValueError):
                forecasts({**registration, **invalid}, [], {"E1","E2"})

    def test_cross_period_source_overlap_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"evidence.json").write_text(json.dumps([
                {"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]))
            (root/"lu_episodes.json").write_text("[]")
            r = reg()
            series = [row(i) for i in range(9)]
            packet = dict(version=1,evidence_digest=evidence_fingerprint(root),
                          registration=r,registration_digest=canonical_digest(r),
                          cohorts=[],analogs=[],series=series)
            evaluate(root,packet)
            series[1]["mainstream"]["evidence_refs"] = ["E2"]
            series[1]["lead"]["evidence_refs"] = ["E1"]
            with self.assertRaisesRegex(ValueError,"across all periods"):
                evaluate(root,packet)

    def test_common_coding_and_unknown(self):
        rows = [cohort(g, str(i)) for i,g in enumerate(("LEAD","CURRENT_NEED","COMPARISON"))]
        for r, code in zip(rows, ("PRESENT","UNKNOWN","ABSENT")):
            r["codes"]={"principle":code}
        result = population(rows,{"E0","E1","E2"},{"LU1"},["principle"])
        self.assertEqual(result["stratum_codes"]["s"]["principle"]["CURRENT_NEED"]["UNKNOWN"],1)

    def test_program_monitor_revision_and_withdrawal(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root/"evidence.json").write_text(json.dumps([
                {"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]))
            (root/"lu_episodes.json").write_text("[]")
            registration = reg()
            packet = dict(version=1, evidence_digest=evidence_fingerprint(root),
                          registration=registration, registration_digest=canonical_digest(registration),
                          cohorts=[], analogs=[], series=[row(i) for i in range(9)])
            (root/FILE).write_text(json.dumps(packet))
            study = {"current":"r1","revisions":{"r1":{
                "study_fingerprint":study_fingerprint(root),"evidence_gate":"FIXTURE_ONLY"}}}
            program = {"studies":{"a":study,"b":study},"withdrawals":{}}
            report = monitor(program,[("a",root)])
            a,b = report["studies"]
            self.assertEqual(a["status"],"DIAGNOSTIC_ONLY")
            self.assertEqual(a["evidence_gate"],"FIXTURE_ONLY")
            self.assertGreater(a["forecast"]["scored"],0)
            self.assertEqual(b["status"],"WORKSPACE_NOT_SUPPLIED")
            self.assertIn("No pooling",render_monitor(report))
            with self.assertRaises(ValueError):
                monitor(program,[("a",root),("a",root)])
            program["withdrawals"]["w"] = {"endpoint":{"study":"a"}}
            self.assertEqual(monitor(program,[("a",root)])["studies"][0]["status"],"WITHDRAWAL_REVIEW_REQUIRED")
            program["withdrawals"].clear()
            (root/FILE).write_text("{}")
            self.assertEqual(monitor(program,[("a",root)])["studies"][0]["status"],"REVISION_MISMATCH")

    def test_program_monitor_retains_verified_revision_history(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            roots = [base/str(i) for i in range(3)]
            bodies = {}
            for i,root in enumerate(roots):
                root.mkdir()
                (root/"evidence.json").write_text(json.dumps([
                    {"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                    {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]))
                (root/"lu_episodes.json").write_text("[]")
                registration = reg()
                series=[row(p) for p in range(9+i)]
                if i==2:
                    series[0]["mainstream"]["count"]=1
                packet=dict(version=1,evidence_digest=evidence_fingerprint(root),registration=registration,
                            registration_digest=canonical_digest(registration),cohorts=[],analogs=[],series=series)
                (root/FILE).write_text(json.dumps(packet))
                bodies[f"r{i}"]={"study_fingerprint":study_fingerprint(root),"evidence_gate":"FIXTURE_ONLY"}
            study={"current":"r2","revisions":bodies,"sequence":["r0","r1","r2"]}
            program={"studies":{"a":study},"withdrawals":{}}
            history=[("a","r0",roots[0]),("a","r1",roots[1])]
            report=monitor(program,[("a",roots[2])],history)
            a,b,c=report["history"][0]["revisions"]
            self.assertEqual([r["status"] for r in (a,b,c)],["DIAGNOSTIC_ONLY"]*3)
            self.assertEqual(b["lineage"],"SAME_REGISTRATION_PRESERVED_INPUTS")
            self.assertEqual(c["lineage"],"HISTORICAL_INPUTS_CHANGED")
            self.assertEqual(report["studies"][0],c)
            self.assertIn("HISTORICAL_INPUTS_CHANGED",render_monitor(report))
            self.assertIn("Proposed investigations",render_monitor(report))
            self.assertEqual(monitor(program,[("a",roots[2])])["history"][0]["revisions"][0]["status"],
                             "WORKSPACE_NOT_SUPPLIED")
            with self.assertRaises(ValueError):
                monitor(program,[("a",roots[2])],[("a","r2",roots[2])])
            program["withdrawals"]["W1"]={"endpoint":{"study":"a"}}
            withheld=monitor(program,[("a",roots[2])],history)
            self.assertTrue(all(r["status"]=="WITHDRAWAL_REVIEW_REQUIRED" and "forecast" not in r
                                for r in withheld["history"][0]["revisions"]))

    def test_reviewed_capture_append_and_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            prior, successor = parent/"prior", parent/"successor"
            for root in (prior, successor):
                root.mkdir()
                (root/"sources.json").write_text(json.dumps([
                    {"source_id":"SRC1"}, {"source_id":"SRC2"}]))
                (root/"evidence.json").write_text(json.dumps([
                    {"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                    {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]))
                (root/"lu_episodes.json").write_text("[]")
            r = reg()
            packet = dict(version=1,evidence_digest=evidence_fingerprint(prior),
                          registration=r,registration_digest=canonical_digest(r),
                          cohorts=[],analogs=[],series=[row(i) for i in range(9)])
            (prior/FILE).write_text(json.dumps(packet))
            sealed = seal_prediction(prior, packet, 8)
            header = ",".join(FIELDS)+"\n"
            capture = (header+"9,E1,8,10,9,M,E1,0,10,9,L,E2\n").encode()
            before = study_fingerprint(prior), study_fingerprint(successor)
            expected = canonical_digest(packet), evidence_fingerprint(successor)
            staged, receipt = stage(prior, successor, capture, *expected)
            self.assertEqual(staged["series"][:-1], packet["series"])
            self.assertEqual(receipt["candidate_packet_digest"], canonical_digest(staged))
            self.assertEqual(score_prediction(successor, staged, sealed, sealed["digest"])["status"],
                             "SCORED_LOCAL_RECEIPT")
            self.assertEqual(before, (study_fingerprint(prior), study_fingerprint(successor)))
            self.assertFalse((successor/FILE).exists())
            self.assertEqual(stage(prior, successor, capture, *expected), (staged, receipt))
            for malformed in (b"period\n9\n", capture+b"9,E1,8,10,9,M,E1,0,10,9,L,E2\n",
                              capture.replace(b",10,9,", b",,9,", 1)):
                with self.assertRaises(ValueError):
                    parse_capture(malformed)
            for bad in (capture.replace(b"9,E1,", b"8,E1,", 1),
                        capture.replace(b",L,E2", b",L,UNKNOWN")):
                with self.assertRaises(ValueError):
                    stage(prior, successor, bad, *expected)
            with self.assertRaises(ValueError):
                stage(prior, successor, capture, "wrong", expected[1])
            (successor/"sources.json").write_text(json.dumps([
                {"source_id":"SRC1","changed":True},{"source_id":"SRC2"}]))
            with self.assertRaisesRegex(ValueError,"registry changed"):
                stage(prior, successor, capture, expected[0], evidence_fingerprint(successor))

    def test_adaptive_transfer_routes_change_with_observations(self):
        rows = [cohort("LEAD","0"),cohort("CURRENT_NEED","1")]
        for entry, code in zip(rows,("PRESENT","ABSENT")):
            entry["codes"]={"principle":code}
        r = {**reg(),"comparison_dimensions":["principle"]}
        packet = dict(registration=r,cohorts=rows,analogs=[],series=[])
        result = {"forecast":forecasts(r,[],{"E1","E2"})}
        initial = proposals(packet,result)
        missing = next(a for a in initial if a["kind"]=="RECRUIT_COHORTS")
        self.assertEqual(missing["subject"]["groups"],["COMPARISON"])
        self.assertTrue(any(a["kind"]=="DISCOVER_ANALOG_DOMAINS" for a in initial))
        gate = {"state":"READY","next_phase":"C"}
        actions = route_actions(initial,gate)
        current = next(a for a in actions if a["action_id"]==missing["action_id"])
        self.assertEqual(select(actions,current["action_id"],current["approval_digest"])["external_calls"],0)
        self.assertTrue(all(a["disposition"]=="SUCCESSOR_OR_AUTHORIZED_POST_FREEZE"
                            for a in route_actions(initial,gate,True)))
        with self.assertRaises(ValueError):
            select(route_actions(initial,{"state":"HUMAN_REVIEW","next_phase":"C"}),
                   current["action_id"],current["approval_digest"])
        comparison = cohort("COMPARISON","2")
        comparison["codes"]={"principle":"UNKNOWN"}
        rows.append(comparison)
        updated = proposals(packet,result)
        self.assertFalse(any(a["kind"]=="RECRUIT_COHORTS" for a in updated))
        self.assertTrue(any(a["kind"]=="TEST_TRANSFER_BOUNDARY" for a in updated))
        self.assertTrue(any(a["kind"]=="RESOLVE_COHORT_CODE" for a in updated))
        with self.assertRaises(ValueError):
            select(route_actions(updated,gate),current["action_id"],current["approval_digest"])
        candidate = dict(domain_key="D", dimensions={
            key:dict(status="SUPPORTED",evidence_refs=["E1"]) for key in
            ("relationship","constraint_intensity","incentive","access","target_fit")})
        packet["analogs"]=[candidate]
        self.assertTrue(any(a["kind"]=="TEST_ANALOG_IN_TARGET" for a in proposals(packet,result)))
        candidate["dimensions"]["relationship"]["status"]="CONTRADICTED"
        rejected=proposals(packet,result)
        self.assertFalse(any(a["kind"]=="TEST_ANALOG_IN_TARGET" for a in rejected))
        self.assertTrue(any(a["kind"]=="DISCOVER_ANALOG_DOMAINS" for a in rejected))

    def test_transfer_cli_binds_revision_and_preserves_canonical_gate(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            fields = ("domain","target_market","what_to_understand","decision","innovation_altitude")
            brief = {key:"test" for key in fields}
            brief["brief_field_status"] = dict.fromkeys(fields,"USER_SUPPLIED")
            state = {"manifest.json":{"phase":"C"},"decision.json":brief,
                     "trends.json":[{}],"candidates.json":[{}],"search_log.json":[{}],
                     "evidence.json":[],"lu_episodes.json":[]}
            for name,value in state.items():
                (root/name).write_text(json.dumps(value))
            r = reg()
            packet = dict(version=1,evidence_digest=evidence_fingerprint(root),registration=r,
                          registration_digest=canonical_digest(r),cohorts=[],analogs=[],series=[])
            (root/FILE).write_text(json.dumps(packet))
            def cli(*args):
                return subprocess.run([sys.executable,str(ROOT/"lead-user-research/scripts/run_research.py"),
                                       "--workspace",str(root),*args],capture_output=True,text=True)
            proc = cli("status")
            self.assertEqual(proc.returncode,0,proc.stderr)
            status = json.loads(proc.stdout)
            self.assertEqual(status["next_phase"],"C")
            action = next(a for a in status["transfer_actions"] if a["kind"]=="RECRUIT_COHORTS")
            self.assertEqual(action["study_revision"],study_fingerprint(root))
            self.assertEqual(action["disposition"],"REVIEW_BOUNDED_PROPOSAL")
            before = study_fingerprint(root)
            args = ("transfer-followup","--action",action["action_id"],"--expected",action["approval_digest"])
            preview = cli(*args)
            self.assertEqual(preview.returncode,0,preview.stderr)
            self.assertEqual(json.loads(preview.stdout)["external_calls"],0)
            self.assertEqual(study_fingerprint(root),before)
            (root/"needs.json").write_text("[]")
            self.assertEqual(evidence_fingerprint(root),packet["evidence_digest"])
            self.assertNotEqual(cli(*args).returncode,0)
            fresh = json.loads(cli("status").stdout)
            current = next(a for a in fresh["transfer_actions"] if a["kind"]=="RECRUIT_COHORTS")
            self.assertEqual(current["action_id"],action["action_id"])
            self.assertNotEqual(current["approval_digest"],action["approval_digest"])
            (root/"freeze.json").write_text('{"status":"FROZEN"}')
            frozen = json.loads(cli("status").stdout)
            self.assertTrue(all(a["disposition"]=="SUCCESSOR_OR_AUTHORIZED_POST_FREEZE"
                                for a in frozen["transfer_actions"]))
            (root/FILE).write_text("{}")
            self.assertEqual(json.loads(cli("status").stdout)["transfer_actions"],[])

    def test_open_analog_probe_compiler_and_review_routes(self):
        terms = {"condition":"moisture exposure", "action":"seal enclosure",
                 "consequence":"prevent contamination", "extreme_constraint":"rapid temperature cycling"}
        plan = open_plan(terms)
        self.assertEqual(len(plan["routes"]),4)
        self.assertTrue(any(r["purpose"]=="REFUTATION" for r in plan["routes"]))
        self.assertTrue(any(r["path"]=="ATTRIBUTE_SPECIFIC" for r in plan["routes"]))
        with self.assertRaises(ValueError):
            open_plan({**terms,"domains":["seeded domain"]})
        with self.assertRaises(ValueError):
            open_plan({**terms,"action":"secret-value"},["secret-value"])
        source="https://example.org/report"
        review={"unreviewed_refs":[],"reviewer_kind":"MODEL",
                "judgments":[{"source_ref":source,"origin_ref":source,"stance":"CONTEXT_ONLY",
                              "observed_episode":False}]}
        dimensions={d:{"status":"UNKNOWN","reason":"Needs original observations","source_refs":[source]}
                    for d in ("relationship","constraint_intensity","incentive","access","target_fit")}
        candidate={"domain":"candidate found in source","relationship":"hypothesized mechanism",
                   "extremity":"higher exposure","break_condition":"different failure path","dimensions":dimensions}
        request={"review_digest":canonical_digest(review),"domains":[candidate]}
        result=domain_review(review,request)
        self.assertEqual(result["next_move"],"REVIEW_UNRESOLVED_DIMENSIONS")
        self.assertFalse(result["grade_promotion"])
        dimensions["relationship"]["status"]="SUPPORTED"
        with self.assertRaisesRegex(ValueError,"observed original"):
            domain_review(review,request)
        review["judgments"][0]["observed_episode"]=True
        request["review_digest"]=canonical_digest(review)
        for judgment in dimensions.values():
            judgment["status"]="SUPPORTED"
        self.assertEqual(domain_review(review,request)["next_move"],"PLAN_TARGET_BEHAVIOR_TEST")
        dimensions["relationship"]["status"]="CONTRADICTED"
        self.assertEqual(domain_review(review,request)["next_move"],"GENERATE_NEW_FUNCTIONAL_SEARCH")
        dimensions["relationship"]["source_refs"]=["https://example.org/unopened"]
        with self.assertRaises(ValueError):
            domain_review(review,request)
        with self.assertRaises(ValueError):
            domain_review(review,{**request,"review_digest":"wrong"})

    def test_observation_anchored_analog_routes_preserve_open_search_and_caps(self):
        terms = {"condition":"repetitive operations", "action":"count items",
                 "consequence":"lost place", "extreme_constraint":"frequent interruptions"}
        anchors = {"activity":"manual counting","failure":"lost place",
                   "exposure":"interruption","counterexample":"accurate final count"}
        broad = open_plan(terms)
        focused = open_plan({**terms,"evidence_anchors":anchors})
        self.assertEqual(len(focused["routes"]),len(broad["routes"]))
        self.assertEqual(focused["routes"][0],broad["routes"][0])
        self.assertEqual(focused["routes"][3],broad["routes"][3])
        self.assertEqual(focused["routes"][1]["query"],
                         "manual counting lost place interruption observed study")
        self.assertEqual(focused["routes"][2]["query"],
                         "manual counting accurate final count interruption observation")
        self.assertEqual(focused["routes"][2]["purpose"],"REFUTATION")
        for bad in ({**anchors,"domain":"medicine"}, {**anchors,"counterexample":"lost place"},
                    {**anchors,"failure":""}, {**anchors,"activity":"private-token"}):
            with self.assertRaises(ValueError):
                open_plan({**terms,"evidence_anchors":bad},["private-token"])

    def test_registered_diagnostic_arithmetic_and_missingness(self):
        cfg = dict(calibration_bins=2, drift_window=2, brier_deterioration=.1,
                   gain_deterioration=.1, bootstrap_block=2, bootstrap_draws=2000, seed=317)
        def sample(i,p,y,baseline=.5):
            return dict(origin=i, outcome=y, augmented=p, baseline=baseline,
                        augmented_loss=(p-y)**2, baseline_loss=(baseline-y)**2)
        rows = [sample(0,0,0),sample(1,.5,1),sample(2,1,0),sample(3,.5,0)]
        cal = calibration(rows,"augmented",2)
        self.assertEqual([b["n"] for b in cal["bins"]],[1,3])
        self.assertAlmostEqual(cal["binned_absolute_error"],.25)
        self.assertAlmostEqual(cal["signed_error"],.25)
        self.assertEqual(calibration([],"augmented",2)["binned_absolute_error"],None)
        report=drift(rows,cfg)
        self.assertEqual(report["status"],"REVIEW_DETERIORATION")
        self.assertAlmostEqual(report["brier_change"],.5)
        self.assertAlmostEqual(report["gain_change"],-.5)
        rows[-1]["origin"]=5
        self.assertEqual(drift(rows,cfg)["status"],"INCOMPLETE_CALENDAR_WINDOWS")
        self.assertIsNone(dependence_sensitivity(rows,cfg)["interval"])
        dense=[sample(i, .1 if i%3 else .9, i%2) for i in range(32)]
        out=dependence_sensitivity(dense,cfg)
        self.assertEqual(out["status"],"DESCRIPTIVE_INTERVAL")
        self.assertEqual(out,dependence_sensitivity(dense,cfg))
        self.assertLess(out["interval"][0],out["interval"][1])
        self.assertEqual(dependence_sensitivity(dense[1:],cfg)["n"],31)
        self.assertEqual(dependence_sensitivity(dense[:15]+dense[16:],cfg)["status"],
                         "NONCONTIGUOUS_SCORED_ORIGINS")
        self.assertEqual(dependence_sensitivity([sample(i,.5,i%2) for i in range(32)],cfg)["status"],
                         "DEGENERATE_GAIN")
        series=[row(i) for i in range(40) if i!=15]
        r={**reg(),"diagnostics":cfg}
        result=forecasts(r,series,{"E1","E2"})
        plain=forecasts(reg(),series,{"E1","E2"})
        self.assertEqual(result["scored"],plain["scored"])
        cov=result["diagnostics"]["coverage"]
        self.assertEqual(cov["missing_origin_periods"],1)
        self.assertEqual(cov["missing_historical_targets"],1)
        self.assertEqual(cov["future_targets"],1)
        self.assertEqual(result["diagnostics"]["dependence"]["status"],"NONCONTIGUOUS_SCORED_ORIGINS")
        for bad in ({"bootstrap_draws":1},{"drift_window":True},{"seed":-1},{"calibration_bins":21}):
            with self.assertRaises(ValueError):
                forecasts({**r,"diagnostics":{**cfg,**bad}},[],{"E1","E2"})

    def test_approved_export_batch_retains_capture_lineage(self):
        import hashlib
        with tempfile.TemporaryDirectory() as tmp:
            parent = Path(tmp)
            prior, successor, inbox = parent/"prior", parent/"successor", parent/"inbox"
            inbox.mkdir(mode=0o700)
            for root in (prior, successor):
                root.mkdir()
                (root/"sources.json").write_text(json.dumps([
                    {"source_id":"SRC1"}, {"source_id":"SRC2"}]))
                (root/"evidence.json").write_text(json.dumps([
                    {"evidence_id":"E1","evidence_basis":"EVENT_LOG","source_id":"SRC1"},
                    {"evidence_id":"E2","evidence_basis":"EVENT_LOG","source_id":"SRC2"}]))
                (root/"lu_episodes.json").write_text("[]")
            r = reg()
            packet = dict(version=1,evidence_digest=evidence_fingerprint(prior),
                          registration=r,registration_digest=canonical_digest(r),
                          cohorts=[],analogs=[],series=[row(i) for i in range(9)])
            (prior/FILE).write_text(json.dumps(packet))
            sealed = seal_prediction(prior,packet,8)
            header=",".join(FIELDS)+"\n"
            captures=[]
            for p in (9,10):
                name=f"period-{p}.csv"
                raw=(header+f"{p},E1,8,10,{p},M,E1,0,10,{p},L,E2\n").encode()
                (inbox/name).write_bytes(raw)
                captures.append({"filename":name,"sha256":hashlib.sha256(raw).hexdigest()})
            (inbox/"unapproved.csv").write_text("not a measurement")
            manifest={"schema":"lur-reviewed-export-batch-v1","prior_packet_digest":canonical_digest(packet),
                      "successor_evidence_digest":evidence_fingerprint(successor),"captures":captures}
            expected=canonical_digest(manifest)
            before=(study_fingerprint(prior),study_fingerprint(successor))
            candidate,receipt=stage_batch(prior,successor,inbox,manifest,expected)
            self.assertEqual(candidate["series"][:-2],packet["series"])
            self.assertEqual(receipt["appended_periods"],[9,10])
            self.assertEqual([c["sha256"] for c in receipt["captures"]],[c["sha256"] for c in captures])
            self.assertEqual(score_prediction(successor,candidate,sealed,sealed["digest"])["status"],
                             "SCORED_LOCAL_RECEIPT")
            self.assertEqual(before,(study_fingerprint(prior),study_fingerprint(successor)))
            self.assertFalse((successor/FILE).exists())
            with self.assertRaises(ValueError):
                collect_batch(inbox,manifest,"wrong")
            reversed_manifest={**manifest,"captures":list(reversed(captures))}
            with self.assertRaisesRegex(ValueError,"non-overlapping"):
                collect_batch(inbox,reversed_manifest,canonical_digest(reversed_manifest))
            traversal={**manifest,"captures":[{**captures[0],"filename":"../period-9.csv"}]}
            with self.assertRaises(ValueError):
                collect_batch(inbox,traversal,canonical_digest(traversal))
            (inbox/captures[0]["filename"]).write_text("changed")
            with self.assertRaisesRegex(ValueError,"checksum"):
                stage_batch(prior,successor,inbox,manifest,expected)

    def test_packaged_mirror(self):
        for rel in ("scripts/transfer_propagation.py","references/transfer-propagation.md","scripts/program_propagation.py","scripts/propagation_ingest.py","scripts/propagation_batch.py","scripts/transfer_followup.py","scripts/forecast_diagnostics.py","scripts/analog_discovery.py","prompts/phase-b-discover.md","scripts/next_research_move.py","scripts/run_research.py","scripts/research_program.py","references/cumulative-research.md"):
            self.assertEqual((ROOT/"lead-user-research"/rel).read_bytes(),
                             (ROOT/"skills"/"lead-user-research"/rel).read_bytes())


if __name__ == "__main__":
    unittest.main()
