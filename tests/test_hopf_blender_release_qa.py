import unittest
import numpy as np
from engine.hopf import BASES,fiber,project
from engine.qa_hopf_blender_math import inverse_audit, projection_hits


class TestHopfBlenderQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.c=np.array([project(fiber(*p)) for p in BASES])
        th,ph=BASES.T
        cls.b=np.stack((np.sin(th)*np.cos(ph),np.sin(th)*np.sin(ph),np.cos(th)),axis=-1)

    def test_inverse_and_72_oriented_disks(self):
        out=inverse_audit(self.c,self.b)
        self.assertEqual(out['disk']['disk_tests'],72)
        self.assertLess(out['phase_recurrence_linf'],2e-13)

    def test_cannot_substitute_or_reverse_one_circle(self):
        for c in (self.c[[1,0,*range(2,9)]].copy(),self.c.copy()):
            if np.array_equal(c,self.c): c[3]=c[3,::-1]
            with self.assertRaises(ValueError): inverse_audit(c,self.b)

    def test_empty_native_plate_cannot_count_as_fibers(self):
        with self.assertRaises(ValueError):
            projection_hits(np.zeros((1920,1080),'uint8'),2040,self.c)
