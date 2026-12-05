import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_multimodal as m
import numpy as np
class Multimodal(unittest.TestCase):
 def test_rest(self):
  t=np.arange(400.);y=np.sin(t/10);e=np.full(len(t),.01)
  a=m.features(np.c_[t,y,e],0);b=m.features(np.c_[t*3+1000,y+5,e],2)
  self.assertLess(m.distance(a,b),1e-10)
 def test_noise(self):
  t=np.arange(400.);self.assertEqual(m.features(np.c_[t,t*0,np.ones(len(t))],0)["status"],"HOLD_NOISE_DOMINATED")
 def test_bad(self):
  with self.assertRaises(ValueError):m.features([[1,1,0]],0)
 def test_missing(self):
  a={"candidate":"a"};self.assertIsNone(m.admission(a,a)["candidate"])
 def test_conflict(self):
  a={"candidate":"a"};self.assertEqual(m.admission(a,a,spectral="CONFLICT")["status"],"REJECT_CONFLICT")
 def test_review(self):
  a={"candidate":"a"};r=m.admission(a,a,spectral="CONSISTENT",geometry="CONSISTENT");self.assertEqual(r["status"],"ELIGIBLE_FOR_REVIEW");self.assertFalse(r["identity_confirmed"])
 def test_disagree(self):
  self.assertEqual(m.admission({"candidate":"a"},{"candidate":"b"})["status"],"HOLD_TEMPORAL_INSTABILITY")
