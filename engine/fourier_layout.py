"""Shared EP050 native typography; graphics only, independent of the 3D backend."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from engine.episode_formula import compile_layer
from engine.fourier_story import SHOTS

FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FADE=.4


def layout(out,w,h,fps,backend,math,*,shots=SHOTS,error_label="离散误差"):
    k=w/540; eqs=[]; motion=[]; formulas=[]; boxes=[]
    for i,source in enumerate(Path('episodes/EP050/formulas.tex').read_text().splitlines()):
        eq,masks,record=compile_layer(source,source,out/f'F{i+1:02}.png',(359*k,89*k),backend,round(FADE*fps))
        eqs.append(eq); motion.append(masks); formulas.append(record)
    yy,xx=np.ogrid[:h,:w]; glow=np.exp(-(((xx-210*k)/(218*k))**2+((yy-458*k)/(278*k))**2))
    warm=np.exp(-(((xx-384*k)/(125*k))**2+((yy-524*k)/(250*k))**2))
    bg=Image.fromarray(np.stack([6+glow*11+warm*8,12+glow*20+warm*2,23+glow*27],-1).astype(np.uint8)).convert('RGBA')
    layers=[]; fades={}
    for j,(a,b,m,idx,title,caption) in enumerate(shots):
        layer=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(layer)
        for text,y,size,col in [('MATHEMATICAL WONDERS   /   050',122,13,(148,185,194)),
                (title,152,28,(248,243,225)),(f'{m} 个旋转项   ·   {error_label} {math["rms_errors"][math["terms"].index(m)]:.5f}',648,18,(172,238,213)),
                (caption,687,20,(225,233,237)),('三千弱水杂谈',730,16,(166,193,205))]:
            pos=(round(238*k),round(y*k)); font=ImageFont.truetype(FONT,round(size*k))
            while True:
                box=d.textbbox(pos,text,font=font,anchor='mt')
                if box[0]>=.08*w and box[2]<=.8*w: break
                size-=1; font=ImageFont.truetype(FONT,round(size*k))
            d.text(pos,text,font=font,anchor='mt',fill=col); boxes.append(list(box))
        eq=eqs[idx]; pos=(round(238*k-eq.width/2),round(195*k))
        if j and shots[j-1][3]!=idx and motion[idx]:
            fades[j]=(Image.alpha_composite(bg,layer),pos,motion[idx])
        layer.alpha_composite(eq,pos)
        x0,y0,x1,y1=layer.getbbox()
        if not (.08*w<=x0<=x1<=.8*w and .12*h<=y0<=y1<=.78*h): raise ValueError((j,layer.getbbox()))
        layers.append(Image.alpha_composite(bg,layer))
    return layers,fades,formulas,boxes
