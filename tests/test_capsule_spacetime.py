import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_spacetime as m
from topa_capsule_gravity import einstein_radius,MSUN
import numpy as np
class Spacetime(unittest.TestCase):
    def test_weak(self):
        d=m.deflection(10000);self.assertLess(abs(d["deflection_rad"]/(4/d["impact_over_m"])-1),.001)
    def test_strong(self):
        self.assertGreater(m.deflection(3.01)["deflection_rad"],2*np.pi)
    def test_domain(self):
        for x in (3,2,float("nan")):
            with self.assertRaises(ValueError):m.deflection(x)
    def test_order(self):
        a=[r["deflection_rad"] for r in m.exam()["rays"]];self.assertTrue(all(x>y for x,y in zip(a,a[1:])))
    def test_mass(self):
        e=einstein_radius(MSUN,1e20,2e20,1e20)
        self.assertAlmostEqual(m.enclosed_mass(e,1e20,2e20,1e20)/MSUN,1)
    def test_degeneracy(self):
        t=np.array([1.,2.]);a=np.array([.8,1.6]);k=np.array([.5,.4])
        r=m.mass_sheet(t,a,k,.8)
        np.testing.assert_allclose(t-r["alpha"],.8*(t-a));self.assertEqual(r["delay_scale"],.8)
    def test_chromatic(self):
        self.assertEqual(m.chromatic([1,1],[.1,.1],[.1,.1])["chi2"],0)
        self.assertGreater(m.chromatic([1,2],[.1,.1],[0,0])["chi2"],10)
