"""EP001 native 4K profile, restart integrity and actual hold semantics."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from PIL import Image
import numpy as np

from engine.blender_full_episode import native_extent, native_job, verify_native_row, frame_map, geometry
from engine.frame_checkpoint import digest


class NativeEpisodeGeometryTests(unittest.TestCase):
    def test_native_sensor_and_crop_are_doubled_without_resampling(self):
        self.assertEqual(native_extent(1080),(1080,1920,84,864,556,1312))
        self.assertEqual(native_extent(2160),tuple(2*n for n in native_extent(1080)))
        with self.assertRaises(ValueError):native_extent(1440)

    def test_job_changes_on_asset_thread_build_or_crop(self):
        with tempfile.TemporaryDirectory() as temp:
            asset=Path(temp)/'probe.glb';asset.write_bytes(b'test only')
            def make(w=2160,c=(168,1112,1560,1512),version=('4.3.2','unit-test'),threads=8):
                return native_job(asset,w,w*16//9,c,version,threads)
            job=make()
            self.assertNotEqual(job,make(1080,(84,556,780,756)))
            self.assertNotEqual(job,make(c=(167,1112,1560,1512)))
            self.assertNotEqual(job,make(threads=4))
            self.assertNotEqual(job,make(version=('4.3.2','other')))
            self.assertEqual(len(job['source_sha256']),6)
            asset.write_bytes(b'another fixture')
            self.assertNotEqual(job,make())

    def test_same_bbox_swapped_frame_and_wrong_job_are_rejected(self):
        with tempfile.TemporaryDirectory() as temp:
            folder=Path(temp)
            path=folder/'f0000.png'
            def save(color):
                im=Image.new('RGBA',(20,16))
                im.paste((*color,255),(2,3,14,13));im.save(path)
            save((255,220,0));crop=(4,5,20,16)
            row=dict(job_sha256='job',frame=0,state_key='state',png_sha256=digest(path),
                     alpha_bbox_xyxy=[6,8,18,18],render_seconds=1.)
            self.assertEqual(verify_native_row(folder,row,0,'state','job',crop),[0,'state',[6,8,18,18],1.])
            for f,k,j in [(1,'state','job'),(0,'other','job'),(0,'state','other')]:
                with self.assertRaises(ValueError):verify_native_row(folder,row,f,k,j,crop)
            with self.assertRaises(ValueError):verify_native_row(folder,dict(row,alpha_bbox_xyxy=[4,8,18,18]),0,'state','job',crop)
            save((0,220,255))
            with self.assertRaises(ValueError):verify_native_row(folder,row,0,'state','job',crop)

    def test_aliases_have_identical_visible_coordinates_and_phase(self):
        fmap=frame_map(); self.assertEqual(len(fmap),2700)
        self.assertEqual(len(set(fmap)),1933)
        for f,src in enumerate(fmap):
            if f==src:continue
            a,x,vi,p=geometry(f); b,y,vj,q=geometry(src)
            self.assertEqual((a,vi,p),(b,vj,q))
            np.testing.assert_array_equal(x[vi],y[vj])


if __name__=='__main__':unittest.main()
