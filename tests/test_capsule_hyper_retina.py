import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_hyper_retina as m
import numpy as np
class Hyper(unittest.TestCase):
 def test_flat(self):
  a=np.ones((32,32));np.testing.assert_allclose(m.forward(a),1);np.testing.assert_allclose(m.inverse(m.forward(a)),1)
 def test_shape(self):
  a=np.arange(1024.).reshape(32,32);l=m.forward(a);self.assertEqual(l.shape,(16,16));self.assertEqual(m.inverse(l).shape,a.shape)
 def test_inverse(self):
  a=np.random.default_rng(56).normal(size=(32,32));l=m.forward(a)
  self.assertLess(np.linalg.norm(m.forward(m.inverse(l))-l),np.linalg.norm(m.forward(m.upsample(l))-l))
 def test_training(self):
  a=np.random.default_rng(1).normal(size=(32,32));r=m.benchmark([a],a.copy())
  self.assertEqual(len(r),5);self.assertFalse(r["mlp"]["new_measured_resolution"])
 def test_hallucination(self):
  a=np.zeros((32,32));b=a.copy();b[10,10]=100
  self.assertEqual(m.evaluate(a,m.forward(a),b)["unsupported_high_peaks"],1)
 def test_invalid(self):
  with self.assertRaises(ValueError):m.forward(np.ones((15,16)))
