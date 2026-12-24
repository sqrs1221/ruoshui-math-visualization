from pathlib import Path
import tempfile
import unittest
import wave

from PIL import Image
from engine.compose_fourier_blender import (BOUNDS,DURATION,ERROR_LABEL,FPS,GLB,H,N,
    PRINT_SHOTS,ROOT,SHOTS,SOURCE_NAMES,W,validate_job,validate_pcm)
from engine.fourier_story import state
from engine.frame_checkpoint import atomic_json, digest
from engine.native_plates import NativePlates


class FourierNativePlatesTest(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.p=Path(self.tmp.name)
        self.job=dict(engine='CYCLES',alpha='straight',width=W,height=H,fps=FPS,
                      start=0,stop=N,samples=8,sources=dict(
                      {'sphere.glb':GLB},**{n:digest(ROOT/'engine'/n) for n in SOURCE_NAMES}))
        atomic_json(self.p/'job.json',self.job)
        self.plate=self.p/'geometry_0000.png'

    def checkpoint(self,point,**kw):
        im=Image.new('RGBA',(W,H)); im.putpixel(point,(0,55,225,255)); im.save(self.plate)
        row=dict(frame=0,sample=0,shot=0,model_time=0,path=self.plate.name,sha256=digest(self.plate))
        row.update(kw)
        atomic_json(self.p/'checkpoint.json',dict(job_sha256=digest(self.p/'job.json'),records=[row]))
        return NativePlates(self.p,0,validate_job=validate_job,shot=lambda f:state(f,FPS)[0],bounds=BOUNDS,glb=GLB)

    def test_print_captions_preserve_math_geometry_timeline(self):
        self.assertEqual([s[:4] for s in PRINT_SHOTS],[s[:4] for s in SHOTS])
        self.assertEqual(ERROR_LABEL,'采样均方根误差')
        self.assertEqual([state(f,60)[0] for f in (0,179,180,479,480,839,840,1319,1320,2219,2220,2519,2520,2699)],
                         [0,0,1,1,2,2,3,3,4,4,5,5,6,6])

    def test_native_source_identity(self):
        validate_job(self.job)
        for edit in ({'alpha':'premultiplied'},{'width':540},{'samples':4},{'stop':180},{'fps':30}):
            with self.assertRaises(ValueError): validate_job(dict(self.job,**edit))
        for n in (*SOURCE_NAMES,'sphere.glb'):
            with self.assertRaises(ValueError):
                validate_job(dict(self.job,sources=dict(self.job['sources'],**{n:'0'*64})))

    def test_identity_crop_and_release(self):
        valid=self.checkpoint((87,586))
        self.assertEqual(valid.load(0)[1],(87,586,88,587))
        with self.assertRaisesRegex(ValueError,'not committed'): valid.seal()
        for pt in [(86,586),(87,585),(864,1100),(300,1286)]:
            with self.assertRaisesRegex(ValueError,'safe region'): self.checkpoint(pt).load(0)
        for kw in (dict(sample=5),dict(frame=1),dict(shot=3),dict(path='../x'),dict(model_time=.2)):
            with self.assertRaisesRegex(ValueError,'state or path'): self.checkpoint((87,586),**kw).load(0)

    def test_pcm_rejects_wrong_duration_and_truncation(self):
        # Header-only test fixtures; no synthesized signal.
        p=self.p/'invalid.wav'
        with wave.open(str(p),'wb') as wav:
            wav.setnchannels(2); wav.setframerate(48000); wav.setsampwidth(2); wav.writeframes(b'')
        with self.assertRaisesRegex(ValueError,'complete'):validate_pcm(p)
        data=bytearray(p.read_bytes()); n=DURATION*48000*4
        data[4:8]=(n+36).to_bytes(4,'little'); data[40:44]=n.to_bytes(4,'little'); p.write_bytes(data)
        with self.assertRaisesRegex(ValueError,'truncated'):validate_pcm(p)
