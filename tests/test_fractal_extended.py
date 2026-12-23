import unittest
from unittest.mock import patch
from decimal import Decimal,localcontext
import math
import numpy as np
from engine.fractal_extended import kernel, pixels, sample_points
from engine.fractal_zoom import native_window, _escape_pixel

class NativeExtendedIteration(unittest.TestCase):
    def test_actual_capability_and_boundary(self):
        self.assertGreaterEqual(kernel()[1]['significand_bits'],64)
        np.testing.assert_array_equal(sample_points([-2,.2501,.2501],[0,0,0],[512,256,512]),[0,0,312])
        for size,cap in [(1,2),(1345,4),(4,0),(4,513)]:
            with self.assertRaises(ValueError):pixels(0j,1.,size,cap)
        with self.assertRaises(ValueError):pixels(complex(float('nan'),0),1.,4,4)
        with patch.dict('os.environ',NUMBA_NUM_THREADS='0'):
            with self.assertRaises(ValueError):pixels(0j,1.,4,4)
        with self.assertRaises(ValueError):sample_points([float('nan')],[0],[5])

    def test_known_deep_escapes_need_more_than_binary64(self):
        for f,x,y,plain,wide in [(1573,859,67,0,378),(1791,859,67,437,438),(1876,669,423,0,504)]:
            c,s,n,_=native_window((f-900)/1079)
            a=c.real+s*((x+.5)/1344-.5);b=c.imag-s*((y+.5)/1344-.5)
            self.assertEqual(_escape_pixel(a,b,n)[0],plain)
            self.assertEqual(sample_points([a],[b],[n])[0],wide)

    def test_rendered_colour_kernel_not_only_count_probes(self):
        c,s,n,_=native_window(.77); size=32; count,rgb=pixels(c,s,size,n)
        with localcontext() as ctx:
            ctx.prec=100
            for y,x in [(0,0),(6,13),(24,31),(20,20),(10,12)]:
                a=Decimal.from_float(c.real+s*((x+.5)/size-.5));b=Decimal.from_float(c.imag-s*((y+.5)/size-.5))
                u=v=Decimal(0);hit=0
                for i in range(1,n+1):
                    u,v=u*u-v*v+a,2*u*v+b
                    if u*u+v*v>4:hit=i;break
                self.assertEqual(count[y,x],hit)
                self.assertEqual(tuple(rgb[y,x])==(7,17,34),hit==0)
