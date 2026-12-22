"""Strict sampled crossing and the visible cue on the shared timeline."""
import unittest
import numpy as np
from scipy.integrate import solve_ivp
from engine.lorenz import DT, INITIAL, rhs, verify
from engine.lorenz_graphics import crossing_cue, first_sample_above_one
from engine.lorenz_timeline import frame_state


class CrossingCueTests(unittest.TestCase):
    def test_strict_and_missing(self):
        self.assertIsNone(first_sample_above_one([0.5, 1.0]))
        self.assertEqual(first_sample_above_one([0.5, 1.0, 1.1, 0.9, 1.2]), 2)

    def test_production_grid_and_visible_transition(self):
        _, distance, _ = verify()
        first = first_sample_above_one(distance)
        self.assertEqual(first, 4312)
        self.assertLessEqual(distance[first - 1], 1)
        self.assertGreater(distance[first], 1)
        for frame, on in ((1593, False), (1594, True), (1713, True), (1714, False)):
            shot, _, sample = frame_state(frame, 60, DT, len(distance))
            self.assertEqual(crossing_cue(shot, sample, first), on)
        self.assertFalse(crossing_cue(0, first, first))

    def test_dop853_crosschecks_first_sample_not_long_time_accuracy(self):
        grid = np.arange(4401) * DT
        paths = [solve_ivp(lambda _, y: rhs(y), (0, 22), q, t_eval=grid,
                           method='DOP853', rtol=2e-13, atol=2e-14) for q in INITIAL]
        self.assertTrue(all(p.success for p in paths))
        distance = np.linalg.norm(paths[0].y - paths[1].y, axis=0)
        self.assertEqual(first_sample_above_one(distance), 4312)
