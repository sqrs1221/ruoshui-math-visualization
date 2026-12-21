"""Compile genuine TeX to PDF and rasterize a high-resolution alpha mask."""
from pathlib import Path
import subprocess
from PIL import Image, ImageOps


def compile_formula(formula, output):
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    tex = output.with_suffix('.tex')
    # Ship a single tightly fitted TeX box on base LaTeX. This avoids
    # depending on the optional standalone/preview class bundle.
    tex.write_text(r"""\documentclass{article}
\usepackage{amsmath,amssymb,lmodern}
\newsavebox{\FormulaBox}
\begin{document}
\sbox{\FormulaBox}{$\displaystyle """ + formula + r"""$}
\pdfpagewidth=\dimexpr\wd\FormulaBox+4pt\relax
\pdfpageheight=\dimexpr\ht\FormulaBox+\dp\FormulaBox+4pt\relax
\pdfhorigin=0pt
\pdfvorigin=0pt
\shipout\vbox{\kern2pt\hbox{\kern2pt\usebox{\FormulaBox}\kern2pt}\kern2pt}
\end{document}
""", encoding='utf-8')
    subprocess.run(['pdflatex', '-no-shell-escape', '-halt-on-error', '-interaction=nonstopmode', tex.name],
                   cwd=output.parent, check=True, stdout=subprocess.DEVNULL)
    log = tex.with_suffix('.log').read_text(errors='replace')
    if 'Missing character:' in log:
        raise RuntimeError('TeX missing glyph: ' + str(tex))
    subprocess.run(['pdftoppm', '-r', '600', '-gray', '-png', '-singlefile',
                    str(tex.with_suffix('.pdf')), str(output.with_suffix(''))], check=True)
    mask = ImageOps.invert(Image.open(output).convert('L'))
    bbox = mask.getbbox()
    if bbox is None:
        raise RuntimeError('empty TeX image')
    x0, y0, x1, y1 = bbox
    if x0 == 0 or y0 == 0 or x1 == mask.width or y1 == mask.height:
        raise RuntimeError('TeX ink reaches the PDF raster boundary: ' + str(tex))
    mask = mask.crop(bbox)
    rgba = Image.new('RGBA', mask.size, (240, 244, 255, 255))
    rgba.putalpha(mask)
    rgba.save(output)
    return rgba
