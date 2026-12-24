"""Fail-closed timeline, native-field precision, geometry and soundtrack source gates."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from engine.compose_fractal_blender import GLB,INTERVALS,job_check,local_frame,original_score,precision_plan
from engine.fractal_panel_cache import panel


class NativeBlenderTimeline(unittest.TestCase):
    def test_source_timeline(self):
        local=[local_frame(f) for a,b in INTERVALS for f in range(a,b)]
        self.assertEqual(local,list(range(540)))
        for f in (-1,120,1979,2400):
            with self.assertRaises(ValueError):local_frame(f)

    def test_audio_requires_explicit_right_track(self):
        self.assertEqual(original_score(None),(None,None))
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'unrelated.wav';p.write_bytes(b'unrelated')
            with self.assertRaisesRegex(ValueError,'original EP011'):original_score(p)

    def test_job_binds_exact_native_sources(self):
        glb,probe=Path('sphere.glb'),Path('probe.png')
        hashes={k:('a'*64) for k in ['fractal.py','fractal_relief.py','blender_fractal_relief.py','probe.png','probe.json']}
        hashes['sphere.glb']=GLB
        job=dict(width=1080,height=1920,fps=60,start=0,stop=540,samples=8,alpha='straight',engine='CYCLES',
                  global_intervals=INTERVALS,sources=hashes)
        with patch('engine.compose_fractal_blender.digest',lambda p:hashes[p.name]):
            job_check(job,glb,probe)
            for mod in (dict(samples=7),dict(engine='VTK'),dict(stop=2400),dict(global_intervals=[[0,540]]),
                        dict(sources={**hashes,'fractal.py':'b'*64})):
                with self.assertRaises(ValueError):job_check({**job,**mod},glb,probe)

    def test_screen_fails_closed_and_binds_order(self):
        sha='0'*64; row=dict(rgb_sha256=sha,base_rgb_sha256=sha,panel_sha256=sha,base_panel_sha256=sha,checked=0,corrections=[])
        plan=dict(schema='ep011-sensitive-pixel-repairs-v1',size=672,frames=[dict(row,frame=f) for f in range(900,1980)])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/'manifest.json';p.write_text(json.dumps(plan))
            self.assertEqual(len(precision_plan(p)[0]),1080)
            for new in (dict(frame=901),dict(rgb_sha256='g'*64),dict(checked=-1),dict(checked=0,corrections=[{}])):
                plan['frames'][0]=dict(row,frame=900)|new;p.write_text(json.dumps(plan))
                with self.assertRaisesRegex(ValueError,'invalid precision'):precision_plan(p)

    def test_precision_cannot_reuse_legacy_672(self):
        with tempfile.TemporaryDirectory() as t:
            normal,_=panel(0,672,t)
            p=Path(t)/'672-extended'/'0000.panel';p.parent.mkdir()
            p.write_bytes((Path(t)/'672'/'0000.panel').read_bytes())
            with self.assertRaisesRegex(ValueError,'contract/content'):panel(0,672,t,extended=True)
            p.unlink()
            wider,rgb=panel(0,672,t,extended=True)
            self.assertEqual(wider['precision'],'longdouble')
            self.assertEqual(normal['precision'],'float64')
            self.assertEqual(wider['input_precision'],'binary64')
            with patch('engine.fractal_panel_cache.extended_pixels',side_effect=AssertionError('recomputed')):
                self.assertEqual(panel(0,672,t,extended=True)[1].tobytes(),rgb.tobytes())
