import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_light_dna as m
import numpy as np
class LightDNA(unittest.TestCase):
 def test_shift(self):
  t=np.arange(0,400,2.);f=lambda x:np.sin(x/13)+.3*np.cos(x/7)
  q=np.c_[t,f(t-40)+.001*t];r=np.c_[t,f(t)]
  self.assertEqual(m.fit(q,r)[0]["lag_days"],40)
 def test_negatives(self):
  t=np.arange(0,400,2.);f=np.sin(t/13)+.3*np.cos(t/7)
  q=np.c_[t,f];a=np.c_[t,f+5];b=np.c_[t,np.cos(t/4)]
  v=m.compare(q,{"x":a,"y":b},{"x":0,"y":10})
  self.assertEqual(v["ranking"][0],"x");self.assertEqual(v["pairs"],195)
 def test_missing(self):
  t=np.arange(100.);a=np.c_[t,np.sin(t)]
  self.assertEqual(m.compare(a,{"a":a},{"a":1000})["status"],"HOLD_LOW_COMMON_SUPPORT")
 def test_constant(self):
  t=np.arange(100.);a=np.c_[t,np.ones(len(t))]
  self.assertEqual(m.compare(a,{"a":a},{"a":0})["status"],"HOLD_LOW_VARIANCE")
 def test_fingerprint(self):
  a=m.fingerprint(provenance={"source":"test"})
  self.assertEqual(a,m.fingerprint(provenance={"source":"test"}));self.assertIsNone(a["geometry"])
 def test_consistency(self):
  r=m.consistency(1,1.1,.05,.05,[[0,0],[1,0]],np.eye(2))
  self.assertAlmostEqual(r["redshift_chi2"],2);self.assertEqual(r["source_plane_chi2"],1)
 def test_unknown(self):
  self.assertIsNone(m.consistency(None,None,None,None)["redshift_chi2"])
