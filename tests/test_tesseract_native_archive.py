import json
import tempfile
import unittest
from pathlib import Path

from engine.archive_tesseract_blender import verify_native_receipt


class NativeArchiveReceiptTest(unittest.TestCase):
    def test_binds_frame_state_and_exact_png_to_job(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'receipts').mkdir()
            record=dict(frame=7, state_key='state', alpha_bbox_xyxy=[170,1120,800,1750],
                        png_sha256='native-png', job_sha256='native-job')
            (root/'receipts/f0007.json').write_text(json.dumps(record))
            args=(root,7,'state',record['alpha_bbox_xyxy'],'native-png','native-job')
            self.assertEqual(verify_native_receipt(*args),record)
            for field,replacement in ((2,'other-state'),(3,[171,1120,800,1750]),(4,'other-png'),(5,'other-job')):
                updated=list(args);updated[field]=replacement
                with self.assertRaisesRegex(ValueError,'native frame 7'):
                    verify_native_receipt(*updated)
