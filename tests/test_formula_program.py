import unittest
from engine.qa_formula_program import cue_windows


class FormulaProgramWindowTests(unittest.TestCase):
    def test_three_real_changes_and_equal_holds_in_extended_prefix(self):
        rows=cue_windows(0,1260,60)
        self.assertEqual([(r['formula_id'],r['cue_frame'],r['hold_frames']) for r in rows],
                         [('F01',180,336),('F02',540,336),('F03',900,336)])
        self.assertTrue(all(r['minimum_hold_visible'] for r in rows))

    def test_partial_hold_is_listed_but_not_claimed(self):
        rows=cue_windows(895,90,60)
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['hold_frames'],61)
        self.assertFalse(rows[0]['minimum_hold_visible'])

    def test_no_fake_reentry_for_same_formula(self):
        self.assertEqual(cue_windows(33*30,12*30,30),[])
        with self.assertRaises(ValueError):
            cue_windows(44*60,120,60)
