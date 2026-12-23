import json
from pathlib import Path
import tempfile
import unittest

from engine import restore_lorenz_film as subject


class HistoricalLorenzTests(unittest.TestCase):
    def test_only_missing_frames(self):
        new=[i for a,b in subject.TAIL for i in range(60*a,60*b)]
        self.assertEqual(list(range(1260,2700)),new)

    def test_unpinned_archive_rejected_before_extraction(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); fake=root/'wrong.zip'; fake.write_bytes(b'not the pinned footage')
            with self.assertRaisesRegex(ValueError,'wrong SHA'):
                subject.prepare(root/'out',fake)
            self.assertFalse((root/'out').exists())

    def test_existing_wrong_grid_never_silently_reused(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); folder=root/'tail21-29';folder.mkdir()
            (folder/'report.json').write_text(json.dumps(dict(source_interval=[20,28],width=2160,height=3840,fps=60,frames=480)))
            with self.assertRaisesRegex(ValueError,'invalid tail receipt'):
                subject.render(root,(21,29))

    def test_wrong_score_never_muxed(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/'score.wav').write_bytes(b'wrong track')
            with self.assertRaisesRegex(ValueError,'wrong SHA'):
                subject.join(root,[])
