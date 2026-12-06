import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_spectral as m
import numpy as np
class Spectral(unittest.TestCase):
 def test_peaks(self):
  w=np.linspace(4000,9000,5001);f=sum(20*np.exp(-((w-x)/2)**2) for x in (4862.68,5008.24,6564.61))
  self.assertEqual(len(m.spectral_peaks(w,f,np.ones(len(w)))),3)
 def test_redshift(self):
  p=[{"wavelength_angstrom":x*1.5} for x in (3727.42,4862.68,5008.24,6564.61)]
  self.assertAlmostEqual(m.redshift(p)["alternatives"][0]["z"],.5,places=6)
 def test_hold(self):self.assertEqual(m.redshift([])["status"],"HOLD_LINES")
 def test_flat(self):
  a=np.ones((20,20));b=m.upsample(a,4);r=m.audit(a,b,4)
  self.assertEqual(b.shape,(80,80));self.assertEqual(r["roundtrip_nrmse"],0)
 def test_flux(self):
  a=np.random.default_rng(55).random((30,40));r=m.audit(a,m.upsample(a),2)
  self.assertLess(r["integrated_signal_relative_error"],1e-12);self.assertFalse(r["scientific_resolution_increased"])
 def test_hallucination(self):
  a=np.zeros((8,8));b=np.ones((16,16));self.assertGreater(m.audit(a,b,2)["roundtrip_nrmse"],1)
