import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
from engine.compose_hopf_blender import GLB, H, ROOT, W, Plates, shot, validate_job
from engine.frame_checkpoint import atomic_json, digest


class TestPlates(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        src={n:digest(ROOT/'engine'/n) for n in ('blender_hopf.py','hopf.py','hopf_preview.py')}
        src['sphere.glb']=GLB
        self.job=dict(engine='CYCLES',alpha='straight',width=W,height=H,fps=60,start=0,stop=2700,sources=src)
        atomic_json(self.p/'job.json',self.job)
        im=Image.new('RGBA',(W,H)); im.putpixel((200,800),(12,99,20,255)); im.save(self.p/'geometry_0000.png')
        self.row=dict(frame=0,shot=0,model_time=0,sample=0,path='geometry_0000.png',sha256=digest(self.p/'geometry_0000.png'))
        self.cp([self.row])

    def cp(self,rows):
        atomic_json(self.p/'checkpoint.json',{'job_sha256':digest(self.p/'job.json'),'records':rows})

    def test_genuine_decode_and_absence(self):
        source=Plates(self.p,0)
        im,box=source.load(0)
        self.assertEqual(box,(200,800,201,801)); self.assertEqual(im.mode,'RGBA')
        with self.assertRaisesRegex(ValueError,'not committed'): source.load(1)

    def test_changed_digest(self):
        self.cp([dict(self.row,sha256='0'*64)])
        with self.assertRaisesRegex(ValueError,'hash mismatch'): Plates(self.p,0).load(0)

    def test_sequence_identity(self):
        for changes in [dict(sample=1),dict(shot=5),dict(path='../geometry_0000.png'),dict(frame=2)]:
            self.cp([dict(self.row,**changes)])
            with self.assertRaisesRegex(ValueError,'frame state'): Plates(self.p,0).load(0)
        self.cp([self.row]); source=Plates(self.p,0); source.load(0)
        self.cp([dict(self.row,sha256='0'*64)])
        with self.assertRaisesRegex(ValueError,'identities changed'): source.refresh()

    def test_native_and_no_implicit_resize(self):
        for kw in [dict(width=540),dict(fps=30),dict(alpha='premultiplied'),dict(stop=60)]:
            with self.assertRaisesRegex(ValueError,'complete native'): validate_job(dict(self.job,**kw))
        im=Image.new('RGBA',(540,960)); im.save(self.p/self.row['path'])
        self.cp([dict(self.row,sha256=digest(self.p/self.row['path']))])
        with self.assertRaisesRegex(ValueError,'RGBA8'): Plates(self.p,0).load(0)

    def test_unsealed_cannot_release(self):
        source=Plates(self.p,0); source.load(0)
        atomic_json(self.p/'report.json',dict(job_sha256=source.identity,native=True,sculta_sha256=GLB,frames=[self.row]))
        with self.assertRaisesRegex(ValueError,'incomplete'): source.seal()

    def test_storyboard_cuts(self):
        self.assertEqual([shot(f) for f in (0,179,180,539,540,2039,2040,2699)],[0,0,1,1,2,5,6,7])
