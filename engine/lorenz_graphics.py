"""Shared EP021 display-referred formula, subtitle and distance graph composition."""
import hashlib
import json
import math
from functools import lru_cache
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


@lru_cache(maxsize=4096)
def text_ink(text, size, anchor=None):
    """Exact nonzero glyph ink relative to the same Pillow drawing anchor."""
    font=ImageFont.truetype(FONT,size,index=2)
    x0,y0,x1,y1=font.getbbox(text,anchor=anchor)
    patch=Image.new('L',(x1-x0+4,y1-y0+4))
    ImageDraw.Draw(patch).text((2-x0,2-y0),text,font=font,anchor=anchor,fill=255)
    a,b,c,d=patch.getbbox()
    return a+x0-2,b+y0-2,c+x0-2,d+y0-2


def ink_receipt(boxes,width,height):
    """Check actual text/formula source ink against the project's safe area."""
    safe=(math.ceil(.08*width),math.ceil(.12*height),math.floor(.8*width),math.floor(.78*height))
    for name,(x0,y0,x1,y1) in boxes.items():
        if not (safe[0]<=x0<x1<=safe[2] and safe[1]<=y0<y1<=safe[3]):
            raise ValueError(f'{name} ink {(x0,y0,x1,y1)} exceeds safe area {safe}')
    for i,(name,a) in enumerate(boxes.items()):
        for other,b in list(boxes.items())[i+1:]:
            if min(a[2],b[2])>max(a[0],b[0]) and min(a[3],b[3])>max(a[1],b[1]):
                raise ValueError(f'{name} overlaps {other}')
    if 'formula' in boxes and boxes['formula'][2]-boxes['formula'][0]>.95*(safe[2]-safe[0]):
        raise ValueError('formula ink exceeds 95% of the safe width')
    return dict(safe_xyxy=safe,ink_xyxy=boxes)


class LorenzGraphics:
    def __init__(self,width,out,dist,formula_backend='latex',formula_motion='static',fps=60,*,sampled_label=False):
        if formula_backend not in ('latex','manim'):
            raise ValueError('unsupported formula backend')
        if formula_motion not in ('static','fade') or (formula_motion=='fade' and formula_backend!='manim'):
            raise ValueError('formula fade requires the Manim backend')
        W,H=width,width*16//9; k=W/540; out=Path(out)
        out.mkdir(parents=True,exist_ok=True)
        def px(x): return round(x*k)
        @lru_cache(maxsize=32)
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
        self.strict=W>=1080
        self.sampled_label=sampled_label
        self.size=W,H
        self.static_boxes=[]
        self.last_layout=None
        def text_at(draw,boxes,name,text,x,y,size,col,anchor=None):
            x,y=px(x),px(y)
            draw.text((x,y),text,font=font(size),anchor=anchor,fill=col)
            if self.strict:
                a,b,c,d=text_ink(text,px(size),anchor)
                boxes[name]=(x+a,y+b,x+c,y+d)
        self.text_at=text_at
        for j, shot in enumerate(SHOTS):
            title='规则确定，远期难预测' if j==4 else shot[5]
            note='有限时间数值演示' if j==5 else shot[6]
            layer=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(layer)
            boxes={}
            text_at(d,boxes,'series','MATHEMATICAL WONDERS / 021',238,122,13,(151,182,204),'mt')
            text_at(d,boxes,'title',title,238,153,27,(244,243,231),'mt')
            text_at(d,boxes,'brand','三千弱水杂谈',238,733 if self.strict else 740,14 if self.strict else 15,(167,190,210),'mt')
            self.note_y=712 if self.strict else 717
            if j != 3:
                text_at(d,boxes,'note',note,238,self.note_y,16,(214,230,240),'mt')
            eq=eqs[shot[4]]
            if formula_motion=='static':
                self.place_formula(layer,eq,boxes,px)
            self.static_boxes.append(boxes)
            box=layer.getbbox(); assert box[0]>=43*k and box[2]<=432*k and box[1]>=115*k and box[3]<=758*k,box
            layers.append(Image.alpha_composite(bg,layer))
        logs=np.log10(dist); lo=min(-6.,float(logs.min())); hi=2.; gx,gy,gw,gh=82,626,330,62
        graph=[(px(gx+gw*i/(len(logs)-1)),px(gy+gh*(hi-float(logs[i]))/(hi-lo))) for i in range(0,len(logs),10)]
        self.first=first_sample_above_one(dist)
        self.layers,self.formulas=layers,formulas
        self.eqs,self.motion,self.fps=eqs,motion,fps
        self.px,self.font=px,font
        self.graph,self.log_limits,self.graph_box=graph,(lo,hi),(gx,gy,gw,gh)

    def place_formula(self,layer,eq,boxes,px):
        x,y=px(238)-eq.width//2,px(200)
        layer.alpha_composite(eq,(x,y))
        if self.strict and (bounds:=eq.getchannel('A').getbbox()):
            a,b,c,d=bounds
            boxes['formula']=(x+a,y+b,x+c,y+d)

    def compose(self,rgba,j,n,frame=None,*,geometry_xy=None):
        layers=self.layers; px=self.px
        graph=self.graph; lo,hi=self.log_limits; gx,gy,gw,gh=self.graph_box
        layer=layers[j]
        boxes=self.static_boxes[j].copy()
        if self.motion:
            step=formula_fade_index(frame,self.fps,j)
            formula=SHOTS[j][4]
            eq=self.eqs[formula] if step is None else self.motion[formula][step]
            layer=layer.copy()
            self.place_formula(layer,eq,boxes,px)
        if geometry_xy is None:
            im=Image.alpha_composite(layer,Image.fromarray(rgba))
        else:
            # A native-pitch viewport, never a resized/upscaled geometry image.
            geom=rgba if isinstance(rgba,Image.Image) else Image.fromarray(rgba)
            im=layer.copy()
            im.alpha_composite(geom,geometry_xy)
        d=ImageDraw.Draw(im)
        model_time=f'{n*DT:06.3f}' if self.strict else f'{n*DT:05.2f}'
        self.text_at(d,boxes,'graph_title',f'模型时间 {model_time}   ·   距离的常用对数',gx,604,16,(225,238,248))
        d.rectangle((px(gx),px(gy),px(gx+gw),px(gy+gh)),outline=(73,101,126),width=px(1))
        show=crossing_cue(j,n,self.first)
        if show:
            level=px(gy+gh*hi/(hi-lo))
            d.line((px(gx),level,px(gx+gw),level),fill=(126,105,69),width=px(1))
        d.line(graph,fill=(159,206,229),width=px(2))
        for tick in (-5,0):
            y=px(gy+gh*(hi-tick)/(hi-lo)); d.line((px(gx-3),y,px(gx),y),fill=(135,178,202),width=px(1)); self.text_at(d,boxes,f'tick_{tick}',str(tick).replace('-', '−'),gx-6,gy+gh*(hi-tick)/(hi-lo),15,(225,238,248),'rm')
        pos=px(gx+gw*n*DT/T); d.line((pos,px(gy),pos,px(gy+gh)),fill=(255,206,115),width=px(3))
        self.text_at(d,boxes,'legend','青圆：轨迹一    金方：轨迹二',gx,691,15,(216,234,245))
        if j == 3:
            label=SHOTS[3][6]
            if show:
                label=(f'首次超过 1：模型时刻 {self.first*DT:.3f}' if self.strict
                       else '两条轨迹的距离首次超过 1')
                if self.sampled_label:
                    label=f'采样首次过 1：模型时刻 {self.first*DT:.3f}'
            self.text_at(d,boxes,'note',label,238,self.note_y if self.strict or not show else 716,
                         18 if show else 16,(255,216,150) if show else (214,230,240),'mt')
        if self.strict:
            self.last_layout=ink_receipt(boxes,*self.size)
        return im


def annotation(glb,probe,w):
    def digest(path):
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    receipt=json.loads(probe.with_suffix('.json').read_text())
    if (receipt['source_glb_sha256']!=digest(glb) or receipt['probe_png_sha256']!=digest(probe)
            or receipt['backend']!='Cycles CPU'):
        raise ValueError('Blender marker does not match the Sculta GLB')
    with Image.open(probe) as im:
        if im.mode!='RGBA' or not (box:=im.getchannel('A').getbbox()):
            raise ValueError('empty or opaque-only probe source')
        size=round(w/1080*16)
        mark=im.crop(box).resize((size,size),Image.Resampling.LANCZOS)
    return mark,receipt


def place_graph_probe(image,bead,graphics,k,n,distance):
    """Place the Sculta–Cycles node on the actual log-distance sample (not the plotted decimation)."""
    gx,gy,gw,gh=graphics.graph_box; lo,hi=graphics.log_limits
    mx,my=round(k*(gx+gw*n*DT/T)),round(k*(gy+gh*(hi-np.log10(distance[n]))/(hi-lo)))
    image.alpha_composite(bead,(mx-bead.width//2,my-bead.height//2))
    return [mx,my]
