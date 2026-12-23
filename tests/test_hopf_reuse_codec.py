import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from engine.frame_checkpoint import FrameCheckpoint, digest
from engine.hopf_reuse_codec import reuse


class CodecTransitionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        preview=self.root/'hopf_preview.py'
        preview.write_text('SHOTS=[(0,1)]')
        self.source=self.root/'blender_hopf.py'
        self.source.write_text('compression=65')
        self.states={0:(0,0.,0),1:(0,1/60,1)}
        self.old_job=dict(width=18,height=32,start=0,stop=2,fps=60,
                          sources={'blender_hopf.py':hashlib.sha256(b'compression=10').hexdigest(),
                                   'hopf_preview.py':digest(preview)})
        new=dict(self.old_job,stop=1,sources=dict(self.old_job['sources'],**{'blender_hopf.py':digest(self.source)}))
        self.old=FrameCheckpoint(self.root/'old',self.old_job,self.states)
        self.smoke=FrameCheckpoint(self.root/'smoke',new,{0:self.states[0]})

    def write(self,cp,img,level=1):
        path=cp.path(0)
        img.save(path,compress_level=level)
        cp.add(dict(frame=0,shot=0,model_time=0.,sample=0,path=path.name,sha256=digest(path)))

    def check(self,changed=False):
        im=Image.new('RGBA',(18,32),(2,7,9,0))
        self.write(self.old,im,0)
        if changed:
            im.putpixel((2,4),(5,7,9,0))
        self.write(self.smoke,im,9)
        self.smoke.finish({})
        reuse(self.old.folder,self.smoke.folder,self.root/'out',self.source)

    def test_byte_distinct_codec_equivalent_accepts(self):
        self.check()
        r=json.loads((self.root/'out/codec_reuse.json').read_text())
        self.assertNotEqual(r['new_png_sha256'],r['old_png_sha256'])
        self.assertEqual(digest(self.root/'out/geometry_0000.png'),r['old_png_sha256'])
        self.assertEqual(r['reused'],1)

    def test_invisible_rgb_change_is_not_equivalent(self):
        with self.assertRaisesRegex(ValueError,'RGBA differs'):
            self.check(changed=True)

    def test_scene_edit_is_not_codec_only(self):
        self.source.write_text('compression=65\nmetal=.9')
        with self.assertRaisesRegex(ValueError,'not compression only'):
            self.check()
