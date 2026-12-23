import json
import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from engine.archive_lorenz_geometry import seal_recovery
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


class SealRecoveryTests(unittest.TestCase):
    def fixture(self, base):
        root, archived = base/'source', base/'archive'
        root.mkdir(); archived.mkdir()
        job = root/'job.json'
        job.write_text('{}')
        (root/'report.json').write_text(json.dumps({
            'status':'GEOMETRY_ONLY','width':2,'height':1,'fps':60,
            'job_sha256':digest(job),'frames':[{'frame':6}]}))
        part = archived/'geometry-01.mkv'
        part.write_bytes(b'unit fixture: archive digest, not a video file')
        witness = pixel_md5_bgra(bytes(range(8)))
        (archived/'source-alpha.md5').write_text(f'#tb 0: 1/60\n#hash: MD5\n0,0,0,1,8,{witness}\n')
        (archived/'parts.json').write_text(json.dumps({
            'kind':'FFV1_BGRA_PIXEL_EXACT','width':2,'height':1,'fps':60,'frames':1,
            'global_frames':[6,7],
            'parts':[{'file':part.name,'sha256':digest(part),'bytes':part.stat().st_size,
                      'global_frames':[6,7],'frames':1}]}))
        return root, archived, part, witness

    def test_seal_is_reproducible_and_readable_by_pinned_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root, archived, _, witness = self.fixture(base)
            evidence = base/'witness.zip'
            item = seal_recovery(root,archived,evidence)
            self.assertEqual(item,seal_recovery(root,archived,evidence))
            manifest = base/'manifest.json'
            manifest.write_text(json.dumps({'clip':item}))
            self.assertEqual(read_evidence(evidence,'clip',manifest)[-1],{6:witness})

    def test_changed_volume_refuses_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            base = Path(tmp)
            root, archived, part, _ = self.fixture(base)
            data = part.read_bytes()
            part.write_bytes(b'X'+data[1:])
            evidence = base/'witness.zip'
            with self.assertRaisesRegex(ValueError,'volume hash'):
                seal_recovery(root,archived,evidence)
            self.assertFalse(evidence.exists())
