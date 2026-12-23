import unittest
import numpy as np

from engine.fractal import escape
from engine.fractal_zoom import native_window,native_pixels,START,END
from engine.fractal_story import orbit


class NativeFractalMath(unittest.TestCase):
    def test_window_covers_authorized_story(self):
        self.assertEqual(native_window(0),(START,3.25,256,'float64'))
        c,span,limit,precision=native_window(1)
        self.assertAlmostEqual(abs(c-END),0)
        self.assertAlmostEqual(3.25/span,406.25)
        self.assertEqual((limit,precision),(512,'float64'))
        seq=[native_window(i/1079) for i in range(1080)]
        self.assertTrue(all(a[1]>b[1] and a[2]<=b[2] for a,b in zip(seq,seq[1:])))
        self.assertTrue(all(abs(z[0]-END)<1e-15 for z in seq[238:]))
        self.assertEqual({state[3] for state in seq},{'float64'})
        for t in (-.01,1.001):
            with self.assertRaises(ValueError):native_window(t)

    def test_sample_coordinates_match_independent_reference(self):
        for u in (0,.217,.5,.87,1):
            center,span,limit,precision=native_window(u)
            size=29
            x=center.real+span*((np.arange(size)+.5)/size-.5)
            y=center.imag+span*(.5-(np.arange(size)+.5)/size)
            expected,_=escape(x[None,:]+1j*y[:,None],limit)
            counts,rgb=native_pixels(center,span,size,limit,precision)
            np.testing.assert_array_equal(counts,expected)
            self.assertEqual(rgb.shape,(size,size,3))
            np.testing.assert_array_equal(rgb[counts==0],np.broadcast_to([7,17,34],rgb[counts==0].shape))

    def test_boundary_counterexample_and_late_escape(self):
        got,_=escape(np.array([-2.+0j,.2501+0j]),512)
        np.testing.assert_array_equal(got,[0,312])
        got,_=escape(np.array([.2501+0j]),256)
        self.assertEqual(got[0],0)
        self.assertEqual(orbit(1j),[0,1j,-1+1j,-1j,-1+1j,-1j,-1+1j])
        self.assertEqual(orbit(1+1j),[0,1+1j,1+3j])
