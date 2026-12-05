import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"tools"))
import topa_capsule_gravity as m
import numpy as np
class Gravity(unittest.TestCase):
    def test_radius(self):
        pc=3.085677581491367e16
        self.assertAlmostEqual(m.einstein_radius(m.MSUN,4000*pc,8000*pc,4000*pc)/m.ARCSEC*1000,1.009,places=2)
    def test_ring(self):self.assertEqual(m.point_images(0,m.ARCSEC)["status"],"IDEAL_RING")
    def test_two(self):
        p=m.point_images(m.ARCSEC,m.ARCSEC)
        self.assertLess(p["theta_rad"][1],0);self.assertLess(p["signed_magnification"][1],0)
    def test_equation(self):self.assertLess(m.exam()["max_lens_equation_residual_einstein_units"],1e-11)
    def test_jacobian(self):
        e=m.ARCSEC;t=np.array([2*e,e]);h=e*1e-5
        a=np.column_stack([(m.map_source(t+v*h,e)-m.map_source(t-v*h,e))/(2*h) for v in np.eye(2)])
        np.testing.assert_allclose(a,m.jacobian_point(t,e),atol=1e-8)
    def test_sis(self):
        e=m.sis_radius(200000,2,1)
        np.testing.assert_allclose(m.map_source([[2*e,0]],e,"sis"),[[e,0]])
    def test_delay(self):self.assertGreater(m.point_delay_seconds(m.ARCSEC,m.ARCSEC,1e25,2e25,1e25),0)
    def test_invalid(self):
        with self.assertRaises(ValueError):m.einstein_radius(-1,1,1,1)
    def test_moments(self):
        y,x=np.indices((31,31));a=4+100*np.exp(-((x-15)**2+(y-15)**2)/8)
        r=m.stellar_moments(a);np.testing.assert_allclose(r["centroid_px"],[15,15],atol=.001)
        np.testing.assert_allclose(r["moment_sigma_px"],[2,2],atol=.01)
    def test_gate(self):self.assertFalse(m.evidence_gate(lens_mass_known=True)["lens_confirmed"])
