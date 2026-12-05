import unittest
import numpy as np
from emob_netz.charging import step,history

class ChargingTests(unittest.TestCase):
    def test_grid_cap_preserves_session_and_energy(self):
        e=np.array([20.]);active=np.array([False]);home=np.array([True]);zero=np.zeros(1)
        e,a,p,u,r=step(e,active,zero,home,zero,60.,1.,.5,np.array([4.2]))
        self.assertAlmostEqual(e[0],20+.9*4.2*.25)
        self.assertTrue(a[0])
        # The start threshold has been crossed. An active charging session continues.
        e,a,p,u,r=step(np.array([35.]),a,zero,home,zero,60.,1.,.5,np.array([11.]))
        self.assertEqual(p[0],11)
    def test_no_energy_creation_after_insufficient_trip(self):
        d=np.array([[40.,0.,0.]])
        h=np.array([[False,True,True]])
        e,p,u=history(d,h,np.zeros_like(d),initial=.5)
        self.assertEqual(u[0,0],10)
        self.assertAlmostEqual(e[0,-1],4.95)
        self.assertAlmostEqual(e[0,-1]-e[0,0]+d.sum()-u.sum()-.9*p.sum()*.25,0)
    def test_external_offer_clipped_without_reset(self):
        e,a,p,u,r=step(np.array([59.]),np.array([False]),np.zeros(1),np.array([False]),np.array([10.]),60.,1.,1.,np.array([11.]))
        self.assertAlmostEqual(e[0],60)
        self.assertAlmostEqual(r[0],10-1/.9)
        self.assertEqual(p[0],0)
    def test_target_stop_and_unplug_clear_latch(self):
        e,a,p,u,r=step(np.array([47.9]),np.array([True]),np.zeros(1),np.array([True]),np.zeros(1),60.,.8,.5,np.array([11.]))
        self.assertAlmostEqual(e[0],48)
        self.assertFalse(a[0])
        self.assertAlmostEqual(p[0],.1/.9/.25)

if __name__=='__main__':unittest.main()
