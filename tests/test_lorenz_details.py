import unittest

import numpy as np

from engine.qa_lorenz_details import fraction_cover, fraction_reference, match_cue_waveform, verify_cue_coverage


class NativeDetailTests(unittest.TestCase):
    def test_lost_fraction_bar_fails_despite_other_ink(self):
        a=np.zeros((135,736),bool)
        a[:45,706:733]=True
        a[71:73,703:736]=True
        a[90:,706:733]=True
        groups=fraction_reference(a)
        self.assertEqual(fraction_cover(a,groups)['rule'],1)
        a[71:73,:]=False
        with self.assertRaisesRegex(ValueError,'stroke loss'):
            fraction_cover(a,groups)

    def test_cue_one_frame_early_or_late_is_rejected(self):
        verify_cue_coverage([0,0,120,121],2)
        for pixels in ([0,120,121,121],[0,0,0,121],[0,0,120,0]):
            with self.subTest(pixels=pixels), self.assertRaisesRegex(ValueError,'crossing label'):
                verify_cue_coverage(pixels,2)

    def test_actual_waveform_alignment_rejects_late_audio(self):
        rng=np.random.default_rng(30)
        source=rng.standard_normal((20000,2))
        reference=source[2000:16000]
        same=match_cue_waveform(source,reference,10000,8000)
        self.assertEqual(same['lag_samples'],0)
        late=np.roll(reference,160,axis=0)
        with self.assertRaisesRegex(ValueError,'late'):
            match_cue_waveform(source,late,10000,8000)
