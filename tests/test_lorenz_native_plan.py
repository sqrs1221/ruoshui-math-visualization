import tempfile
import unittest
from pathlib import Path

from engine.lorenz_native_plan import PLAN, PRIORITY, state


class NativePlanTests(unittest.TestCase):
    def test_plan_is_full_grid_without_gaps_or_repeats(self):
        self.assertEqual([i for _,a,b in PLAN for i in range(a,b)],list(range(2700)))
        self.assertEqual(set(PRIORITY),{x[0] for x in PLAN})
        self.assertEqual(len(PRIORITY),len(PLAN))

    def test_empty_workdir_does_not_claim_any_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            track=root/'track.npz'
            track.write_bytes(b'digest placeholder')
            self.assertFalse(any(x['sealed'] or x['checkpoint_records'] for x in state(root,track,1080)))

    def test_recovered_pixels_are_checked_not_png_encoding(self):
        from PIL import Image
        from engine.lorenz_native_plan import verify_pixels
        from engine.recover_lorenz_geometry import pixel_md5_bgra
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            im=Image.new('RGBA',(4,4))
            im.putpixel((1,1),(15,19,22,255))
            im.save(root/'geometry.png')
            record={'path':'geometry.png','frame':0}
            checksum=pixel_md5_bgra(im.tobytes('raw','BGRA'))
            self.assertEqual(verify_pixels([(root,record,False,checksum)],4,4),1)
            im.putpixel((1,1),(15,19,23,255))
            im.save(root/'geometry.png')
            with self.assertRaisesRegex(ValueError,'recovered BGRA'):
                verify_pixels([(root,record,False,checksum)],4,4)
