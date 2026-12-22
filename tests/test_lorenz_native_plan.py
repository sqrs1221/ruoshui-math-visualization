import tempfile
import unittest
from pathlib import Path

from engine.lorenz_native_plan import PLAN, PRIORITY, state


class NativePlanTests(unittest.TestCase):
    def test_plan_is_full_grid_without_gaps_or_repeats(self):
        self.assertEqual([i for _,a,b in PLAN for i in range(a,b)],list(range(2700)))
        self.assertEqual(set(PRIORITY),{x[0] for x in PLAN})
        self.assertEqual(len(PRIORITY),len(PLAN))

    def test_empty_workdir_does_not_claim_any_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            track=root/'track.npz'
            track.write_bytes(b'digest placeholder')
            self.assertFalse(any(x['sealed'] or x['checkpoint_records'] for x in state(root,track,1080)))
