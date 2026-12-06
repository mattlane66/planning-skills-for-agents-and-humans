import unittest
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "lead-user-research" / "scripts"))
from public_review import exact_records, review_outcome

A = "https://github.com/example/project/issues/1"
B = "https://github.com/example/project/issues/2"
C = "https://github.com/example/project/issues/3"
D = "sha256:" + "a" * 64
BASIS = {"basis_sha256": D, "originals": [{"source_ref": x, "origin_ref": x} for x in (A, B, C)]}


def row(ref, stance, observed=True):
    return {"source_ref": ref, "stance": stance, "observed_episode": observed,
            "reason": "A contextual reviewer judgment", "locator": "body, paragraph 2",
            "content_sha256": D, "decision_implication": "Reconsider the narrow hypothesis"}


def request(rows, **changes):
    return {"basis_sha256": D, "question": "When does the workaround fail?",
            "hypothesis": "The workaround is necessary", "reviewer_kind": "MODEL", "rows": rows, **changes}


class ReviewTests(unittest.TestCase):
    def test_exact_record_rejects_discovery_and_thread_only(self):
        state = {"routes": [{"route_id": 1, "query": "search"}, {"route_id": 2, "query": "record:" + A},
                            {"route_id": 3, "query": "thread:" + B}, {"route_id": 4, "query": "record:" + C}],
                 "leads": [{"lead_id": i, "primary_url": ref} for i, ref in enumerate((A, B, C))],
                 "attempts": [{"route_id": i, "status": "RETURNED", "lead_ids": ids}
                              for i, ids in ((1, [1]), (2, [0, 1]), (3, [1]), (4, [2]))]}
        self.assertEqual(set(exact_records(state)), {A, C})
        observations = {A: {"source_ref": A, "origin_ref": A, "reading": "EXACT_PUBLIC_RECORD"},
                        C: {"source_ref": C, "origin_ref": C, "reading": "LINKED_RECORD_METADATA"}}
        self.assertEqual(set(exact_records(state, observations)), {A})

    def test_contextual_refutation_changes_next_move_even_if_review_incomplete(self):
        result = review_outcome(BASIS, request([row(A, "CONTRADICTS")]))
        self.assertEqual(result["next_move"], "REASSESS_HYPOTHESIS")
        self.assertEqual(result["unreviewed_refs"], [B, C])
        self.assertFalse(result["grade_promotion"])
        self.assertFalse(result["human_approval"])
        self.assertEqual(result["decision_authority"], "HUMAN")

    def test_no_direct_counterexample_does_not_establish_hypothesis(self):
        result = review_outcome(BASIS, request([row(A, "SUPPORTS"), row(B, "CONTEXT_ONLY", False), row(C, "UNRELATED", False)]))
        self.assertEqual(result["next_move"], "SEEK_CONTEXTUAL_REFUTATION")
        result = review_outcome(BASIS, request([row(A, "CONTEXT_ONLY", False), row(B, "UNRELATED", False), row(C, "UNRELATED", False)]))
        self.assertEqual(result["next_move"], "REPAIR_SCOPE_OR_SEEK_FIELDWORK")
        self.assertEqual(review_outcome(BASIS, request([]))["next_move"], "REVIEW_REMAINING_ORIGINALS")

    def test_unavailable_and_shared_origin(self):
        shared = {**BASIS, "originals": [{"source_ref": x, "origin_ref": A} for x in (A, B, C)]}
        unavailable = {"source_ref": C, "stance": "UNAVAILABLE", "observed_episode": False, "reason": "No access"}
        result = review_outcome(shared, request([row(A, "SUPPORTS"), row(B, "SUPPORTS"), unavailable]))
        self.assertEqual(result["supporting_origins"], [A])
        self.assertEqual(result["next_move"], "RECOVER_OR_REPLACE_UNAVAILABLE_ORIGINALS")

    def test_typed_review_distinguishes_context_and_groups_copies(self):
        def observed(ref, stance):
            return {**row(ref, stance), "observation": {"kind": "MEASURED_STUDY",
                    "event": "Operators performed timed retrieval", "result": "Retrieval took 45 seconds"}}
        context = {**row(C, "CONTEXT_ONLY", False), "observation": {
                   "kind": "HYPOTHETICAL", "event": None, "result": None}}
        result = review_outcome(BASIS, request([observed(A, "SUPPORTS"), observed(B, "CONTRADICTS"), context]))
        groups = result["observation_selection"]["groups"]
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0]["source_refs"], [A, B])
        self.assertEqual(groups[0]["stances"], ["CONTRADICTS", "SUPPORTS"])
        self.assertTrue(groups[0]["shared_or_identical"])
        self.assertEqual(result["next_move"], "REASSESS_HYPOTHESIS")
        self.assertFalse(result["grade_promotion"])
        self.assertEqual(review_outcome(BASIS, request(result["judgments"])), result)
        self.assertNotIn("observation_selection", review_outcome(BASIS, request([row(A, "SUPPORTS")])))

    def test_typed_review_rejects_guidance_as_observation_and_incomplete_classification(self):
        valid = {**row(A, "SUPPORTS"), "observation": {"kind": "DIRECT_OBSERVATION",
                 "event": "Observed a count", "result": "Count restarted"}}
        for invalid in (
            [{**valid, "observation": {"kind": "GUIDANCE", "event": None, "result": None}}],
            [{**valid, "observation": {"kind": "DIRECT_OBSERVATION", "event": "UNKNOWN", "result": "Count restarted"}}],
            [valid, row(B, "CONTEXT_ONLY", False)],
            [{**row(A, "CONTEXT_ONLY", False), "observation": {"kind": "SECONDARY_REPORT", "event": "Reported event", "result": None}}],
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                review_outcome(BASIS, request(invalid))

    def test_discriminating_investigation_requires_rival_predictions_and_provenance(self):
        observed = {**row(A, "CONTRADICTS"), "observation": {"kind": "FIRST_PERSON_EPISODE",
                    "event": "Operator completed task without workaround", "result": "Task completed"}}
        context = {**row(B, "CONTEXT_ONLY", False), "observation": {"kind": "GUIDANCE", "event": None, "result": None}}
        other = {**row(C, "UNRELATED", False), "observation": {"kind": "UNCLEAR", "event": None, "result": None}}
        investigation = {"source_refs": [A], "gap": "Boundary of failure",
                         "hypothesis": "The workaround is necessary only under interruptions",
                         "rival": "The workaround is unnecessary even under interruptions",
                         "observation": "Compare observed interrupted tasks with and without workaround",
                         "if_hypothesis": "Without workaround interrupted tasks fail",
                         "if_rival": "Interrupted tasks finish without workaround",
                         "decision_effect": "Prioritize or reject interruption-specific intervention",
                         "route": "PUBLIC_SEARCH", "query_sha256": D}
        rows = [observed, context, other]
        result = review_outcome(BASIS, request(rows, investigation=investigation))
        self.assertEqual(result["investigation"], investigation)
        self.assertFalse(result["grade_promotion"])
        self.assertEqual(review_outcome(BASIS, request(result["judgments"], investigation=result["investigation"])), result)
        for patch in ({"source_refs": [B]}, {"source_refs": [C]}, {"hypothesis": "The workaround is necessary"},
                      {"if_rival": investigation["if_hypothesis"]}, {"rival": investigation["hypothesis"]},
                      {"route": "PERMISSIONED_OBSERVATION"}, {"query_sha256": None}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                review_outcome(BASIS, request(rows, investigation={**investigation, **patch}))
        with self.assertRaises(ValueError):
            review_outcome(BASIS, request([observed], investigation=investigation))
        fieldwork = {**investigation, "route": "PERMISSIONED_OBSERVATION", "query_sha256": None}
        self.assertEqual(review_outcome(BASIS, request(rows, investigation=fieldwork))["investigation"], fieldwork)

    def test_rejects_stale_unseen_duplicate_and_nonobserved_direct_claim(self):
        for packet in (request([], basis_sha256="stale"), request([row(A, "SUPPORTS", False)]),
                       request([row(A, "SUPPORTS"), row(A, "CONTEXT_ONLY")]), request([row("https://example.com", "SUPPORTS")]),
                       request([{**row(A, "SUPPORTS"), "locator": ""}]), request([], reviewer_kind="INDEPENDENT"),
                       request([row(A, "UNAVAILABLE", True)])):
            with self.subTest(packet=packet), self.assertRaises(ValueError):
                review_outcome(BASIS, packet)


if __name__ == "__main__":
    unittest.main()
