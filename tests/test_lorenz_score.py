import unittest
from unittest.mock import patch
import numpy as np

from engine.lorenz_score import cue_frame, synthesize, RATE
from engine.qa_lorenz_score import audit, measure_cue, measure_outro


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

    def test_excerpt_checks_local_cue_but_not_missing_outro_or_program_loudness(self):
        distance=self.distance()
        audio,meta=synthesize(distance)
        first,end=1530,1680
        audio=audio[first*800:end*800]
        with patch('engine.qa_lorenz_score.loudness',return_value={'lufs_i':-17.,'dbtp':-1.2}), \
             patch('engine.qa_lorenz_score.pcm',return_value=audio), \
             patch('engine.qa_lorenz_score.proxy_pcm',return_value=audio.mean(axis=1)):
            report=audit('unused',meta,distance,first_frame=first)
            self.assertEqual(report['local_cue_sample'],(1594-first)*800)
            self.assertEqual(report['program_loudness_gate'],'NOT_APPLICABLE_TO_EXCERPT')
            self.assertNotIn('outro',report)
            with self.assertRaisesRegex(ValueError,'frame zero'):
                audit('unused',meta,distance,first_frame=first,full=True)

    def test_silent_post_hit_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'silent'):
            measure_cue(np.zeros(RATE),RATE//2)

    def test_tail_section_keeps_absolute_close_sample_and_measures_local_pcm(self):
        data, meta=synthesize(self.distance())
        full=measure_outro(data,meta['closing_pcm_sample'])
        section=measure_outro(data[43*RATE:],meta['closing_pcm_sample'],first_frame=43*60)
        for key in ('tail_ratio','increase_db','ending_sample'):
            self.assertEqual(section[key],full[key])
        self.assertEqual(section['excerpt_first_sample'],43*RATE)
