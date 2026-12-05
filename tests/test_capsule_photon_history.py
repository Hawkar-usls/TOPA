import sys,unittest,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_photon_history as m
import numpy as np
class Photon(unittest.TestCase):
 def test_spectrum(self):
  r=m.spectral(5e-7,[2,1.5],[.1,.2],[.3,.4])
  self.assertAlmostEqual(r["observed_wavelength_m"],1.5e-6);self.assertAlmostEqual(r["direct_beam_survival"],math.exp(-1))
 def test_invalid(self):
  for args in [(1,[0],[0],[0]),(1,[1],[-1],[0]),(1,[1],[0],[])]:
   with self.assertRaises(ValueError):m.spectral(*args)
 def test_history(self):
  p=[{"mass_kg":1e30,"centre_rad":[0,0]}];d=[{"D":1e20,"from":[]},{"D":2e20,"from":[1e20]}]
  a=m.history([1e-7,0],p,d,{"sha256":"a"*64});b=m.history([1e-7,0],p,d,{"sha256":"a"*64})
  self.assertEqual(a["history_sha256"],b["history_sha256"]);self.assertFalse(a["unique_photon_path"])
 def test_unknown_spectrum(self):
  p=[{"mass_kg":0,"centre_rad":[0,0]}];d=[{"D":1,"from":[]},{"D":2,"from":[1]}]
  self.assertIsNone(m.history([.1,0],p,d,{"sha256":"b"*64})["spectral"])
 def test_weights(self):
  r=m.alternatives([{"id":"a","prediction":[1],"prior":1},{"id":"b","prediction":[1],"prior":3}],[1],[.1])
  self.assertAlmostEqual(r["models"][1]["conditional_weight"],.75);self.assertFalse(r["model_set_complete"])
 def test_bad_weight(self):
  with self.assertRaises(ValueError):m.alternatives([{"id":"x","prediction":[1],"prior":0}],[1],[1])
 def test_matched(self):
  t=np.arange(0,300,2.);a=np.zeros((len(t),9));a[:,0]=t;a[:,3]=np.sin(t/13);a[:,7]=np.sin((t-40)/13)
  r=m.matched_delay([a,a],40);self.assertLess(r["lag_rmse_mag"],1e-10);self.assertGreater(r["zero_rmse_mag"],.5)
  self.assertEqual(len(m.relative_history([a,a],40)),r["pairs_each"])
 def test_low_support(self):
  self.assertEqual(m.matched_delay([],40)["status"],"HOLD_LOW_SUPPORT")
