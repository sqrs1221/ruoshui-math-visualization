import unittest
from engine.qa_fractal_episode import native_layout

class NativeLayout(unittest.TestCase):
    def fixture(self, width):
        s=width//1080
        return dict(width=width,height=1920*s,fps=60,frames=2400,duration=40,
                    panel_xywh=[s*i for i in (140,584,672,672)])
    def test_native_profiles(self):
        self.assertEqual([native_layout(self.fixture(w)) for w in (1080,2160)],[1,2])
    def test_reject_upsized_canvas_with_compatibility_panel(self):
        r=self.fixture(2160);r['panel_xywh']=[140,584,672,672]
        with self.assertRaises(ValueError):native_layout(r)
    def test_reject_short_clip_and_unsupported_width(self):
        r=self.fixture(2160);r['frames']=120
        for bad in (r,self.fixture(1200)):
            with self.assertRaises(ValueError):native_layout(bad)

class IndependentPixels(unittest.TestCase):
    def test_independent_colour_direct_orbit(self):
        from engine.qa_fractal_episode import independent_rgb
        from engine.fractal_zoom import native_pixels
        import numpy as np
        for c,span in ((-.55+0j,3.25),(-.743643887+.131825904j,.008)):
            _,pic=native_pixels(c,span,48,256,'float64')
            ref=independent_rgb(dict(center=[c.real,c.imag],span=span,limit=256),48,8,9,19)
            np.testing.assert_array_equal(pic[9:28,8:27],ref)

class BoundaryControls(unittest.TestCase):
    def test_three_4k_sensitive_input_enclosures(self):
        from engine.fractal_zoom import native_window
        from engine.qa_fractal_episode import interval_pixel
        for f,x,y,n in [(1573,859,67,378),(1791,859,67,438),(1876,669,423,504)]:
            c,s,cap,_=native_window((f-900)/1079)
            row=dict(frame=f,center=[c.real,c.imag],span=s,limit=cap)
            self.assertEqual(interval_pixel(row,1344,x,y),n)

class PTSSelection(unittest.TestCase):
    def test_selected_luma_matches_sequential_decode_including_last_frame(self):
        import shutil, subprocess, tempfile
        from pathlib import Path
        from engine.qa_fractal_episode import exact_luma_crop
        if not shutil.which('ffmpeg') or not shutil.which('ffprobe'):
            self.skipTest('requires FFmpeg and FFprobe')
        with tempfile.TemporaryDirectory() as root:
            vid=Path(root)/'moving.mp4'
            subprocess.run(['ffmpeg','-v','error','-f','lavfi','-i','testsrc2=s=64x64:r=60:d=1',
                            '-pix_fmt','yuv420p','-c:v','libx264','-threads','1',str(vid)],check=True)
            sequential=subprocess.check_output(['ffmpeg','-v','error','-i',str(vid),'-vf','crop=1:1:13:10:exact=1,format=gray',
                                               '-fps_mode','passthrough','-threads','1','-f','rawvideo','-'])
            self.assertEqual(len(sequential),60)
            for f in (0,17,59):self.assertEqual(int(exact_luma_crop(vid,f,13,10,1,1)[0,0]),sequential[f])
