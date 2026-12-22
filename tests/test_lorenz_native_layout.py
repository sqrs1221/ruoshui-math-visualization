"""Pixel-safe areas for the native portrait delivery, not a device test."""
import unittest

from engine.lorenz_graphics import ink_receipt, text_ink


class NativeOverlayTests(unittest.TestCase):
    def test_exact_safe_bounds_are_allowed_and_one_pixel_outside_is_not(self):
        safe=(87,231,864,1497)
        self.assertEqual(ink_receipt({'brand':(393,1466,560,1494)},1080,1920)['safe_xyxy'],safe)
        for invalid in ((86,231,90,232),(863,231,865,232),
                        (87,230,90,232),(87,1496,90,1498),(87,300,87,301)):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(ValueError,'exceeds safe area'):
                ink_receipt({'caption':invalid},1080,1920)

    def test_formula_safe_width_and_collision(self):
        a=(100,400,836,566)
        ink_receipt({'formula':a,'title':(100,332,800,400)},1080,1920)
        with self.assertRaisesRegex(ValueError,'overlaps'):
            ink_receipt({'formula':a,'title':(100,332,800,401)},1080,1920)
        with self.assertRaisesRegex(ValueError,'95%'):
            ink_receipt({'formula':(100,400,839,566)},1080,1920)

    def test_ink_follows_anchor_for_cjk(self):
        l,t,r,b=text_ink('三千弱水杂谈',28,'mt')
        self.assertTrue(l<0<r and 0<=t<b<=30)
