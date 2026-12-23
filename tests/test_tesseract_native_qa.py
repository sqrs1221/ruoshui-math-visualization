import copy
import unittest
from engine.qa_tesseract_compat import independent_holds, native_scale, verify_profile


class NativeProfileQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.seq=independent_holds()
        cls.job='a'*64
        cls.render={'width':2160,'height':3840,'fps':60,'frames':2700,'source_interval':[0,45],
                    'native_crop':[168,1112,1560,1512],'growth':True,'alpha_mode':'straight',
                    'decoded_full_canvas_rgba_checks':2700,'decoded_pts_checks':2700,'render_job_sha256':cls.job,
                    'provenance_sha256':'c'*64,'unique_states_rendered':1933,'reused_identical_geometry_frames':767}
        cls.compose=dict(cls.render,source_width=2160,source_height=3840,transport_crop=[0,1112,2160,2624],
                         downsample_premultiplied=False,geometry_provenance_sha256='c'*64,
                         native_formula_box=[1460,332],status='NATIVE_4K_ENGINEERING_ENCODE_QA_PENDING')
        cls.provenance={'crop_native_xywh':[168,1112,1560,1512],'render_job_sha256':cls.job,
                        'frame_sources':[[f,src,f'{src:032x}',f'{src:032x}'] for f,src in enumerate(cls.seq)],
                        'unique_png_sha256':{str(f):f'{f:064x}' for f in cls.seq}}

    def test_native_profile_full(self):
        self.assertEqual(native_scale(2160),2)
        with self.assertRaises(ValueError):native_scale(1440)
        self.assertEqual(len(set(self.seq)),1933)
        self.assertEqual(verify_profile(2160,self.compose,self.render,self.provenance)['exact_holds'],767)

    def test_wrong_job_or_upconverted_geometry_is_rejected(self):
        for c,r,p in [(dict(self.compose,source_width=1080),self.render,self.provenance),
                      (self.compose,self.render,dict(self.provenance,render_job_sha256='f'*64)),
                      (dict(self.compose,render_job_sha256='d'*64),self.render,self.provenance),
                      (dict(self.compose,native_crop=[0,0,2160,3840]),self.render,self.provenance),
                      (dict(self.compose,native_formula_box=[730,166]),self.render,self.provenance)]:
            with self.assertRaises(ValueError):verify_profile(2160,c,r,p)

    def test_wrong_sequence_is_rejected_even_when_hashes_consistent(self):
        altered=copy.deepcopy(self.provenance)
        altered['frame_sources'][587][1:]=altered['frame_sources'][586][1:]
        with self.assertRaisesRegex(ValueError,'ordinal'):verify_profile(2160,self.compose,self.render,altered)
