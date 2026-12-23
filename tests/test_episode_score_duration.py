import unittest
import numpy as np
from engine.lorenz_score import RATE, synthesize_cued


class EpisodeScoreDuration(unittest.TestCase):
    def test_exact_reveal_and_closing_on_40_second_timeline(self):
        samples, info = synthesize_cued(1980, 11033, duration_seconds=40, closing_seconds=39)
        self.assertEqual(samples.shape, (40*RATE, 2))
        self.assertEqual(info['cue_pcm_sample'], 33*RATE)
        self.assertEqual(info['closing_pcm_sample'], 39*RATE)
        self.assertEqual(info['closing_frame'], 39*60)
        self.assertTrue(np.isfinite(samples).all())
        self.assertTrue(np.all(samples[-1] == 0))

    def test_invalid_or_unresolved_ending(self):
        with self.assertRaises(ValueError):
            synthesize_cued(1980, duration_seconds=40, closing_seconds=40)
        with self.assertRaises(ValueError):
            synthesize_cued(38*60, duration_seconds=40, closing_seconds=39)


if __name__ == '__main__':
    unittest.main()
