"""Validation for single-encoder composition from original adjacent jobs."""
import json
import tempfile
import unittest
from pathlib import Path

from engine.compose_lorenz_blender import geometry_spans
from engine.frame_checkpoint import digest
from engine.lorenz_timeline import frame_state


def fixture(root, frames, samples=16):
    root.mkdir()
    job=dict(backend='Blender Cycles',blender='4.3.2',width=540,height=960,fps=60,
             samples=samples,border=True,trajectory_sha256='shared',frames=frames)
    (root/'job.json').write_text(json.dumps(job))
    sha=digest(root/'job.json')
    rows=[]
    for f in frames:
        shot,t,n=frame_state(f,60,.005,7001)
        rows.append(dict(frame=f,shot=shot,model_time=t,sample=n,path=f'geometry_{f:04}.png'))
    (root/'checkpoint.json').write_text(json.dumps(dict(job_sha256=sha,records=rows)))
    (root/'report.json').write_text(json.dumps(dict(job,status='GEOMETRY_ONLY',job_sha256=sha,frames=rows)))
    return root


class MultiSpanTests(unittest.TestCase):
    def test_keep_original_receipts_and_ordered_global_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=fixture(root/'a',[5,6])
            b=fixture(root/'b',[7,8])
            spec,sources,items=geometry_spans([a,b],'shared',7001,True)
            self.assertEqual(spec[:3],(540,960,60))
            self.assertEqual([d['global_frames'] for d in sources],[[5,7],[7,9]])
            self.assertEqual([r['frame'] for _,r,_,_ in items],[5,6,7,8])
            self.assertEqual([d['job_sha256'] for d in sources],[digest(a/'job.json'),digest(b/'job.json')])

    def test_reject_gap_overlap_and_incompatible_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            a=fixture(root/'a',[5,6])
            for name,frames,samples in [('gap',[8,9],16),('overlap',[6,7],16),('mixed',[7,8],32)]:
                b=fixture(root/name,frames,samples)
                with self.subTest(name=name), self.assertRaises(ValueError):
                    geometry_spans([a,b],'shared',7001,True)

    def test_reject_duplicate_paths_and_tampered_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            a=fixture(Path(tmp)/'a',[5,6])
            with self.assertRaisesRegex(ValueError,'duplicate'):
                geometry_spans([a,a],'shared',7001,True)
            (a/'job.json').write_text('{}')
            with self.assertRaisesRegex(ValueError,'hash mismatch'):
                geometry_spans(a,'shared',7001,True)
