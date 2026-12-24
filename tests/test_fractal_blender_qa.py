import hashlib
import json
import struct
import tempfile
import unittest
import zlib
from pathlib import Path

from engine.qa_fractal_blender import N, decimal_pigment, dyadic_escape, expected_markers, finite_controls, mesh_math, read_panel


class NativeFractalQualityTests(unittest.TestCase):
    def test_strict_radius_and_late_decimal_escape(self):
        r=finite_controls()
        self.assertEqual(r['c_0_2501_first_strict_escape'],312)
        self.assertEqual(r['exact_gaussian_integer_orbits']['-2'][-1],[2,0])

    def test_integer_enclosures_do_not_turn_radius_equality_into_escape(self):
        self.assertEqual(dyadic_escape(-2.,0.,512),0)
        self.assertEqual(dyadic_escape(1.,1.,256),2)
        self.assertEqual(dyadic_escape(.2501,0.,512,512),312)
        self.assertEqual(dyadic_escape(.25,0.,256,1024),0)

    def test_exact_orbit_gold_positions_at_transitions(self):
        self.assertEqual(expected_markers(480),[(562,730),(562,954),(562,1178)])
        self.assertEqual(expected_markers(574),[(562,730),(527,919),(597,1073)])
        self.assertEqual(expected_markers(899),[(562,730),(527,919),(597,1073)])
        for f in (119,900):
            with self.assertRaises(ValueError):expected_markers(f)

    def test_native_source_grid_all_vertices_and_faces_verified(self):
        m=mesh_math()
        self.assertEqual([r['first_escape_comparisons'] for r in m],[N*N,N*N])
        self.assertEqual([r['escaped'] for r in m],[20559,31140])
        self.assertEqual(m[0]['triangles_int32_sha256'],m[1]['triangles_int32_sha256'])
        self.assertNotEqual(m[0]['xyz_float32_sha256'],m[1]['xyz_float32_sha256'])

    def test_real_late_escape_previously_misclassified_as_dark(self):
        from engine.fractal_precision_audit import certified_pixel
        from engine.fractal_zoom import native_window
        for f,x,y,n,colour in [(1720,410,240,431,[253,222,166]),(1791,494,285,481,[254,231,181]),
                                 (1791,272,449,487,[254,232,183])]:
            center,s,cap,_=native_window((f-900)/1079)
            row=dict(center=[center.real,center.imag],span=s,limit=cap)
            reference=decimal_pigment(row,x,y)
            self.assertEqual((reference[0],reference[2]),(n,colour))
            self.assertEqual(reference,certified_pixel(row,x,y))

    def test_caption_reference_preserves_center_top_anchor_and_rejects_displacement(self):
        import numpy as np
        from PIL import Image, ImageDraw, ImageFont
        from engine.qa_fractal_episode import caption_masks,caption_scores
        masks=caption_masks(1)[0]
        im=Image.new('RGB',(1080,1920));d=ImageDraw.Draw(im)
        for y,size,copy in [(299,51,'边界深处，还有什么？'),(1380,38,'这些山脊不是山：高度只表示逃逸的快慢。'),(1463,29,'三千弱水杂谈')]:
            font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size)
            d.text((476,y),copy,anchor='mt',font=font,fill='white')
        proxy=np.asarray(im.resize((360,640),Image.Resampling.LANCZOS))
        self.assertGreater(caption_scores(proxy,masks)['title']['decoded_mask_iou'],.90)
        with self.assertRaises(ValueError):caption_scores(np.roll(proxy,10,axis=1),masks)

    def test_panel_substitution_rejected_even_when_unsigned_header_rewritten(self):
        d=b'\0'*(672*672*3); key=hashlib.sha256(d).hexdigest()
        c=dict(frame=900,pixel_size=672,precision='longdouble');r={'frame':900}
        sig=hashlib.sha256(json.dumps([c,r,key],sort_keys=True).encode()).hexdigest()
        h=json.dumps(dict(row=r,contract=c,rgb_sha256=key,payload_sha256=sig)).encode()
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'0000.panel';p.write_bytes(struct.pack('<I',len(h))+h+zlib.compress(d))
            high=dict(r,rgb_sha256=key)
            self.assertEqual(read_panel(p,900,high)[0],key)
            with self.assertRaises(ValueError):read_panel(p,901,high)
            with self.assertRaises(ValueError):read_panel(p,900,dict(high,rgb_sha256='0'*64))
