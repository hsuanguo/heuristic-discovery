import unittest
import numpy as np
from adaptive import estimate, weighted_fit
from eiv import estimate as eiv_estimate, mahal
from candidate import apply
from evaluate import score
class TestRound2(unittest.TestCase):
    def setUp(self):
        self.a=np.random.default_rng(42).uniform([0,0],[900,600],(100,2))
        self.q=np.linspace(.3,.9,len(self.a))
    def test_identity_selected_from_observations(self):
        H,k=eiv_estimate(self.a,self.a.copy(),self.q,713,return_meta=True)
        self.assertEqual(k,'identity')
        self.assertLess(score(H,np.eye(3),self.a),1e-8)
    def test_translation_selected(self):
        b=self.a+np.array([25.,-30.])
        H,k=eiv_estimate(self.a,b,self.q,713,return_meta=True)
        self.assertEqual(k,'translation')
        self.assertLess(np.max(np.abs(apply(H,self.a)-b)),1e-5)
    def test_wrong_homography_is_penalized(self):
        H=np.eye(3);H[0,2]=100
        self.assertAlmostEqual(score(H,np.eye(3),self.a),100)
        self.assertEqual(score(None,np.eye(3),self.a),1000)
    def test_eiv_nonnegative_and_scale_invariant(self):
        H=np.array([[1.03,.04,12],[-.02,1.1,10],[.0002,-.00015,1.]])
        b=apply(H,self.a)+.5
        e,d=mahal(H,self.a,b);e2,d2=mahal(7*H,self.a,b)
        np.testing.assert_allclose(e,e2,rtol=1e-8,atol=1e-9)
        np.testing.assert_allclose(d,d2,rtol=1e-8,atol=1e-9)
        self.assertTrue(np.isfinite(e).all() and (d>=0).all())
if __name__=='__main__':unittest.main()
