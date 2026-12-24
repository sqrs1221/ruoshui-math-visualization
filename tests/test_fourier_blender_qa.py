"""Negative controls for independent periodic-shape and geometry checks."""
import tempfile
import unittest
from pathlib import Path

import numpy as np
from PIL import Image,ImageDraw
from engine.fourier import coefficients,outline
from engine.qa_fourier_blender import projections,sample_preflight,independent_samples,trace_probe,radical_bar


class IndependentFourierQA(unittest.TestCase):
    def test_closed_spline_matches_and_has_1024_distinct_periodic_samples(self):
        independent=independent_samples()
        np.testing.assert_allclose(independent,outline(),rtol=0,atol=3e-12)
        self.assertEqual(len(np.unique(independent)),1024)

    def test_rotated_sample_phase_fails_even_with_consistent_fft(self):
        z=np.roll(outline(),1); dc,k,c=coefficients(z)
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'coeffs.npz';np.savez(p,outline=z,center=dc,frequencies=k,coefficients=c)
            with self.assertRaisesRegex(ValueError,'wrong original outline'):sample_preflight(p)

    def test_camera_applies_tilt_and_height_with_screen_y_down(self):
        actual=projections(np.array([0j,1+1j]),.02,np.pi/6,[0,0],4.8)
        # 200 native pixels per scene unit, standard right-handed view.
        np.testing.assert_allclose(actual,[[475.2,958.],[675.2,958.-100*np.sqrt(3)]],atol=1e-12,rtol=0)

    def test_pixels_reject_prepainted_future_curve(self):
        f=240; phase=(f-180)/299
        k=np.array([1]);c=np.array([1+0j]); dc=0j
        angle=2*np.pi*np.arange(1025)/1024
        xy=projections(np.exp(1j*angle),.001,.14+.085*np.sin(2*np.pi*f/2700),[0,0],4.8)
        canvas=Image.new('RGBA',(1080,1920));d=ImageDraw.Draw(canvas)
        line=[tuple(v) for v in np.rint(xy).astype(int)]
        d.line(line[:int(1024*phase)+1],fill=(110,240,207,255),width=3)
        score=trace_probe(canvas,f,(dc,k,c),([0,0],4.8))
        self.assertEqual(score['premature_hits'],0)
        d.line(line,fill=(110,240,207,255),width=3)
        with self.assertRaisesRegex(ValueError,'too early'):trace_probe(canvas,f,(dc,k,c),([0,0],4.8))

    def test_missing_antialiased_radical_is_not_a_valid_formula(self):
        ref=np.zeros((65,261,3),np.uint8)
        ref[4,24:210]=135 # Thin bar may be below 145 displayed brightness.
        self.assertEqual(radical_bar(ref,ref)['readable_fraction'],1)
        missing=ref.copy();missing[4,24:62]=0
        with self.assertRaisesRegex(ValueError,'weak F04'):radical_bar(ref,missing)


if __name__=='__main__':unittest.main()
