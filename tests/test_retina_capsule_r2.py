import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_retina_capsule_r2 as m
import numpy as np
import cv2
class CapsuleR2(unittest.TestCase):
    def test_shift(self):
        a=np.random.default_rng(7).integers(0,255,(240,240),dtype=np.uint8)
        b=cv2.warpAffine(a,np.float32([[1,0,4],[0,1,3]]),(240,240))
        r=m.register_background(a,b)
        self.assertEqual(r["status"],"BACKGROUND_REGISTRATION_ONLY")
        H=np.array(r["matrix"]);np.testing.assert_allclose(H[:2,2],[4,3],atol=.3)
    def test_blank(self):
        a=np.zeros((100,100),np.uint8)
        self.assertTrue(m.register_background(a,a)["status"].startswith("UNKNOWN"))
    def test_proxy(self):
        f=np.zeros((80,80,3),np.uint8);f[10:15,10:15]=255;f[30:50,30:50]=[20,200,230]
        p=m.proxies(f);self.assertEqual(len(p["bright_neutral"]),1);self.assertEqual(len(p["yellow_region"]),1)
    def test_no_physical_gain(self):
        self.assertIsNone(m.motion_gain([],[],"BACKGROUND_REGISTRATION_ONLY","UNKNOWN")["gain"])
    def test_gate(self):
        self.assertEqual(m.geometry_gate(wcs_verified=True)["status"],"HOLD")
        self.assertFalse(m.geometry_gate(wcs_verified=True,psf_verified=True,independent=True,medium_known=True)["origin_authority"])
    def test_forecast(self):
        a=np.arange(12).reshape(6,2);self.assertEqual(m.forecast(a)["velocity"],[12.,13.])
    def test_exam(self):
        self.assertEqual(m.exam()["cases"],24);self.assertLess(m.exam()["nonidentifiability"],1e-12)
