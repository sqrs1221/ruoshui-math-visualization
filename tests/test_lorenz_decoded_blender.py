import unittest
import numpy as np
from engine.qa_lorenz_blender_release import geometry_match


class GeometryMatchTest(unittest.TestCase):
    def test_compression_tolerated(self):
        a=np.zeros((36,64,3),np.uint8); a[9:28,12:33]=150
        corr,err=geometry_match(a,(a+2).astype(np.uint8))
        self.assertGreater(corr,.99); self.assertLess(err,2.1)

    def test_missing_shifted_and_wrong_geometry_rejected(self):
        a=np.zeros((36,64,3),np.uint8); a[9:28,12:33]=150
        for b in [np.zeros_like(a),np.roll(a,12,axis=1),np.full_like(a,230)]:
            with self.assertRaises(ValueError): geometry_match(a,b)
