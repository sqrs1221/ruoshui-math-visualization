import unittest
import numpy as np
from engine.qa_tesseract_compat import analytic_frame,camera_pixels,projected_probes,math_audit


class TesseractCrosscheck(unittest.TestCase):
    def test_independent_math(self):
        r=math_audit()
        self.assertEqual(r['projected_vertices_compared'],43200)
        self.assertLess(r['max_abs_component_error'],1e-12)

    def test_projection_boundaries(self):
        for f in (-1,2700):
            with self.assertRaises(ValueError):analytic_frame(f)
        for f,count in [(0,48),(180,1),(270,1),(271,3),(360,3),(361,8),(450,8),(451,20),(540,20),(541,48),(2699,48)]:
            self.assertEqual(len(projected_probes(f)),count)
        v,idx,_,_=analytic_frame(588)
        np.testing.assert_allclose(v[[0,15]],[[-.8,-.8,-.8],[4/3,4/3,4/3]])
        self.assertEqual(len(idx),16)

    def test_ortho_center(self):
        coords,ids=camera_pixels(180)
        np.testing.assert_allclose(coords[ids][0],[475.2,936.24])

    def test_wrong_fourth_axis_color_is_rejected(self):
        from engine.qa_tesseract_compat import projected_edge_colors
        solid_blue=np.zeros((640,360,3),np.uint8);solid_blue[:,:,2]=212
        c=projected_edge_colors(0,solid_blue)
        self.assertGreater(c['fourth_axis'][1],0)
        self.assertEqual(c['fourth_axis'][0],0)
        self.assertEqual(*c['other_axes'])
