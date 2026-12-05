import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_source_identity as m
class Identity(unittest.TestCase):
 def test_known(self):self.assertEqual(m.decide({"a":.9,"b":.3})["candidate"],"a")
 def test_unknown(self):self.assertEqual(m.decide({"a":.5,"b":.1})["status"],"ABSTAIN")
 def test_ambiguous(self):self.assertEqual(m.decide({"a":.95,"b":.94})["status"],"ABSTAIN")
 def test_single(self):self.assertEqual(m.decide({"a":.99})["status"],"HOLD_INSUFFICIENT_COMPARISON")
 def test_missing(self):self.assertEqual(m.decide({"a":.9,"b":None})["status"],"HOLD_INSUFFICIENT_COMPARISON")
 def test_spectrum(self):
  a=[[1e-6,1e-9],[2e-6,1e-9]];b=[[1.5e-6,1.5e-9],[3e-6,1.5e-9]]
  self.assertAlmostEqual(m.line_consistency(a,b,1,2)["chi2"],0)
 def test_spectrum_bad(self):
  with self.assertRaises(ValueError):m.line_consistency([[1,0]],[[1,1]],1,1)
 def test_exam(self):self.assertEqual(m.synthetic_exam()["correct"],100)
