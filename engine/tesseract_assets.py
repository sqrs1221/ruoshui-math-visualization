"""Native EP001 delivery assets: four verified Manim glyph layers and a frame-cued original score."""
import argparse
import json
from pathlib import Path
from PIL import Image
from engine.frame_checkpoint import digest, atomic_json
from engine.episode_formula import compile_layer
from engine.construction import STARTS, GROW_SECONDS
from engine.lorenz_score import make_cued_score

def source_formulas():
    return [x for x in Path('episodes/EP001/formulas.tex').read_text().splitlines() if x and not x.startswith('%')]

def display_formula(i, formula):
    if i == 3:
        # Preserve numerator/denominator exactly; strengthen the native TeX rule
        # before vector conversion, so the 360-wide decode retains the fraction.
        if formula.count(r'\frac') != 1:
            raise ValueError('projection formula no longer has one TeX fraction')
        return formula.replace(r'\frac', r'\genfrac{}{}{0.68pt}{}')
    if i != 1:
        return formula
    v,e=formula.split(r',\qquad ')
    return r'\begin{gathered}'+v+r'\\'+e+r'\end{gathered}'

def formula_box(width):
    """Final display box, in native video pixels; never scale a finished 1080 mask."""
    if width not in (1080,2160):
        raise ValueError('supported native formula canvases are 1080 and 2160')
    return (730*width//1080,166*width//1080)


def verify_native_mask(raster,display,box):
    """Bind a 4K mask to the *unscaled* native vector render and its exact resample."""
    with Image.open(raster) as rgba, Image.open(display) as mask:
        if rgba.mode!='RGBA' or mask.mode!='L':
            raise ValueError('expected straight RGBA Manim and grayscale display ink')
        rw,rh=rgba.size
        scale=min(box[0]/rw,box[1]/rh)
        if scale>1:
            raise ValueError('native vector raster is smaller than the requested display')
        expected=(max(1,round(rw*scale)),max(1,round(rh*scale)))
        if mask.size!=expected or mask.tobytes()!=rgba.getchannel('A').resize(expected,Image.Resampling.LANCZOS).tobytes():
            raise ValueError('native display ink differs from its vector render')
        return [rw,rh]


def prepare(out,width=1080):
    box=formula_box(width)
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    records=[]
    for i,source in enumerate(source_formulas()):
        stem=out/f'F{i+1:02}.png'
        image,_,record=compile_layer(source,display_formula(i,source),stem,box,'manim',0)
        dest=out/f'F{i+1:02}.display.png'
        image.getchannel('A').save(dest)
        if width==2160:
            record['manim_raster_size']=verify_native_mask(out/f'F{i+1:02}-manim.png',dest,box)
        records.append(dict(record, source_tex_sha256=digest(stem.with_suffix('.tex')), file=dest.name, file_sha256=digest(dest)))
    cue=round((STARTS[-1]+GROW_SECONDS)*60)
    wav,score=make_cued_score(out/'score.wav',cue,seed=1262,calibration_seconds=45)
    receipt=dict(formulas=records,cue_frame=cue,score=score,score_sha256=digest(wav))
    if width!=1080:
        receipt.update(canvas_width=width,formula_box=list(box))
    atomic_json(out/'assets.json',receipt)

def load(out,formulas,width=1080):
    out=Path(out); r=json.loads((out/'assets.json').read_text())
    box=formula_box(width)
    if r.get('canvas_width',1080)!=width or (width==2160 and r.get('formula_box')!=list(box)):
        raise ValueError('native formula receipt and requested canvas disagree')
    if [row['tex'] for row in r['formulas']] != formulas or digest(out/'score.wav')!=r['score_sha256']:
        raise ValueError('assets do not match source formulas or score')
    masks=[]
    for i,(s,row) in enumerate(zip(formulas,r['formulas'])):
        stem=f'F{i+1:02}'
        artifacts={'.tex':'source_tex_sha256','.pdf':'pdf_sha256','.png':'png_sha256',
                   '-manim.png':'manim_sha256','-manim.svg':'svg_sha256'}
        if any(digest(out/(stem+suffix))!=row[key] for suffix,key in artifacts.items()):
            raise ValueError('TeX/Manim asset evidence changed')
        if row['display_tex']!=display_formula(i,s) or digest(out/row['file'])!=row['file_sha256']:
            raise ValueError('formula layer mismatch')
        if width==2160:
            size=verify_native_mask(out/(stem+'-manim.png'),out/row['file'],box)
            if row.get('manim_raster_size')!=size:
                raise ValueError('Manim raster dimensions do not match 4K evidence')
        with Image.open(out/row['file']) as image:
            if image.mode!='L' or image.size!=tuple(row['display_size']) or not image.getbbox():
                raise ValueError('invalid glyph coverage')
            masks.append(image.copy())
    return masks,r

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('out',type=Path); p.add_argument('--width',type=int,choices=[1080,2160],default=1080)
    a=p.parse_args(); prepare(a.out,a.width)
