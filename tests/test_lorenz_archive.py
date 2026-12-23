import unittest
import numpy as np
from engine.qa_lorenz_archive import cursor


class TestArchiveDistanceCursor(unittest.TestCase):
    def test_cursor_at_known_grid_point(self):
        rgb=np.zeros((640,360,3),dtype=np.uint8)
        # Final shot holds model time 35 and the graph cursor at its right edge.
        rgb[420:452,276]=(255,200,112)
        self.assertEqual(cursor(rgb,2699)['trajectory_sample'],7000)
        with self.assertRaises(ValueError):cursor(rgb,1259)

    def test_background_or_short_marker_does_not_pass(self):
        rgb=np.zeros((640,360,3),dtype=np.uint8)
        for color in [(255,255,255),(135,178,202),(0,0,0)]:
            rgb[420:452,154]=color
            with self.assertRaises(ValueError):cursor(rgb,1259)
        rgb[420:425,154]=(255,200,112)
        with self.assertRaises(ValueError):cursor(rgb,1259)

    def test_thin_rule_split_by_encoded_chroma_sampling(self):
        # Colours measured at frame 203 of the UHD archive after 360px decoding.
        # Neither pale column alone is required to retain the original ink hue.
        rgb=np.zeros((640,360,3),dtype=np.uint8)
        rgb[420:452,53]=(192,175,141)
        rgb[420:452,54]=(128,111,86)
        self.assertLess(abs(cursor(rgb,203)['observed_column']-53.632),1)
        rgb[420:452,53:55]=(160,158,155)
        with self.assertRaises(ValueError):cursor(rgb,203)
