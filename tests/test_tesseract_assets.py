import json
import tempfile
import unittest
from pathlib import Path
from PIL import Image
from engine.frame_checkpoint import digest
from engine.tesseract_assets import source_formulas, display_formula,load

class Assets(unittest.TestCase):
    def test_count_is_reflowed_without_equation_changes(self):
        source=source_formulas()
        self.assertEqual(len(source),4)
        self.assertEqual(display_formula(1,source[1]),r'\begin{gathered}V=2^4=16\\E=4\cdot2^3=32\end{gathered}')
        self.assertEqual([display_formula(i,source[i]) for i in [0,2]],[source[i] for i in [0,2]])
    def test_fraction_preserves_tokens_and_strengthens_tex_rule(self):
        src=source_formulas()[3]
        self.assertEqual(display_formula(3,src).replace(r'\genfrac{}{}{0.68pt}{}',r'\frac'),src)
    def test_native_first_formula_stable_for_two_seconds(self):
        from engine.alpha_composite import formula_opacity
        from engine.timeline import shot_at
        self.assertTrue(all(formula_opacity(f,60,shot_at(f/60),True,True)==1 for f in range(594,714)))
        self.assertEqual(formula_opacity(588,60,shot_at(9.8),True,True),0.)
    def test_rejects_formula_or_audio_substitution(self):
        with tempfile.TemporaryDirectory() as t:
            d=Path(t); (d/'score.wav').write_bytes(b'original')
            im=Image.new('L',(4,4),255); im.save(d/'a.png')
            s=source_formulas()
            rows=[dict(tex=f,display_tex=display_formula(i,f),file='a.png',file_sha256=digest(d/'a.png'),display_size=[4,4]) for i,f in enumerate(s)]
            for i,row in enumerate(rows):
                for suffix,key in {'.tex':'source_tex_sha256','.pdf':'pdf_sha256','.png':'png_sha256',
                                   '-manim.png':'manim_sha256','-manim.svg':'svg_sha256'}.items():
                    evidence=d/(f'F{i+1:02}'+suffix)
                    evidence.write_bytes(b'fixture evidence')
                    row[key]=digest(evidence)
            receipt=dict(formulas=rows,score_sha256=digest(d/'score.wav'))
            (d/'assets.json').write_text(json.dumps(receipt))
            self.assertEqual(len(load(d,s)[0]),4)
            with self.assertRaises(ValueError): load(d,s[::-1])
            (d/'score.wav').write_bytes(b'other')
            with self.assertRaises(ValueError): load(d,s)
            (d/'score.wav').write_bytes(b'original')
            (d/'a.png').write_bytes(b'not original')
            with self.assertRaises(ValueError): load(d,s)
