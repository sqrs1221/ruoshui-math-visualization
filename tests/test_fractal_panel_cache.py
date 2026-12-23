import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
from engine.fractal_native import raster_layout, orbit_map
from engine.fractal_panel_cache import panel, sentinel_pixels
from PIL import Image


class NativePanelCache(unittest.TestCase):
    def test_two_native_layouts(self):
        self.assertEqual(raster_layout(1080),(1,1080,1920,672,140,584))
        self.assertEqual(raster_layout(2160),(2,2160,3840,1344,280,1168))
        with self.assertRaises(ValueError):raster_layout(4320)
        one=sentinel_pixels(1); two=sentinel_pixels(2)
        self.assertEqual(two,[(2*x+1,2*y+1) for x,y in one])
        for a,b in zip(one,two):
            self.assertGreater((b[0]+.5)/1344,(a[0]+.5)/672)
        self.assertEqual(orbit_map(94,Image.new('RGBA',(44,44)),2160).size,(1344,1344))

    def test_lossless_reuse_and_corrupt_trace_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            row,im=panel(0,672,d)
            with patch('engine.fractal_panel_cache.native_pixels',side_effect=AssertionError('recomputed')):
                row2,im2=panel(0,672,d)
            self.assertEqual(row,row2)
            np.testing.assert_array_equal(im,im2)
            p=Path(d)/'672'/'0000.panel'; b=p.read_bytes(); h=struct.unpack('<I',b[:4])[0]
            hdr=json.loads(b[4:4+h]); hdr['row']['sentinels'][0]+=1
            h2=json.dumps(hdr).encode()
            p.write_bytes(struct.pack('<I',len(h2))+h2+b[4+h:])
            with self.assertRaisesRegex(ValueError,'trace checksum'):panel(0,672,d)

    def test_new_grid_cannot_load_compatibility_field(self):
        with tempfile.TemporaryDirectory() as d:
            panel(0,672,d)
            p=Path(d)/'1344'/'0000.panel'; p.parent.mkdir()
            p.write_bytes((Path(d)/'672'/'0000.panel').read_bytes())
            with self.assertRaisesRegex(ValueError,'contract/content'):panel(0,1344,d)

    def test_invalid_contracts(self):
        for j,s in ((-1,1344),(1080,1344),(99,1000)):
            with self.assertRaises(ValueError):panel(j,s)
