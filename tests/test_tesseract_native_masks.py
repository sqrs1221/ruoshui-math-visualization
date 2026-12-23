import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image, ImageDraw
from engine.tesseract_assets import formula_box, load, verify_native_mask


class NativeTesseractMasks(unittest.TestCase):
    def test_boxes_bind_to_delivered_canvas(self):
        self.assertEqual(formula_box(1080),(730,166))
        self.assertEqual(formula_box(2160),(1460,332))
        with self.assertRaises(ValueError): formula_box(1440)
        with tempfile.TemporaryDirectory() as t:
            folder=Path(t)
            (folder/'assets.json').write_text(json.dumps({'formulas':[]}))
            with self.assertRaisesRegex(ValueError,'canvas'):
                load(folder,[],2160)
            (folder/'assets.json').write_text(json.dumps({'canvas_width':2160,'formula_box':[730,166]}))
            with self.assertRaisesRegex(ValueError,'canvas'):
                load(folder,[],2160)
            with self.assertRaisesRegex(ValueError,'canvas'):
                load(folder,[],1080)

    def test_4k_raster_is_downsampled_from_native_ink_not_upscaled(self):
        with tempfile.TemporaryDirectory() as t:
            a,b=Path(t)/'render.png',Path(t)/'display.png'
            rgba=Image.new('RGBA',(1600,600),(78,81,87,0))
            d=ImageDraw.Draw(rgba);d.rectangle((147,22,1020,42),fill=(240,244,255,255))
            rgba.save(a)
            actual=(round(1600*332/600),332)
            rgba.resize(actual,Image.Resampling.LANCZOS).getchannel('A').save(b)
            self.assertEqual(verify_native_mask(a,b,formula_box(2160)),[1600,600])
            fake=Image.open(b).copy();fake.putpixel((1,1),80);fake.save(b)
            with self.assertRaisesRegex(ValueError,'differs'):
                verify_native_mask(a,b,formula_box(2160))
            rgba.resize((200,75)).save(a)
            with self.assertRaisesRegex(ValueError,'smaller'):
                verify_native_mask(a,b,formula_box(2160))

    def test_compose_rejects_wrong_geometry_profile_or_receipt(self):
        from unittest.mock import patch
        from engine.alpha_composite import verify_4k_transport
        from engine.frame_checkpoint import digest
        with tempfile.TemporaryDirectory() as t:
            root=Path(t); provenance=root/'geometry-provenance.json';provenance.write_text('{}')
            r=dict(native_crop=[168,1112,1560,1512],geometry_backend='native Blender Cycles',width=2160,height=3840,
                   fps=60,alpha_mode='straight',render_job_sha256='e'*64,provenance_sha256=digest(provenance))
            reference=dict(codec_name='ffv1',width=2160,height=3840,r_frame_rate='60/1',pix_fmt='bgra')
            def probe(stream):return patch('engine.alpha_composite.subprocess.check_output',return_value=json.dumps({'streams':[stream]}))
            with probe(reference):
                verify_4k_transport(root,r)
                for key,bad in [('native_crop',[84,556,780,756]),('geometry_backend','VTK'),('alpha_mode','binary'),('render_job_sha256',''),('provenance_sha256','0'*64)]:
                    with self.subTest(key=key),self.assertRaises(ValueError):
                        verify_4k_transport(root,{**r,key:bad})
            with probe({**reference,'width':1080}),self.assertRaisesRegex(ValueError,'transport'):
                verify_4k_transport(root,r)
