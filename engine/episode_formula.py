"""Compile one publication formula and optional Manim animation for any episode."""
from pathlib import Path
from PIL import Image
from engine.frame_checkpoint import digest
from engine.latex import compile_formula


def compile_layer(source, display, path, box, backend, fade_frames, *, previous=None):
    path=Path(path)
    # Optional resume: reuse only authenticated TeX/PDF and Manim vectors; FadeIn
    # masks are runtime-only. Verify the stable Manim raster again after animation.
    if previous is None:
        eq=compile_formula(display,path)
    else:
        if backend!='manim' or previous['tex']!=source or previous['display_tex']!=display:
            raise ValueError('wrong compiled formula')
        required={exts:digest(path.parent/(path.stem+exts)) for exts in
                  ('.tex','.log','.pdf','.png','-manim.png','-manim.svg','-manim.poppler.svg')}
        if previous['files']!=required or ('\\sbox{\\FormulaBox}{$\\displaystyle '+display+'$}') not in path.with_suffix('.tex').read_text():
            raise ValueError('compiled formula receipt mismatch')
        with Image.open(path) as im:eq=im.convert('RGBA')

    fade=[]; evidence={}
    if backend=='manim':
        from engine.manim_formula_asset import render_formula
        raster=path.with_name(path.stem+'-manim.png')
        eq,evidence,fade=render_formula(path.with_suffix('.pdf'),eq,raster,fade_frames,reuse_svg=previous is not None)
        if previous is not None and digest(raster)!=previous['files']['-manim.png']:
            raise ValueError('reused formula alpha differs')
        evidence.update(manim_sha256=digest(raster),svg_sha256=digest(raster.with_suffix('.svg')))
    elif backend!='latex':
        raise ValueError('unknown formula backend')
    scale=min(box[0]/eq.width,box[1]/eq.height)
    eq=eq.resize((max(1,round(eq.width*scale)),max(1,round(eq.height*scale))),Image.Resampling.LANCZOS)
    masks=[]
    for mask in fade:
        ink=eq.copy()
        ink.putalpha(mask.resize(eq.size,Image.Resampling.LANCZOS)); masks.append(ink)
    return eq,masks,dict(tex=source,display_tex=display,png_sha256=digest(path),display_size=list(eq.size),
                         pdf_sha256=digest(path.with_suffix('.pdf')),**evidence)
