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

def prepare(out):
    out=Path(out); out.mkdir(parents=True,exist_ok=True)
    records=[]
    for i,source in enumerate(source_formulas()):
        stem=out/f'F{i+1:02}.png'
        image,_,record=compile_layer(source,display_formula(i,source),stem,(730,166),'manim',0)
        dest=out/f'F{i+1:02}.display.png'
        image.getchannel('A').save(dest)
        records.append(dict(record, source_tex_sha256=digest(stem.with_suffix('.tex')), file=dest.name, file_sha256=digest(dest)))
    cue=round((STARTS[-1]+GROW_SECONDS)*60)
    wav,score=make_cued_score(out/'score.wav',cue,seed=1262,calibration_seconds=45)
    atomic_json(out/'assets.json',dict(formulas=records,cue_frame=cue,score=score,score_sha256=digest(wav)))

def load(out,formulas):
    out=Path(out); r=json.loads((out/'assets.json').read_text())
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
        with Image.open(out/row['file']) as image:
            if image.mode!='L' or image.size!=tuple(row['display_size']) or not image.getbbox():
                raise ValueError('invalid glyph coverage')
            masks.append(image.copy())
    return masks,r

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('out',type=Path); prepare(p.parse_args().out)
