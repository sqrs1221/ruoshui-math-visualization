"""Compare the shared RGB audit predicate and inclusive boxes to the former reduction."""
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import numpy as np
from engine.qa_story import bright_bbox,bright_mask
from engine.qa_portrait import portrait_frames


class MediaBrightMaskTests(unittest.TestCase):
    def test_strides_and_thresholds(self):
        frame=np.random.default_rng(259).integers(0,256,(83,127,3),dtype=np.uint8)
        for im in (frame,frame[::2,::-2],frame[:,:,::-1],frame.astype(np.int16)):
            for level in (0,75,145,254,255):
                np.testing.assert_array_equal(bright_mask(im,level),np.any(im>level,axis=2))

    def test_all_rgb_planes_and_exact_threshold(self):
        frame=np.full((16,24,3),75,np.uint8)
        frame[2,5,0]=76
        frame[14,6,1]=76
        frame[6,22,2]=76
        self.assertEqual(bright_bbox(frame),(5,22,2,14))
        with self.assertRaisesRegex(ValueError,"empty"):
            bright_bbox(np.full_like(frame,75))

    def test_non_rgb_fallback(self):
        im=np.zeros((3,3,4),np.uint8)
        im[2,1,3]=76
        np.testing.assert_array_equal(bright_mask(im,75),np.any(im>75,axis=2))


    def test_portrait_inspects_each_input_frame(self):
        proxy=np.zeros((640,360,3),np.uint8)
        proxy[150:158,80:91]=220
        seen=[]
        def receive(i,rgb):
            seen.append((i,tuple(rgb[150,80])))
        class Decoder:
            def __enter__(self):
                self.stdout=io.BytesIO(proxy.tobytes()*9)
                return self
            def __exit__(self,*args): self.stdout.close()
            def wait(self): return 0
        with tempfile.TemporaryDirectory() as td, patch("engine.qa_portrait.subprocess.Popen",return_value=Decoder()):
            receipt=portrait_frames("fixture.mp4",Path(td),frame_count=9,fps=1,
                holds=[(0,9,"F01")],samples=list(range(9)),chosen=list(range(9)),
                formula_roi=(50,140,110,180),inspect_frame=receive)
        self.assertEqual(receipt["checked_frames"],9)
        self.assertEqual(seen,[(i,(220,220,220)) for i in range(9)])
