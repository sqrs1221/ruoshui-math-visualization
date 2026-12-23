"""Independent geometry-to-delivery checks for a native 1080p EP021 Cycles edition."""
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.ndimage import gaussian_filter

from engine.color_pipeline import LUT
from engine.compose_lorenz_blender import geometry_spans
from engine.frame_checkpoint import digest
from engine.lorenz_timeline import SHOTS

# Corresponding native and thumbnail rectangles, with no titles or chart.
BOX=(84,567,867,1200)
THUMB=(28,189,289,400)


def geometry_match(expected, actual):
    """Compare bright geometry, not a large dark canvas; tolerate 4:2:0/CRF."""
    coeff=np.array([.2126,.7152,.0722],np.float32)
    a=gaussian_filter(expected.astype(np.float32)@coeff,.65)
    b=gaussian_filter(actual.astype(np.float32)@coeff,.65)
    mask=(a>35)|(b>35)
    if mask.sum()<12: raise ValueError('no geometry at proxy scale')
    diff=np.abs(a[mask]-b[mask])
    if min(a[mask].std(),b[mask].std())<1: raise ValueError('geometry has no luminance structure')
    corr=float(np.corrcoef(a[mask],b[mask])[0,1])
    mae=float(diff.mean())
    if not np.isfinite(corr) or corr<.90 or mae>9:
        raise ValueError(f'displayed geometry disagrees with source, corr={corr} MAE={mae}')
    return corr,mae


def inspector(roots,r,rows):
    spec,sources,items=geometry_spans(roots,r['trajectory_sha256'],7001,True)
    if spec[:3]!=(1080,1920,60) or sources!=r['geometry_sources'] or len(items)!=2700:
        raise ValueError('wrong original or recovered Cycles geometry spans')
    x,y,z,t=BOX
    Y,X=np.ogrid[y:t,x:z]
    g=np.exp(-(((X-476)/400)**2+((Y-908)/620)**2))
    bg=Image.fromarray(np.stack([5+11*g,10+20*g,21+33*g],-1).astype('uint8')).convert('RGBA')
    stats={'frames':0,'min_correlation':1.,'max_ink_mae':0.,'scope':'Each decoded geometry band compared at 360px portrait width to its authenticated native RGBA source, with compression tolerance; not H.264 pixel equality.'}
    def inspect(f,rgb):
        root,rec,_,_=items[f]
        path=root/rec['path']
        if f!=rec['frame'] or rows[f]['geometry_sha256']!=digest(path):
            raise ValueError(f'wrong input frame: {f}')
        with Image.open(path) as im: crop=im.crop(BOX)
        ref=np.asarray(Image.alpha_composite(bg,crop).convert('RGB'))
        small=np.asarray(Image.fromarray(LUT[ref]).resize((261,211),Image.Resampling.LANCZOS))
        try: corr,err=geometry_match(small,rgb[189:400,28:289])
        except ValueError as exc: raise ValueError(f'frame {f}: {exc}') from exc
        stats.update(frames=f+1,min_correlation=min(stats['min_correlation'],corr),
                     max_ink_mae=max(stats['max_ink_mae'],err))
    return inspect,stats


def captions(out):
    checks=[]
    for j,f in [(0,0),(1,260),(2,648),(3,1010),(3,1594),(4,2060),(5,2699)]:
        rgb=np.asarray(Image.open(out/f'decoded_mobile_{f:04d}.png').convert('RGB'))
        title='规则确定，远期难预测' if j==4 else SHOTS[j][5]
        note='采样首次过 1：模型时刻 21.560' if f==1594 else ('有限时间数值演示' if j==5 else SHOTS[j][6])
        for text,y,size,top,end in [(title,153,27,99,125),(note,712,18 if f==1594 else 16,473,489),('三千弱水杂谈',733,14,488,500)]:
            ref=Image.new('L',(1080,3*(end-top)))
            font=ImageFont.truetype('/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',size*2,index=2)
            ImageDraw.Draw(ref).text((476,y*2-top*3),text,font=font,anchor='mt',fill=255)
            src=np.asarray(ref.resize((360,end-top),Image.Resampling.LANCZOS))>130
            pix=rgb[top:end].max(2)>105
            iou=float((src&pix).sum()/max(1,(src|pix).sum()))
            if iou<.60: raise ValueError(f'wrong Chinese glyphs at {f}: {text}, {iou}')
            checks.append(dict(frame=f,text=text,proxy_mask_iou=iou))
    return checks


def formula_ids(base,out,formulas):
    """Identify each stable decoded formula using the regenerated Manim alpha ink."""
    refs=[]
    for i,row in enumerate(formulas,1):
        w,h=row['display_size']
        with Image.open(base/f'F{i:02d}-manim.png') as im:
            ink=im.getchannel('A').resize((w,h),Image.Resampling.LANCZOS)
        native=Image.new('L',(1080,1920)); native.paste(ink,(476-w//2,400))
        refs.append(np.asarray(native.resize((360,640),Image.Resampling.LANCZOS))[132:189,28:289]>130)
    checks=[]
    for f,i in [(0,3),(260,1),(648,2),(1010,3)]:
        with Image.open(out/f'decoded_mobile_{f:04d}.png') as im:
            mask=np.asarray(im.convert('RGB'))[132:189,28:289].max(2)>125
        scores=[float(np.sum(v&mask)/max(1,np.sum(v|mask))) for v in refs]
        if int(np.argmax(scores))+1!=i or scores[i-1]<.55:
            raise ValueError(f'wrong formula at frame {f}, expected F{i:02d}: {scores}')
        checks.append(dict(frame=f,expected=f'F{i:02d}',template_iou=scores))
    return checks
