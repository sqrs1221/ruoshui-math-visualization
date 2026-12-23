"""The 4K audit must reject a wrong projection and a reveal with no true error strokes."""
import tempfile
import unittest
from pathlib import Path

import numpy as np

from engine.frame_checkpoint import digest
from engine.qa_fourier_episode import frame_geometry, residual_pixels


class FourierNativeAuditTests(unittest.TestCase):
    def fixture(self, path, *, pixel_shift=0., corrupt_tip=False):
        w,h=2160,3840
        edges=[0,180,480,840,1320,2220,2520,2700]
        f=np.arange(2700)
        u=np.concatenate([np.linspace(0.,1.,b-a) for a,b in zip(edges,edges[1:])])
        tip=.08*np.exp(2j*np.pi*u)
        t=.14+.085*np.sin(2*np.pi*f/2700)
        xy=np.column_stack((.44*w+tip.real*h/24,
                            .5*h-(tip.imag*np.cos(t)+.02*np.sin(t))*h/24))
        bb=np.tile(np.array([700,1500,1300,2300]),(len(f),1))
        samples=np.exp(2j*np.pi*np.arange(1024)/1024)
        np.savez(path/'coefficients.npz',center=0j,frequencies=np.arange(1,65),
                 coefficients=np.r_[.08,np.zeros(63)],outline=samples)
        if corrupt_tip: tip[2220]+=.75
        xy[78,0]+=pixel_shift
        z=path/'frame_geometry.npz'
        np.savez(z,frame=f,shot=np.searchsorted(edges[1:],f,side='right'),tip_complex=tip,tip_xy=xy,
                 bead_center_xy=np.rint(xy).astype(int),alpha_bbox=bb,tilt=t)
        return dict(width=w,height=h,camera_xy=[0,0],camera_scale=12,
                    native_viewport_xyxy=[224,1096,1732,2576],frame_geometry_sha256=digest(z))

    def test_correct_analytic_pen(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            self.assertEqual(frame_geometry(p,self.fixture(p))['checked_frames'],2700)

    def test_cannot_shift_pen_one_pixel(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with self.assertRaisesRegex(ValueError,'camera projection'):
                frame_geometry(p,self.fixture(p,pixel_shift=1.))

    def test_cannot_mislabel_cut_endpoint(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)
            with self.assertRaisesRegex(ValueError,'computed endpoint'):
                frame_geometry(p,self.fixture(p,corrupt_tip=True))

    def test_black_cut_is_not_a_residual_reveal(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp);r=self.fixture(p);r['camera_scale']=1e6
            black=np.zeros((32,32,3),np.uint8)
            with self.assertRaisesRegex(ValueError,'discrepancies did not appear'):
                residual_pixels([black]*4,p/'coefficients.npz',(936,1904,968,1936),r)


if __name__=='__main__': unittest.main()
