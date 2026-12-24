"""Targeted integration tests using an actual sensitive point, not a toy palette."""
import json
import tempfile
import unittest
from pathlib import Path
from engine.frame_checkpoint import atomic_json
from engine.fractal_certified_cache import N, repair_one, scan, sha
from engine.fractal_panel_cache import panel
from engine.fractal_dyadic_witness import dyadic_escape, enclose_pixel

class PrecisionRepairTests(unittest.TestCase):
    def test_rgb_gate_catches_agreeing_but_incorrect_escape_counts(self):
        # At f1461 both finite-precision kernels return 389. Their colours
        # differ, so the union screen must retain a point whose true count is 390.
        with tempfile.TemporaryDirectory() as tm:
            t=Path(tm); j=561; row,_=panel(j,N,t/'base',extended=True)
            scan(t/'base',t/'screen',j,j+1)
            record=json.loads((t/'screen'/'0561.json').read_text())
            hits=[v for v in record['cases'] if v[:2]==[102,229]]
            self.assertEqual([v[2:4] for v in hits],[[389,389]])
            self.assertEqual(enclose_pixel(row,102,229),(390,3917,[252,214,152]))

    def test_dyadic_oracle_uses_strict_threshold_and_finite_budget(self):
        self.assertEqual(dyadic_escape(-2.,0.,512),0)
        self.assertEqual(dyadic_escape(.2501,0.,256),0)
        self.assertEqual(dyadic_escape(.2501,0.,512),312)

    def test_missing_base_not_generated(self):
        with tempfile.TemporaryDirectory() as t:
            root=Path(t)
            with self.assertRaises(FileNotFoundError):scan(root/'base',root/'audit',0,1)
            self.assertFalse((root/'base').exists())

    def test_certified_step_and_rgb_change_is_signed_and_replayable(self):
        with tempfile.TemporaryDirectory() as tmp:
            t=Path(tmp); base=t/'base';audit=t/'audit';dest=t/'dest'
            j=820; src=base/'672-extended'/'0820.panel'
            row,raw=panel(j,N,base,extended=True)
            self.assertEqual(raw[240,410].tolist(),[7,17,34])
            base_hash=sha(src.read_bytes())
            # Use a one-point input to test repair logic, not to claim a frame scan.
            inp=dict(frame=1720,base_panel_sha256=base_hash,base_rgb_sha256=sha(memoryview(raw)),
                     checked=1,cases=[[410,240,352,0,[7,17,34]]])
            (audit/'screen').mkdir(parents=True)
            atomic_json(audit/'screen'/'0820.json',inp)
            with self.assertRaises(ValueError):repair_one(j,base,audit,base)
            repair_one(j,base,audit,dest)
            r,new=panel(j,N,dest,extended=True)
            self.assertEqual(new[240,410].tolist(),[253,222,166])
            self.assertEqual(r['basis_panel_sha256'],base_hash)
            self.assertEqual(sha(src.read_bytes()),base_hash)
            detail=json.loads((audit/'records'/'0820.json').read_text())
            self.assertEqual(enclose_pixel(row,410,240),(431,3983,[253,222,166]))
            self.assertEqual(detail['corrections'][0]['count'],431)
            self.assertEqual(detail['corrections'][0]['palette_index'],3983)
            self.assertEqual(detail['rgb_sha256'],sha(memoryview(new)))
            inp['base_panel_sha256']='0'*64;atomic_json(audit/'screen'/'0820.json',inp)
            with self.assertRaises(ValueError):repair_one(j,base,audit,dest)
