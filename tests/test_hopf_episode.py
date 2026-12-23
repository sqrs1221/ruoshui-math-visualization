import unittest
from engine.qa_hopf_episode import cue_windows


class HopfEpisodeTests(unittest.TestCase):
    def test_uninterrupted_formula_windows_cover_every_frame(self):
        windows=cue_windows(60)
        self.assertEqual([f for f,_,_ in windows],[0,180,540,900,1260,1620])
        self.assertEqual([x for _,x,_ in windows],[5,1,2,3,4,5])
        self.assertEqual(windows[-1],(1620,5,2700))
        self.assertEqual(sum(b-a for a,_,b in windows),2700)
