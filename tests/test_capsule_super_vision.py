import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import numpy as np
import topa_capsule_super_vision as m
class Vision(unittest.TestCase):
 def test_weights(self):
  model={k:np.zeros(s) for k,s in m.SHAPES.items()};r=m.pack(model,"W1",["a"*64]);self.assertEqual(m.unpack(r,"W1")["w"].shape,(25,24))
  r["payload"]["weights"]["w"][0][0]=1
  with self.assertRaises(ValueError):m.unpack(r,"W1")
 def test_crop(self):
  a=np.ones((256,256));a[0,0]=np.nan;v,box=m.finite_crop(a);self.assertTrue(np.isfinite(v).all())
 def test_missing(self):
  with self.assertRaises(ValueError):m.finite_crop(np.full((128,128),np.nan))
 def test_route(self):
  r=m.route({"a":{"unsupported_high_peaks":1,"nrmse":.1,"seconds":1},"b":{"unsupported_high_peaks":0,"nrmse":.2,"seconds":2}})
  self.assertEqual(r["method"],"b")
 def test_broad(self):
  w=np.linspace(4000,9000,5001);f=2*np.exp(-((w-6000)/18)**2);p=m.broad_peaks(w,f,np.ones(len(w)))
  self.assertTrue(any(abs(x["wavelength_angstrom"]-6000)<5 for x in p))
 def test_no_line(self):
  self.assertEqual(m.broad_peaks(np.arange(500.)+4000,np.zeros(500),np.ones(500)),[])
