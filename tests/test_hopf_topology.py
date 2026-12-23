import unittest
import numpy as np
from engine.hopf import BASES, fiber, project
from engine.qa_hopf_topology import audit, disk_intersections, fitted_circle


class HopfDiskTests(unittest.TestCase):
    def test_nine_fibers_cross_signed_disks_both_ways(self):
        result=audit([project(fiber(*base)) for base in BASES])
        self.assertEqual(result['disk_tests'],72)
        self.assertEqual(result['absolute_link_counts'],[1]*36)
        self.assertGreater(result['minimum_margin'],.1)

    def test_same_circle_does_not_claim_link(self):
        fit=fitted_circle(project(fiber(*BASES[0])))
        with self.assertRaisesRegex(ValueError,'coplanar'):
            disk_intersections(fit,fit)
