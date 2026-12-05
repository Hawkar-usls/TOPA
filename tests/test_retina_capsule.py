import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_retina_capsule as m
import numpy as np
class Capsule(unittest.TestCase):
    def test_synthetic(self):
        r=m.synthetic_exam();self.assertEqual(r["passed"],48);self.assertFalse(r["real_observations_used"])
    def test_ambiguity(self):self.assertLess(m.ambiguity(),1e-12)
    def test_registration(self):
        a=np.array([[0,0],[1,0],[1,1],[0,1],[.5,.5]])
        b=a*2+3
        H,e=m.homography(a,b)
        self.assertLess(e,1e-6);np.testing.assert_allclose(m.register(a,H),b,atol=1e-6)
    def test_singular(self):
        with self.assertRaises(ValueError):m.register([[0,0]],np.zeros((3,3)))
    def test_no_motion(self):self.assertEqual(m.compete(np.zeros((6,2)),np.zeros((6,2)),3)["status"],"HOLD_NO_SOURCE_MOTION")
    def test_holdout_no_leak(self):
        s=np.arange(20).reshape(10,2);o=s*.3
        a=m.compete(s,o,6);o[6:]+=100;b=m.compete(s,o,6)
        self.assertEqual(a["fitted_gain"],b["fitted_gain"]);self.assertNotEqual(a["holdout_rmse"],b["holdout_rmse"])
    def test_segmentation(self):
        f=np.zeros((80,80,3),np.uint8);f[20:60,20:60]=[20,200,220]
        r=m.segmentation(f,[0,0,80,80]);self.assertEqual(r["status"],"MEASURED_IMAGE_ONLY");self.assertAlmostEqual(r["aspect"],1)
    def test_low_contrast(self):self.assertEqual(m.segmentation(np.zeros((80,80,3),np.uint8),[0,0,80,80])["status"],"UNKNOWN_LOW_CONTRAST")
