import unittest
from engine.lorenz_formula_timeline import formula_fade_index


class FormulaFadeTimingTests(unittest.TestCase):
    def test_cut_fades_on_global_time_and_keeps_completed_formula(self):
        self.assertIsNone(formula_fade_index(539,60,1))
        self.assertEqual(formula_fade_index(540,60,2),0)
        self.assertEqual(formula_fade_index(563,60,2),23)
        self.assertIsNone(formula_fade_index(564,60,2))
        self.assertEqual(formula_fade_index(270,30,2),0)
        self.assertIsNone(formula_fade_index(282,30,2))

    def test_opening_and_repeated_formula_dont_reenter(self):
        self.assertIsNone(formula_fade_index(0,60,0))
        self.assertIsNone(formula_fade_index(33*60,60,4))
        self.assertIsNone(formula_fade_index(42*60,60,5))
        with self.assertRaises(ValueError):
            formula_fade_index(539,60,2)
