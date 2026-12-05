import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_async_dna as m
import numpy as np
class Async(unittest.TestCase):
 def test_shift(self):
  t=np.arange(0,1000,2.);y=np.sin(t/25)+.1*np.cos(t/4)
  a=m.features(np.c_[t,y]);b=m.features(np.c_[t+10000,y+10])
  self.assertLess(m.distance(a,b),1e-10)
 def test_support(self):self.assertEqual(m.features(np.c_[np.arange(10),np.arange(10)])["status"],"HOLD_EPOCHS")
 def test_calibration(self):
  r=m.calibrate([.1,.2,.3],[.8,.9,1]);self.assertEqual(r["calibration_false_accept"],0);self.assertEqual(r["calibration_false_reject"],0)
 def test_decide(self):
  q={"status":"FEATURES","vector":[0]*4};r={"status":"FEATURES","vector":[1]*4}
  self.assertEqual(m.decide(q,{"a":q,"b":r},.3)["candidate"],"a")
  self.assertEqual(m.decide(q,{"a":r,"b":r},.3)["status"],"ABSTAIN")
 def test_missing(self):self.assertEqual(m.decide({},{"a":{},"b":{}},.3)["status"],"HOLD_SUPPORT")
 def test_fusion(self):
  self.assertEqual(m.fusion("CONSISTENT")["status"],"HOLD_MISSING_EVIDENCE")
  self.assertEqual(m.fusion("CONSISTENT","CONFLICT","CONSISTENT")["status"],"CONFLICT")
  self.assertFalse(m.fusion("CONSISTENT","CONSISTENT","CONSISTENT")["identity_confirmed"])
