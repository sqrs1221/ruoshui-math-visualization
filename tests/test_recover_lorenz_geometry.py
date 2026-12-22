import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from engine.frame_checkpoint import digest
from engine.recover_lorenz_geometry import pixel_md5_bgra, read_evidence


class PinnedGeometryEvidenceTests(unittest.TestCase):
    def make_fixture(self,root,pts=0):
        evidence=root/'evidence.zip'
        ph=pixel_md5_bgra(bytes(range(8)))
        with ZipFile(evidence,'w') as z:
            z.writestr('geometry/job.json','{}')
            z.writestr('geometry/report.json',json.dumps({'frames':[{'frame':6}]}))
            z.writestr('source-alpha.md5',f'#hash: MD5\n#tb 0: 1/60\n0, 0, {pts}, 1, 8, {ph}\n')
        manifest=root/'manifest.json'
        manifest.write_text(json.dumps({'fixture':dict(evidence=dict(sha256=digest(evidence),bytes=evidence.stat().st_size),
                                                        source_interval=[.1,7/60],width=2,height=1,fps=60,frames=1)}))
        return evidence,manifest,ph

    def test_extract_pixel_grid_not_original_png_digest(self):
        with tempfile.TemporaryDirectory() as tmp:
            e,m,ph=self.make_fixture(Path(tmp))
            self.assertEqual(read_evidence(e,'fixture',m)[-1],{6:ph})
            with e.open('ab') as f: f.write(b'X')
            with self.assertRaisesRegex(ValueError,'pinned manifest'):
                read_evidence(e,'fixture',m)

    def test_reject_wrong_canonical_pts(self):
        with tempfile.TemporaryDirectory() as tmp:
            e,m,_=self.make_fixture(Path(tmp),pts=1)
            with self.assertRaisesRegex(ValueError,'checksum row'):
                read_evidence(e,'fixture',m)
