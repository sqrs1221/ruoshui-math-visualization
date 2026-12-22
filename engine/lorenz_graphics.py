"""Shared EP021 display-referred formula, subtitle and distance graph composition."""
import hashlib
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from engine.lorenz import DT,T
from engine.lorenz_formula_timeline import FORMULA_FADE_SECONDS, formula_fade_index
from engine.lorenz_timeline import SHOTS
from engine.latex import compile_formula

FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'



def first_sample_above_one(distance):
    """First strict crossing on the sampled grid, not a continuous-time root."""
    return next((i for i, value in enumerate(distance) if value > 1), None)


def crossing_cue(shot, sample, first):
    """Hold the claim only just after the first crossing in the explanation."""
    return (shot == 3 and first is not None
            and 0 <= sample - first < round(2.0 / DT))


class LorenzGraphics:
    def __init__(self,width,out,dist,formula_backend='latex',formula_motion='static',fps=60):
        if formula_backend not in ('latex','manim'):
            raise ValueError('unsupported formula backend')
        if formula_motion not in ('static','fade') or (formula_motion=='fade' and formula_backend!='manim'):
            raise ValueError('formula fade requires the Manim backend')
        W,H=width,width*16//9; k=W/540; out=Path(out)
        out.mkdir(parents=True,exist_ok=True)
        def px(x): return round(x*k)
        def font(s): return ImageFont.truetype(FONT,px(s),index=2)
        def digest(path):
            with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
        eqs=[]; formulas=[]; motion=[]
        for i,s in enumerate(Path('episodes/EP021/formulas.tex').read_text().splitlines()):
            path=out/f'F{i+1:02}.png'; display=s
            if i==2: display=r'\begin{gathered}'+s.replace(r',\qquad',r'\\')+r'\end{gathered}'
            eq=compile_formula(display,path)
            extra={}; masks=[]
            if formula_backend=='manim':
                from engine.manim_formula_asset import render_formula
                manim_png=out/f'F{i+1:02}-manim.png'
                eq,extra,masks=render_formula(path.with_suffix('.pdf'),eq,manim_png,
                                              round(FORMULA_FADE_SECONDS*fps) if formula_motion=='fade' else 0)
                extra.update(svg_sha256=digest(manim_png.with_suffix('.svg')),
                             source_svg_sha256=digest(manim_png.with_suffix('.poppler.svg')),
                             manim_png_sha256=digest(manim_png))
            scale=min(368*k/eq.width,83*k/eq.height)
            eqs.append(eq.resize((max(1,round(eq.width*scale)),max(1,round(eq.height*scale))),Image.Resampling.LANCZOS))
            if masks:
                rgba=[]
                for mask in masks:
                    f=eqs[-1].copy()
                    f.putalpha(mask.resize(f.size,Image.Resampling.LANCZOS))
                    rgba.append(f)
                motion.append(rgba)
            formulas.append({'tex':s,'display_tex':display,'png_sha256':digest(path),
                             'pdf_sha256':digest(path.with_suffix('.pdf')),
                             'log_sha256':digest(path.with_suffix('.log')),
                             'display_size':list(eqs[-1].size),'layer_backend':formula_backend,**extra})
        yy,xx=np.ogrid[:H,:W]; glow=np.exp(-(((xx-238*k)/(200*k))**2+((yy-454*k)/(310*k))**2)); bg=Image.fromarray(np.stack([5+glow*11,10+glow*20,21+glow*33],-1).astype(np.uint8)).convert('RGBA'); del yy,xx,glow
        layers=[]
        for j, shot in enumerate(SHOTS):
            title='规则确定，远期难预测' if j==4 else shot[5]
            note='有限时间数值演示' if j==5 else shot[6]
            layer=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(layer)
            for text,y,size,col in [('MATHEMATICAL WONDERS / 021',122,13,(151,182,204)),(title,153,27,(244,243,231)),('三千弱水杂谈',740,15,(167,190,210))]:
                d.text((px(238),px(y)),text,font=font(size),anchor='mt',fill=col)
            if j != 3:
                d.text((px(238),px(717)),note,font=font(16),anchor='mt',fill=(214,230,240))
            eq=eqs[shot[4]]
            if formula_motion=='static':
                layer.alpha_composite(eq,(px(238)-eq.width//2,px(200)))
            box=layer.getbbox(); assert box[0]>=43*k and box[2]<=432*k and box[1]>=115*k and box[3]<=758*k,box
            layers.append(Image.alpha_composite(bg,layer))
        logs=np.log10(dist); lo=min(-6.,float(logs.min())); hi=2.; gx,gy,gw,gh=82,626,330,62
        graph=[(px(gx+gw*i/(len(logs)-1)),px(gy+gh*(hi-float(logs[i]))/(hi-lo))) for i in range(0,len(logs),10)]
        self.first=first_sample_above_one(dist)
        self.layers,self.formulas=layers,formulas
        self.eqs,self.motion,self.fps=eqs,motion,fps
        self.px,self.font=px,font
        self.graph,self.log_limits,self.graph_box=graph,(lo,hi),(gx,gy,gw,gh)

    def compose(self,rgba,j,n,frame=None):
        layers=self.layers; px,font=self.px,self.font
        graph=self.graph; lo,hi=self.log_limits; gx,gy,gw,gh=self.graph_box
        layer=layers[j]
        if self.motion:
            step=formula_fade_index(frame,self.fps,j)
            formula=SHOTS[j][4]
            eq=self.eqs[formula] if step is None else self.motion[formula][step]
            layer=layer.copy()
            layer.alpha_composite(eq,(px(238)-eq.width//2,px(200)))
        im=Image.alpha_composite(layer,Image.fromarray(rgba)); d=ImageDraw.Draw(im)
        d.text((px(gx),px(604)),f'模型时间 {n*DT:05.2f}   ·   距离的常用对数',font=font(16),fill=(225,238,248))
        d.rectangle((px(gx),px(gy),px(gx+gw),px(gy+gh)),outline=(73,101,126),width=px(1))
        show=crossing_cue(j,n,self.first)
        if show:
            level=px(gy+gh*hi/(hi-lo))
            d.line((px(gx),level,px(gx+gw),level),fill=(126,105,69),width=px(1))
        d.line(graph,fill=(159,206,229),width=px(2))
        for tick in (-5,0):
            y=px(gy+gh*(hi-tick)/(hi-lo)); d.line((px(gx-3),y,px(gx),y),fill=(135,178,202),width=px(1)); d.text((px(gx-6),y),str(tick).replace('-', '−'),font=font(15),anchor='rm',fill=(225,238,248))
        pos=px(gx+gw*n*DT/T); d.line((pos,px(gy),pos,px(gy+gh)),fill=(255,206,115),width=px(3))
        d.text((px(gx),px(691)),'青圆：轨迹一    金方：轨迹二',font=font(15),fill=(216,234,245))
        if j == 3:
            label='两条轨迹的距离首次超过 1' if show else SHOTS[3][6]
            d.text((px(238),px(716 if show else 717)),label,font=font(18 if show else 16),
                   anchor='mt',fill=(255,216,150) if show else (214,230,240))
        return im
