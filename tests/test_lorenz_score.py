import unittest
import numpy as np

from engine.lorenz_score import cue_frame, synthesize, RATE
from engine.qa_lorenz_score import measure_cue, measure_outro


class LorenzKineticScoreTests(unittest.TestCase):
    @staticmethod
    def distance():
        d=np.ones(7001)
        d[4312:]=1.1
        return d

    def test_hit_uses_first_visible_strict_crossing(self):
        self.assertEqual(cue_frame(self.distance()),1594)
        with self.assertRaises(ValueError):
            cue_frame(np.ones(7001))

    def test_raw_mix_has_opening_and_synchronous_accent(self):
        data,meta=synthesize(self.distance())
        self.assertEqual(data.shape,(45*RATE,2))
        self.assertEqual(meta['cue_pcm_sample'],1275200)
        self.assertGreater(np.max(np.abs(data[:RATE//5])),.15)
        self.assertGreater(measure_cue(data,meta['cue_pcm_sample'])['increase_db'],12)
        self.assertEqual(meta['closing_frame'],2640)
        self.assertLess(measure_outro(data,meta['closing_pcm_sample'])['tail_ratio'],.12)

    def test_reject_invalid_audio_window(self):
        with self.assertRaises(ValueError):
            measure_cue(np.zeros(RATE),0)

    def test_incomplete_score_cannot_pass_outro(self):
        with self.assertRaisesRegex(ValueError,'45-second'):
            measure_outro(np.zeros(29*RATE),44*RATE)
