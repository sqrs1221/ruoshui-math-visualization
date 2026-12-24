"""EP011 native relief: source parity, movie timing and subpixel camera aperture."""
import math
import unittest
import numpy as np
from engine.fractal_relief import END, TOTAL, camera, mesh_arrays, shot


class TestFractalRelief(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.arrays = {s: mesh_arrays(END,s) for s in (.008,.06)}

    def test_directed_escape_and_log_height(self):
        from decimal import Decimal as D, localcontext
        from engine.fractal_dyadic_witness import dyadic_radius
        from engine.qa_fractal_relief_heights import height_interval
        r=dyadic_radius(-2.,0.,256,256)
        self.assertEqual(height_interval(r,256),(D('.75'),D('.75')))
        for a,b,n,r2 in [(3,0,1,9),(-3,0,1,9),(1,1,2,10),(2,0,2,36)]:
            r=dyadic_radius(float(a),float(b),256,256);count=r[0]
            lo,hi=height_interval(r,256)
            self.assertEqual(count,n)
            with localcontext() as ctx:
                ctx.prec=100
                smooth=n+1-(D(r2).ln()/2).ln()/D(2).ln()
                actual=D('.75')*(1+smooth).ln()/D(257).ln()
            self.assertLessEqual(lo,actual)
            self.assertLessEqual(actual,hi)
            self.assertLess(hi-lo,D('1e-40'))

    def test_sheet_topology(self):
        for xyz,faces,_,meta in self.arrays.values():
            self.assertEqual(xyz.shape,(193**2,3))
            self.assertEqual(faces.shape,(2*192**2,3))
            np.testing.assert_array_equal(np.unique(faces),np.arange(len(xyz)))
            # Two distinct CCW triangles in each square, with the same shared diagonal.
            lower,upper = np.split(faces,2)
            np.testing.assert_array_equal(lower[:,0],upper[:,0])
            np.testing.assert_array_equal(lower[:,2],upper[:,1])
            np.testing.assert_array_equal(lower[:,1],lower[:,0]+1)
            np.testing.assert_array_equal(upper[:,2],lower[:,0]+193)
            np.testing.assert_array_equal(lower[:,2],lower[:,0]+194)
            xs=xyz[:,0].reshape(193,193); ys=xyz[:,1].reshape(193,193)
            np.testing.assert_allclose(xs[0],np.linspace(-2,2,193))
            np.testing.assert_allclose(ys[:,0],np.linspace(-2,2,193))
            self.assertTrue((xyz[:,2]>=0).all() and (xyz[:,2]<=.75).all())
            self.assertEqual(meta['vertices'],len(xyz))

    def test_independent_scalar_heights(self):
        # Scalar Python recurrence, no vectorized mask, multiple grid edges and islands.
        for span,(xyz,_,rgb,_) in self.arrays.items():
            for row,col in [(0,0),(0,192),(192,0),(192,192),(45,121),(96,96),(103,49),(160,100),(67,70)]:
                # np.linspace matching avoids testing different coordinates at the chaotic boundary.
                axis=np.linspace(-span/2,span/2,193)
                c=complex(END.real+axis[col], END.imag+axis[row]);z=0j
                for n in range(1,257):
                    z=z*z+c
                    if abs(z)>2:
                        smooth=n+1-math.log2(math.log(abs(z)))
                        break
                else: smooth=256
                expected=.75*min(1.,math.log1p(max(smooth,0))/math.log(257))
                idx=193*row+col
                self.assertAlmostEqual(xyz[idx,2],expected,places=7)
                if abs(z)<=2: np.testing.assert_array_equal(rgb[idx],[7,18,32])

    def test_finite_camera_intervals(self):
        self.assertEqual(TOTAL,540)
        plan=[shot(f) for f in range(TOTAL)]
        self.assertEqual([r[0] for r in plan],list(range(120))+list(range(1980,2400)))
        self.assertEqual([plan[i] for i in (0,119,120,299,300,539)],
                         [(0,0,.008,40,-22),(119,0,.008,63,6),(1980,4,.06,43,-16),
                          (2159,4,.06,55,9),(2160,5,.008,58,9),(2399,5,.008,40,-22)])
        for f in (-1,TOTAL,.5):
            with self.assertRaises(ValueError): shot(f)
        for lo,hi in ((0,120),(120,300),(300,540)):
            sign=1 if lo<300 else -1
            self.assertTrue(np.all(sign*np.diff([s[3] for s in plan[lo:hi]])>0))
            self.assertTrue(np.all(sign*np.diff([s[4] for s in plan[lo:hi]])>0))

    def test_orthographic_aperture(self):
        for f in (0,60,119,120,210,299,300,420,539):
            _,_,span,el,az=shot(f)
            xyz=self.arrays[span][0]
            focus,axes,side=camera(xyz,el,az)
            np.testing.assert_allclose(axes@axes.T,np.eye(3),atol=1e-14)
            self.assertAlmostEqual(np.linalg.det(axes),1.)
            screen=(xyz-focus)@axes[:2].T/side
            np.testing.assert_allclose(screen.max(axis=0),-screen.min(axis=0),atol=1e-14)
            self.assertAlmostEqual(abs(screen).max(),.962/2)
            # The focal plane is centered in screen space, not fixed at the origin.
            self.assertAlmostEqual(np.dot(focus,axes[2]),.35)


if __name__=='__main__': unittest.main()
