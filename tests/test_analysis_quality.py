import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import analysis
import numpy as np

class AnalysisTests(unittest.TestCase):
    def test_zero_recall_has_nonzero_wilson_upper_bound(self):
        value=analysis.basic(np.zeros(100),np.zeros(100),1)
        self.assertEqual(value['tpr'],0)
        self.assertGreater(value['tpr_ci95_wilson'][1],.03)
        self.assertLess(value['tpr_ci95_wilson'][1],.04)

    def test_factorial_interaction_is_difference_of_review_differences(self):
        v=np.array([[.4],[.3],[.1],[.2]])
        self.assertAlmostEqual(float(analysis.contrasts(v)['interaction'][0]),.2)

    def test_auc_reversal_preserves_ties(self):
        h=np.array([0.,1.,2.]);a=np.array([0.,2.,4.])
        self.assertAlmostEqual(analysis.auc(h,a)+analysis.auc(-h,-a),1)

if __name__=='__main__':unittest.main()
