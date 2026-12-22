import unittest

from PIL import Image, ImageDraw
from engine.manim_formula_asset import check_glyph_masks, brand_formula_ink


class FormulaGlyphMaskTests(unittest.TestCase):
    def test_accept_matching_visible_shapes(self):
        mask=Image.new('L',(40,20),0)
        ImageDraw.Draw(mask).rectangle((3,5,36,13),fill=255)
        self.assertEqual(check_glyph_masks(mask,mask),(1,0,1))

    def test_reject_lost_strokes_or_aspect(self):
        mask=Image.new('L',(40,20),255)
        altered=mask.copy()
        ImageDraw.Draw(altered).rectangle((13,0,27,19),fill=0)
        for candidate in (altered,Image.new('L',mask.size),Image.new('L',(40,25),255)):
            with self.assertRaisesRegex(ValueError,'glyph comparison failed'):
                check_glyph_masks(mask,candidate)

    def test_fraction_rule_alpha_gets_bright_brand_ink(self):
        alpha=Image.new('L',(40,20),0)
        ImageDraw.Draw(alpha).line((1,10,38,10), fill=200)
        layer=brand_formula_ink(alpha)
        self.assertEqual(layer.getpixel((10,10)),(240,244,255,200))
        self.assertEqual(layer.getpixel((10,9))[3],0)
