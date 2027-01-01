import unittest
import numpy as np
import benchmark as b
from candidate import w_dlt,apply,estimate
class Integrity(unittest.TestCase):
    def test_exact_homography(self):
        rng=np.random.default_rng(12)
        a=rng.uniform(0,300,(30,2));H=np.array([[1.1,.2,20.],[-.1,.9,-9.],[.0002,-.0001,1.]])
        c=apply(H,a)
        self.assertLess(b.error(w_dlt(a,c,np.ones(len(a))),a,c),1e-7)
        self.assertGreater(b.error(np.eye(3),a,c),10)
        self.assertEqual(b.error(None,a,c),1000)
        self.assertLess(b.error(estimate(a,c,np.ones(len(a)),713,variant="graph-only",scale=4),a,c),1e-3)
    def test_manual_points_removed(self):
        for name,a,c,q,ga,gc in b.dataset("dev"):
            if name.startswith("homogr/"):
                overlap=np.any((np.max(np.abs(a[:,None]-ga[None]),axis=2)<1e-5)&(np.max(np.abs(c[:,None]-gc[None]),axis=2)<1e-5))
                self.assertFalse(overlap,name)
    def test_disjoint_evd(self):
        self.assertFalse(set(b.EVD_DEV)&set(b.EVD_TEST))
if __name__=="__main__":unittest.main()
