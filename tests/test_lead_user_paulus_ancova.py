import unittest
import itertools
import math
import sys
from pathlib import Path
# Also runnable from the repository's tests directory.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'lead-user-research' / 'scripts'))
from paulus_ancova import paulus_wtp_ancova


def packet():
    # Balanced 2x2x2 with orthogonal residual e. y=20+4g+3z+2e.
    return {"operation":"paulus_wtp_ancova", "category":"A", "complete_case_attested":True,
            "control_names":["z"], "rows":[{"evaluator_id": str(i), "group":"UPPER" if g else "LOWER",
            "controls":{"z":z}, "wtp_eur":20+4*g+3*z+2*e} for i,(g,z,e) in enumerate(itertools.product([0,1],[-1,1],[-1,1]))]}


class ANCOVATests(unittest.TestCase):
    def setUp(self):
        try:
            import scipy.stats  # noqa: F401
        except ImportError:
            self.skipTest("SciPy is required")

    def test_exact_orthogonal_sums(self):
        r=paulus_wtp_ancova(packet())
        self.assertAlmostEqual(r['adjusted_upper_minus_lower_eur'],4)
        self.assertAlmostEqual(r['sse']['full'],32)
        self.assertAlmostEqual(r['sse']['without_group'],64)
        self.assertAlmostEqual(r['sse']['intercept_only'],136)
        self.assertEqual(r['group_test']['numerator_df'],1)
        self.assertEqual(r['omnibus_test']['numerator_df'],2)
        self.assertEqual(r['group_test']['denominator_df'],5)
        self.assertAlmostEqual(r['group_test']['f'],5)
        self.assertAlmostEqual(r['omnibus_test']['f'],8.125)
        self.assertAlmostEqual(r['standard_error_eur'],math.sqrt(3.2))
        self.assertAlmostEqual(r['group_test']['f'],(r['adjusted_upper_minus_lower_eur']/r['standard_error_eur'])**2)
        self.assertAlmostEqual(r['group_test']['p_value'],0.0755868184216124)

    def test_confounding_and_control_scale(self):
        req=packet()
        for row in req['rows']:
            row['controls']['z'] += 2*(row['group']=='UPPER')
            row['wtp_eur'] += 6*(row['group']=='UPPER')
        r=paulus_wtp_ancova(req)
        self.assertAlmostEqual(r['adjusted_upper_minus_lower_eur'],4)
        self.assertAlmostEqual(r['group_summary']['UPPER']['mean_wtp_eur']-r['group_summary']['LOWER']['mean_wtp_eur'],10)
        for row in req['rows']:
            row['controls']['z'] *= -100
        changed=paulus_wtp_ancova(req)
        self.assertAlmostEqual(changed['group_test']['f'],r['group_test']['f'])
        self.assertAlmostEqual(changed['adjusted_upper_minus_lower_eur'],4)

    def test_rejects_bad_design(self):
        for edit in ('duplicate','constant','collinear','perfect','missing','nan','all_one','unattested'):
            req=packet(); rows=req['rows']
            if edit=='duplicate': rows[1]['evaluator_id']=rows[0]['evaluator_id']
            elif edit=='constant':
                for r in rows:r['controls']['z']=1
            elif edit=='collinear':
                for r in rows:r['controls']['z']=int(r['group']=='UPPER')
            elif edit=='perfect':
                for r in rows:r['wtp_eur']=20+4*(r['group']=='UPPER')+3*r['controls']['z']
            elif edit=='missing':rows[0]['controls']={}
            elif edit=='nan':rows[0]['wtp_eur']=float('nan')
            elif edit=='all_one':
                for r in rows:r['group']='LOWER'
            else:req['complete_case_attested']=False
            with self.subTest(edit=edit), self.assertRaises(ValueError):paulus_wtp_ancova(req)

if __name__=='__main__':unittest.main()
