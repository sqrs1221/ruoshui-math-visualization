import unittest
import numpy as np

from engine.fourier import coefficients,outline,reconstruct
from engine.fourier_story import SHOTS,GAIN,REVEAL,state,chain_at,growing_trace,residual_vectors


class FourierStoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.z=outline(); cls.center,cls.k,cls.c=coefficients(cls.z)

    def test_one_turn_before_cut(self):
        for fps in (30,60):
            for j,(a,b,*_) in enumerate(SHOTS):
                self.assertEqual((state(a*fps,fps)[0],state(a*fps,fps)[2]),(j,0))
                self.assertEqual((state(b*fps-1,fps)[0],state(b*fps-1,fps)[2]),(j,1))
            for f in (-1,45*fps):
                with self.assertRaises(ValueError): state(f,fps)
        self.assertEqual(state(REVEAL*60-1,60)[0],4)
        self.assertEqual(state(REVEAL*60,60)[0],5)

    def test_pen_meets_partial_trace_not_previous_vertex(self):
        for m in (1,5,20,64):
            grid=reconstruct(np.linspace(0,1,1025),self.center,self.k,self.c,m)
            for u in (0,.01237,.23456,.63835,.99999,1):
                chain=chain_at(self.center,self.k,self.c,m,u)
                tip=reconstruct(u,self.center,self.k,self.c,m)
                trace=growing_trace(grid,u,chain[-1])
                self.assertLess(abs(trace[-1]-tip),1e-12)
                np.testing.assert_allclose(np.abs(np.diff(chain)),np.abs(self.c[:m]),atol=1e-12)
                if 0<u<1: self.assertGreater(abs(trace[-2]-tip),1e-9)

    def test_signed_error_whiskers(self):
        approx=reconstruct(np.arange(1024)/1024,self.center,self.k,self.c,64)
        lines=residual_vectors(self.z,approx)
        self.assertEqual(lines.shape,(64,2))
        np.testing.assert_array_equal(lines[:,0],approx[::16])
        np.testing.assert_allclose(lines[:,1]-lines[:,0],GAIN*(self.z[::16]-approx[::16]),atol=1e-14)
        np.testing.assert_allclose(np.mean(abs(self.z-approx)**2),sum(abs(self.c[64:])**2),atol=1e-13)
        with self.assertRaises(ValueError): residual_vectors(self.z,approx[:-1])

    def test_negative_winding_counterrotates(self):
        t=np.arange(128)/128; center,k,c=coefficients(2-1j+.4*np.exp(-4j*np.pi*t))
        self.assertEqual(k[0],-2)
        for u in (.03125,.125,.2732):
            line=chain_at(center,k,c,1,u)
            self.assertLess(abs(line[-1]-(2-1j+.4*np.exp(-4j*np.pi*u))),1e-13)
