import unittest
from unittest.mock import patch
from engine.qa_hopf_archive import packets, HOLDS, CUTS

class ArchiveAuditTests(unittest.TestCase):
    def test_holds_cover_all_native_pictures(self):
        self.assertEqual([a for a,_,_ in HOLDS], [0,*CUTS[:5]])
        self.assertEqual([p for a,b,_ in HOLDS for p in range(a,b)],list(range(2700)))

    def mock_join(self,wrong=False,short=False):
        x=[(i,'aa'*32) for i in range(180)]
        y=[(i,'bb'*32) for i in range(2520-int(short))]
        z=x+[(i+180,h) for i,h in y]
        if wrong:z[130],z[131]=z[131],z[130]
        with patch('engine.qa_hopf_archive.hashes',side_effect=[x,y,z]),patch('engine.qa_hopf_archive.digest',return_value='test'):
            return packets('out',['a','b'])

    def test_exact_join(self):
        self.assertEqual(self.mock_join()['coded_pictures'],2700)

    def test_reordered_slice_pts_rejected(self):
        with self.assertRaises(ValueError):self.mock_join(wrong=True)

    def test_missing_frame_rejected(self):
        with self.assertRaises(ValueError):self.mock_join(short=True)
