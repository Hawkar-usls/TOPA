import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_relativistic as m
from topa_capsule_spacetime import deflection
from topa_capsule_gravity import MSUN,einstein_radius
import numpy as np
class Relativistic(unittest.TestCase):
 def test_schwarzschild(self):
  for r in (4,10,100,1000):
   for s in (-1,1):self.assertAlmostEqual(m.kerr_scatter(r,0,s)["deflection_rad"],deflection(r)["deflection_rad"],places=10)
 def test_spin_symmetry(self):
  self.assertAlmostEqual(m.kerr_scatter(10,.9,1)["deflection_rad"],m.kerr_scatter(10,-.9,-1)["deflection_rad"],places=10)
 def test_spin_difference(self):
  self.assertGreater(abs(m.kerr_scatter(5,.9,1)["deflection_rad"]-m.kerr_scatter(5,.9,-1)["deflection_rad"]),.01)
 def test_capture(self):
  with self.assertRaises(ValueError):m.kerr_scatter(2.5,0)
 def test_single(self):
  d=1e20;e=einstein_radius(MSUN,d,2*d,d)
  r=m.multi_plane([e,0],[{"mass_kg":MSUN,"centre_rad":[0,0]}],[{"D":d,"from":[]},{"D":2*d,"from":[d]}])
  np.testing.assert_allclose(r["source_rad"],[0,0],atol=1e-15)
 def test_two_zero(self):
  p=[{"mass_kg":0,"centre_rad":[0,0]}]*2
  r=m.multi_plane([.001,.002],p,[{"D":1,"from":[]},{"D":2,"from":[1]},{"D":3,"from":[2,1]}])
  np.testing.assert_allclose(r["source_rad"],[.001,.002])
 def test_two_nonzero(self):
  d=1e20;p=[{"mass_kg":MSUN,"centre_rad":[0,0]},{"mass_kg":MSUN,"centre_rad":[0,1e-8]}]
  t=np.array([2e-8,0.]);a=4*m.G*MSUN/(m.C*m.C*d)*t/(t@t);q=t-a/2;v=q-np.array([0,1e-8]);b=4*m.G*MSUN/(m.C*m.C*2*d)*v/(v@v)
  r=m.multi_plane(t,p,[{"D":d,"from":[]},{"D":2*d,"from":[d]},{"D":3*d,"from":[2*d,d]}])
  np.testing.assert_allclose(r["source_rad"],t-2*a/3-b/3,rtol=1e-12)
 def test_mass(self):
  r=m.surface_mass([1,.5],1e20,2e20,1e20);self.assertEqual(r["dark_matter_identity"],"HOLD");self.assertAlmostEqual(r["projected_kg_m2"][0],2*r["projected_kg_m2"][1])
