import unittest

import numpy as np

from engine.fourier import coefficients, outline
from engine.fourier_scene_data import scene_data
from engine.fourier_story import chain_at, state


class FourierCameraTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z = outline()
        cls.dc, cls.freq, cls.coeff = coefficients(cls.z)
        cls.paths, cls.bars, cls.mid, cls.scale = scene_data(
            cls.z, cls.dc, cls.freq, cls.coeff, (1, 5, 20, 64), 1080, 1920, 60)

    def test_every_circle_envelope_inside_fixed_portrait_framing(self):
        # The genuine epicycle can extend well beyond the currently drawn trail.
        xhalf, yhalf = .66 * 1080/1920 * self.scale, .34 * self.scale
        for f in range(2220):
            _, shot, phase = state(f, 60)
            terms = shot[2]
            verts = chain_at(self.dc, self.freq, self.coeff, terms, phase)
            radius = np.abs(self.coeff[:terms])
            self.assertLessEqual(np.max(abs(verts[:-1].real-self.mid[0])+radius), xhalf)
            self.assertLessEqual(np.max(abs(verts[:-1].imag-self.mid[1])+radius), yhalf)

    def test_residual_endpoints_and_closure(self):
        idx = np.arange(0, 1024, 16)
        q = self.paths[64][idx]
        np.testing.assert_allclose(self.bars[:,0], q, atol=1e-14)
        np.testing.assert_allclose((self.bars[:,1]-q)/32, self.z[idx]-q, atol=1e-14)
        for m, path in self.paths.items():
            self.assertEqual(len(path), len(self.z)+1)
            self.assertAlmostEqual(abs(path[0]-path[-1]), 0, places=12)
            self.assertAlmostEqual(abs(path[0]-(self.dc+self.coeff[:m].sum())), 0, places=12)

    def test_same_native_framing_at_double_resolution(self):
        paths, bars, mid, scale = scene_data(self.z,self.dc,self.freq,self.coeff,
                                             (1,5,20,64),2160,3840,60)
        self.assertEqual(self.scale,scale)
        np.testing.assert_array_equal(mid,self.mid)
        np.testing.assert_array_equal(bars,self.bars)
        np.testing.assert_array_equal(paths[1],self.paths[1])
