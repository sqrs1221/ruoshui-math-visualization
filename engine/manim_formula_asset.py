"""Use Manim Cairo to rasterize genuine LaTeX glyph outlines on transparent RGBA."""
from pathlib import Path
import subprocess

import numpy as np
from PIL import Image, ImageFilter


def check_glyph_masks(reference, candidate):
    """Reject a substantial visible discrepancy after aligning tight ink boxes."""
    original = reference
    masks = (np.asarray(original)>120,
             np.asarray(candidate.resize(original.size, Image.Resampling.LANCZOS))>120)
    intersection = np.count_nonzero(masks[0] & masks[1])
    union = np.count_nonzero(masks[0] | masks[1])
    ratio = abs((candidate.width/candidate.height)/(original.width/original.height) - 1)
    dilation = [np.asarray(Image.fromarray(m.astype('uint8')*255).filter(ImageFilter.MaxFilter(5)))>0
                for m in masks]
    coverage=min(np.count_nonzero(masks[i] & dilation[1-i])/max(1,np.count_nonzero(masks[i]))
                 for i in range(2))
    mass_diff=abs(np.count_nonzero(masks[0])-np.count_nonzero(masks[1]))/max(1,np.count_nonzero(masks[0]))
    if coverage < .97 or mass_diff > .12 or ratio > .025:
        raise ValueError(f'Manim glyph comparison failed: coverage={coverage:.4f}, '
                         f'ink area drift={mass_diff:.4f}, aspect drift={ratio:.4f}')
    return intersection/union,ratio,coverage


def brand_formula_ink(alpha):
    """Treat Cairo output as coverage; use straight Alpha for all monochrome ink."""
    layer=Image.new('RGBA',alpha.size,(240,244,255,255))
    layer.putalpha(alpha)
    return layer


def render_formula(pdf, reference, output, fade_steps=0, *, reuse_svg=False):
    """Render one tight LaTeX PDF through real Manim, failing on clipped or lost glyphs."""
    from manim import FadeIn, Scene, SVGMobject, tempconfig, __version__

    pdf, output = Path(pdf), Path(output)
    svg = output.with_suffix('.svg')
    source_svg = svg.with_suffix('.poppler.svg')
    if not reuse_svg:
        subprocess.run(['pdftocairo','-svg',str(pdf),str(source_svg)],check=True)
        # Preserve the thickness of TeX rules through Manim scaling by converting
        # SVG strokes (fractions, radicals, overbars) to filled vector outlines.
        svg.unlink(missing_ok=True)
        subprocess.run(['inkscape',str(source_svg),'--batch-process',f'--export-filename={svg}',
                        '--actions=select-all:all;object-stroke-to-path;export-do'],check=True,
                       stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    config = dict(renderer='cairo', pixel_width=1920, pixel_height=1080,
                  frame_width=19.2, frame_height=10.8, background_opacity=0,
                  write_to_movie=False, save_last_frame=False, disable_caching=True)
    with tempconfig(config):
        formula = SVGMobject(str(svg), color='#f0f4ff', use_svg_cache=False)
        if formula.width <= 0 or formula.height <= 0:
            raise ValueError('LaTeX outlines are empty')
        formula.scale(min(17.6/formula.width, 9.6/formula.height)).move_to((0,0,0))
        scene = Scene()
        scene.add(formula)
        scene.renderer.update_frame(scene)
        rendered = scene.renderer.get_frame()
        if rendered.ndim != 3 or rendered.shape[2] != 4:
            raise RuntimeError('Manim formula needs a transparent RGBA frame')
        alpha = Image.fromarray(rendered[:,:,3].copy())
        box = alpha.getbbox()
        if not box or box[0]==0 or box[1]==0 or box[2]==alpha.width or box[3]==alpha.height:
            raise ValueError('Manim formula layer is empty or clipped')
        if fade_steps:
            animation=FadeIn(formula)
            animation.begin()
            frames=[]
            for i in range(fade_steps+1):
                animation.interpolate(i/fade_steps)
                scene.renderer.update_frame(scene)
                frame=Image.fromarray(scene.renderer.get_frame()[:,:,3].copy())
                bounds=frame.getbbox()
                if bounds and not (box[0]<=bounds[0]<=bounds[2]<=box[2] and box[1]<=bounds[1]<=bounds[3]<=box[3]):
                    raise ValueError('Manim FadeIn left its stable ink rectangle')
                frames.append(frame.crop(box))
            animation.finish()
        else:
            frames=[]
    layer=brand_formula_ink(alpha.crop(box))
    agreement,ratio,coverage=check_glyph_masks(reference.getchannel('A'),layer.getchannel('A'))
    if reuse_svg:
        with Image.open(output) as old:
            if old.mode!=layer.mode or old.size!=layer.size or old.tobytes()!=layer.tobytes():
                raise ValueError('Manim resume did not recreate the recorded stable raster')
    else:
        layer.save(output)
    masses=[int(np.asarray(f).sum()) for f in frames]
    fade={}
    if frames:
        if masses[0]!=0 or masses[-1]!=int(np.asarray(layer.getchannel('A')).sum()) or masses!=sorted(masses):
            raise ValueError('Manim FadeIn must start transparent and end at stable coverage')
        if not np.array_equal(np.asarray(frames[-1]),np.asarray(layer.getchannel('A'))):
            raise ValueError('Manim FadeIn terminal pixels differ from the stable layer')
        fade={'fade_alpha_masses':masses}
    return layer, {'manim_version':__version__,'renderer':'cairo','glyph_iou':agreement,
                   'ink_aspect_drift':ratio,'glyph_coverage_at_2px':coverage,**fade},frames[:-1]
