import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"lead-user-research"/"scripts"))
from paper_procedures import pyramiding_replay, innovation_filter, indexed_interest, reflective_measurement


class PaperProceduresTests(unittest.TestCase):
    def test_pyramiding_all_targets(self):
        r=pyramiding_replay({"referrals":{"a":"a","b":"b"},"targets":["a","b"],"draws":100,"seed":7})
        self.assertEqual(r["mean_unique_contacts"],1)
        self.assertEqual(r["ratio_to_full_screening"],.5)
    def test_pyramiding_cycles_and_confirmation(self):
        r=pyramiding_replay({"referrals":{"a":"b","b":"a","c":"a"},"targets":["c"],"draws":100,"seed":7})
        self.assertLessEqual(r["mean_unique_contacts"],3)
        self.assertEqual(r["confirmation_fraction"],1)
        self.assertEqual(r["sequential_random_expected_contacts"],2)
    def test_filter(self):
        r=innovation_filter({"innovation_terms":["built","designed"],"max_token_gap":2,"rows":[
            {"id":"a","text":"I built an adapter."},{"id":"b","text":"They built it. I saw it."},
            {"id":"c","text":"Nothing relevant."}]})
        self.assertEqual(r["innovation_concept_ids"],["a","b"])
        self.assertEqual(r["first_person_innovation_ids"],["a"])
    def test_index(self):
        r=indexed_interest({"rows":[{"term":"x","period":"t","comparison_id":"q","index":5,"benchmark_index":10,"posts":2}]})
        self.assertEqual(r["rows"][0]["relative_search_index"],.5)
    def test_reflective(self):
        r=reflective_measurement({"loadings":{"f":[.8,.8]}})["facets"]["f"]
        self.assertAlmostEqual(r["ave"],.64)
        self.assertAlmostEqual(r["composite_reliability"],2.56/3.28)
