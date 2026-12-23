import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import zipfile

from engine.restore_hopf_film import gaps, prepare
from engine.join_preview import join


class RestoreFilmTests(unittest.TestCase):
    def test_only_missing_frames(self):
        self.assertEqual(list(gaps([(34,45),(9,12),(12,27)])), [(0,3),(3,9),(27,34)])
        self.assertEqual(list(gaps([(0,9),(9,45)])), [])
        self.assertEqual(list(gaps([(0,3),(4,45)])), [(3,4)])

    def test_no_overlaps(self):
        with self.assertRaisesRegex(ValueError,'overlap'):
            list(gaps([(0,9),(8,45)]))

    def test_cannot_weaken_codec_target(self):
        with self.assertRaisesRegex(ValueError,'bitrate'):
            join([], '', '',audio_kbps=16)

    def test_historical_interval_spelling_and_tamper(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            media=b'bit-identical-test-media'
            sha=hashlib.sha256(media).hexdigest()
            rep=dict(interval=[34,35],width=2160,height=3840,fps=60,frames=60,sha256=sha)
            raw=json.dumps(rep).encode()
            manifest=root/'manifest.json'
            manifest.write_text(json.dumps({'native_4k_demo':{'sections':[dict(
                interval=[34,35],bytes=len(media),frames=60,sha256=sha,path='a/b/preview.mp4',
                report_sha256=hashlib.sha256(raw).hexdigest())]}}))
            archive=root/'archive.zip'
            with patch('engine.restore_hopf_film.MANIFEST',manifest):
                for r in (raw,raw+b' '):
                    with zipfile.ZipFile(archive,'w') as z:
                        z.writestr('b/preview.mp4',media)
                        z.writestr('b/report.json',r)
                    if r!=raw:
                        with self.assertRaisesRegex(ValueError,'report hash mismatch'):
                            prepare(root,[archive])
                    else:
                        plan=prepare(root,[archive])
                        recovered=[e for e in plan if e['mode']=='manifest-hash-matched']
                        self.assertEqual(len(recovered),1)
                        folder=root/recovered[0]['folder']
                        self.assertEqual((folder/'original-report.json').read_bytes(),raw)
                        self.assertEqual(json.loads((folder/'report.json').read_text())['source_interval'],[34,35])
