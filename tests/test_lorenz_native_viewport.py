"""Projection invariants for cropping a parallel VTK camera at native pitch."""
import unittest

from engine.lorenz_preview import native_window


class NativeViewportTests(unittest.TestCase):
    def test_identity_frustum(self):
        x, y, scale = native_window(1080, 1920, (0, 0, 1080, 1920), .12, -.01)
        self.assertAlmostEqual(x, .12)
        self.assertAlmostEqual(y, -.01)
        self.assertEqual(scale, 1.)

    def test_crop_projects_to_same_portrait_pixel(self):
        for w, h, box in ((1080, 1920, (72,550,880,1204)),
                          (2160, 3840, (144,1100,1760,2408)),
                          (1080, 1920, (100,300,721,1511))):
            l, t, r, b = box
            x, y, scale = native_window(w, h, box, .12, -.01)
            for dx, dy in ((0,0), (1.17,-.77), (-.8,1.04)):
                pixels_per_unit = h / (2*3.)
                cropped_pitch = (b-t) / (2*3.*scale)
                self.assertAlmostEqual(pixels_per_unit, cropped_pitch)
                self.assertAlmostEqual((1-.12)*w/2 + dx*pixels_per_unit,
                                       l+(1-x)*(r-l)/2 + dx*cropped_pitch)
                self.assertAlmostEqual((1-.01)*h/2 - dy*pixels_per_unit,
                                       t+(1+y)*(b-t)/2 - dy*cropped_pitch)

    def test_invalid_frustum(self):
        for box in ((-1,5,300,1000), (10,10,10,1000), (0,0,1081,1920),
                    (0,200,1080,100), (0,0,1080,1921)):
            with self.subTest(box=box), self.assertRaises(ValueError):
                native_window(1080, 1920, box, .12, -.01)
