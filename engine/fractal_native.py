"""EP011: a native 40-second, episode-plan-accurate Mandelbrot production.

The zoom is computed at one complex sample per *displayed* panel pixel. The three
relief sections use a finite mesh and actual lights. No cooked frames are inputs.
"""
import argparse
from functools import lru_cache
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from engine.color_pipeline import COLOR_ARGS, MATRIX_FILTER, LUT
from engine.episode_formula import compile_layer
from engine.fractal_preview import mesh
from engine.fractal_story import orbit
from engine.fractal_zoom import START, END, FONT, native_pixels
from engine.fractal_panel_cache import panel as zoom_panel, sentinel_pixels
from engine.fractal_extended import kernel, pixels as extended_pixels
from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import make_cued_score
from engine.vtk_preview import transparent_scene

FPS,T=60,40


def raster_layout(width):
    """Physical output pixels; no frame, field or relief is resized to reach this size."""
    if width not in (1080,2160):
        raise ValueError('supported portrait widths are 1080 and 2160')
    k=width//1080
    return k,width,1920*k,672*k,140*k,584*k


SHOTS=[
 (0,2,2,'边界深处，还有什么？','这些山脊不是山：高度只表示逃逸的快慢。','01  /  边界浮雕'),
 (2,8,0,'每一点，都是一个起点吗？','每个点给出参数 c，轨道却都从零开始。','02  /  参数平面'),
 (8,15,0,'同一条规则，三种轨迹','金珠标出当前迭代值；连线不是连续运动。','03  /  逐步迭代'),
 (15,33,0,'沿着边界，再靠近一点','深蓝：在当前步数内，尚未观察到逃逸。','04  /  数值深潜'),
 (33,36,1,'越过半径 2，就会逃逸','必须严格大于 2：取 c = −2，轨道停在 2。','05  /  逃逸判据'),
 (36,40,2,'没逃逸，就一定有界吗？','c = 0.2501：前 256 步未逃逸，第 312 步才越界。','06  /  有限与无限')]
FRAMES=[0,119,120,240,479,480,680,899,900,1180,1450,1720,1979,1980,2060,2160,2220,2399]


@lru_cache(None)
def font(size):
    return ImageFont.truetype(FONT,size)


def text_at(draw,xy,text,size,colour,anchor='mt',limit=750):
    while draw.textbbox(xy,text,font=font(size),anchor=anchor)[2]-draw.textbbox(xy,text,font=font(size),anchor=anchor)[0]>limit:
        size-=1
        if size<18: raise ValueError('label not fit')
    box=draw.textbbox(xy,text,font=font(size),anchor=anchor)
    draw.text(xy,text,font=font(size),fill=colour,anchor=anchor)
    return box


def base_layers(out,width):
    scale,W,H,_,_,_=raster_layout(width)
    sy,sx=np.ogrid[:H,:W]; g=np.exp(-(((sx/scale-445)/445)**2+((sy/scale-947)/640)**2))
    bg=Image.fromarray(np.stack([6+9*g,13+18*g,26+26*g],axis=-1).astype('uint8')).convert('RGBA')
    formulas=[]; motions=[]; eqs=[]
    lines=Path('episodes/EP011/formulas.tex').read_text().splitlines()
    for i,src in enumerate(lines):
        eq,m,rec=compile_layer(src,src,out/f'F{i+1:02}.png',(718*scale,140*scale),'manim',24)
        eqs.append(eq); motions.append(m); formulas.append(rec)
    sheets=[]; moving={}; text_boxes=[]
    for j,(_,_,k,title,caption,tag) in enumerate(SHOTS):
        overlay=Image.new('RGBA',(W,H)); d=ImageDraw.Draw(overlay)
        for s,y,size,col in [('MATHEMATICAL WONDERS    /    011',237,25,'#9abdc7'),
                             (title,299,51,'#f8eddb'),(tag,1311,32,'#a9e0dc'),(caption,1380,38,'#e2edf1'),
                             ('三千弱水杂谈',1463,29,'#a1bacb')]:
            box=text_at(d,(476*scale,y*scale),s,size*scale,col,limit=750*scale); text_boxes.append([j,s,*box])
        box=overlay.getbbox()
        if not (W*.08<=box[0] and box[2]<=W*.8 and H*.12<=box[1] and box[3]<=H*.78): raise ValueError(box)
        eq=eqs[k]; pos=(476*scale-eq.width//2,389*scale)
        text_only=Image.alpha_composite(bg,overlay)
        if j and k!=SHOTS[j-1][2]: moving[j]=(text_only,pos,motions[k])
        overlay.alpha_composite(eq,pos)
        sheets.append(Image.alpha_composite(bg,overlay))
    return sheets,moving,formulas,text_boxes


class Relief:
    def __init__(self,panel_size):
        P=self.panel_size=panel_size
        self.r,self.win=transparent_scene(P,P); self.meshes=[]
        for pos,col,powr in [((-3,-4,8),(.77,.95,1),1.1),((4,1,5),(1,.72,.4),.9)]:
            light=vtk.vtkLight();light.SetLightTypeToSceneLight();light.SetPosition(*pos);light.SetFocalPoint(0,0,0);light.SetColor(*col);light.SetIntensity(powr);self.r.AddLight(light)
        self.cam=self.r.GetActiveCamera();self.cam.ParallelProjectionOn()
        self.grab=vtk.vtkWindowToImageFilter();self.grab.SetInput(self.win);self.grab.SetInputBufferTypeToRGBA();self.grab.ReadFrontBufferOff()
        self.objs={}
        for span in (.06,.008):
            elem,coords,meta=mesh(END,span)
            self.objs[span]=(elem,coords)
            self.meshes.append(meta)
        self.current=None

    def image(self,span,u,elev0,elev1,a0,a1):
        P=self.panel_size
        obj,xyz=self.objs[span]
        if self.current is not obj:
            if self.current is not None: self.r.RemoveActor(self.current)
            self.r.AddActor(obj); self.current=obj
        q=(1-math.cos(math.pi*u))/2
        e=math.radians(elev0+(elev1-elev0)*q); a=math.radians(a0+(a1-a0)*q)
        back=np.array([math.cos(e)*math.sin(a),-math.cos(e)*math.cos(a),math.sin(e)])
        right=np.cross([0.,0.,1.],back);right/=np.linalg.norm(right);up=np.cross(back,right)
        h=xyz@right;v=xyz@up
        focal=(h.max()+h.min())/2*right+(v.max()+v.min())/2*up+.35*back
        scale=max(np.ptp(h),np.ptp(v))/(2*.962)
        self.cam.SetFocalPoint(*focal);self.cam.SetPosition(*(focal+12*back));self.cam.SetViewUp(*up);self.cam.SetParallelScale(scale)
        self.r.ResetCameraClippingRange();self.win.Render();self.grab.Modified();self.grab.Update()
        rgba=vtk_to_numpy(self.grab.GetOutput().GetPointData().GetScalars()).reshape(P,P,4)[::-1]
        im=Image.fromarray(np.ascontiguousarray(rgba))
        b=im.getchannel('A').getbbox()
        if not b or min(b[:2])<=0 or max(b[2:])>=P: raise ValueError(('clipped or empty relief',b))
        return im


def parameter_map(probe,width):
    k,_,_,P,_,_=raster_layout(width)
    count,rgb=(extended_pixels(START,3.25,P,256) if width==2160 else native_pixels(START,3.25,P,256,'float64')); im=Image.fromarray(rgb).convert('RGBA')
    d=ImageDraw.Draw(im); xc=round((.5-START.real/3.25)*P-.5); yc=round((.5+START.imag/3.25)*P-.5)
    d.line((0,yc,P-1,yc),fill='#798d98',width=k); d.line((xc,0,xc,P-1),fill='#798d98',width=k)
    for c,label in [(-1+0j,'−1'),(1j,'i'),(1+1j,'1 + i')]:
        x=round((.5+(c.real-START.real)/3.25)*P-.5); y=round((.5-(c.imag-START.imag)/3.25)*P-.5)
        im.alpha_composite(probe,(x-probe.width//2,y-probe.height//2))
        anchor='rt' if x>P*.78 else 'lt'; dx=(-13 if anchor=='rt' else 13)*k
        d.text((x+dx,y+13*k),label,anchor=anchor,font=font(30*k),fill='#fff0cc',stroke_width=2*k,stroke_fill='#152030')
    d.text((P-10*k,P-10*k),'Re(c) →',anchor='rb',font=font(25*k),fill='#c9d9dd',stroke_width=2*k,stroke_fill='#0c2333')
    d.text((8*k,7*k),'↑ Im(c)',font=font(25*k),fill='#c9d9dd',stroke_width=2*k,stroke_fill='#0c2333')
    return im


def orbit_map(f,probe,width):
    k,_,_,P,_,_=raster_layout(width)
    im=Image.new('RGBA',(P,P),(10,25,39,255));d=ImageDraw.Draw(im)
    for j,(c,label,conclusion) in enumerate([(-1+0j,'c = −1','从起点开始二周期'),(1j,'c = i','从第二步起二周期'),(1+1j,'c = 1 + i','第二步越过半径 2')]):
        pts=orbit(c); row=j*224*k; at=min(f//47,len(pts)-1); origin=(422*k,row+146*k); unit=35*k
        xy=[(round(origin[0]+z.real*unit),round(origin[1]-z.imag*unit)) for z in pts[:at+1]]
        d.line((305*k,origin[1],620*k,origin[1]),fill='#355468',width=2*k);d.line((origin[0],row+13*k,origin[0],row+208*k),fill='#355468',width=2*k)
        d.text((19*k,row+30*k),label,font=font(34*k),fill='#f8e7cb')
        note=conclusion if at==len(pts)-1 else f'第 {at} 步'
        d.text((19*k,row+103*k),note,font=font(24*k),fill='#a9c9ce')
        if len(xy)>1:d.line(xy,fill='#55d6c6',width=3*k)
        for x,y in xy: d.ellipse((x-4*k,y-4*k,x+4*k,y+4*k),fill='#6dd1ce')
        x,y=xy[-1];im.alpha_composite(probe,(x-probe.width//2,y-probe.height//2))
        if j<2:d.line((13*k,row+219*k,P-13*k,row+219*k),fill='#2b4454',width=2*k)
    return im


def render(out,glb,probe_path,width=1080,zoom_cache=None):
    k,W,H,P,X,Y=raster_layout(width)
    sent=sentinel_pixels(k)
    refs=sorted(set(FRAMES).union((1573,1791,1876) if k==2 else ()))
    start=time.monotonic();out=Path(out);out.mkdir(exist_ok=True,parents=True)
    ready=out/'report.json';ready.unlink(missing_ok=True)
    probe_info=json.loads(probe_path.with_suffix('.json').read_text())
    if probe_info['source_glb_sha256']!=digest(glb) or probe_info['probe_png_sha256']!=digest(probe_path): raise ValueError('GLB/probe receipt mismatch')
    with Image.open(probe_path) as im:
        if im.mode!='RGBA':raise ValueError('need transparent Sculta probe rendered in Blender')
        box=im.getchannel('A').getbbox()
        if not box:raise ValueError('empty Blender probe')
        if min(box[2]-box[0],box[3]-box[1])<22*k:raise ValueError('Blender source below sprite resolution')
        probe=im.crop(box).resize((22*k,22*k),Image.Resampling.LANCZOS)
    sheets,fade,formulas,boxes=base_layers(out,width)
    relief=Relief(P); plane=parameter_map(probe,width);score,music=make_cued_score(out/'score.wav',1980,11033,40,duration_seconds=40,closing_seconds=39)
    target=out/'preview.mp4';pending=out/'preview.pending.mp4'
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(score),'-map','0:v:0','-map','1:a:0','-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',*COLOR_ARGS,'-c:a','aac','-b:a','320k','-movflags','+faststart',str(pending)],stdin=subprocess.PIPE)
    trace=[]; last_orbit=None; last_shot=None
    # Colour-convert static pages once; only changed panel/formula pixels need the LUT again.
    def coded(im): return im.convert('RGB').point(LUT.tolist()*3)
    try:
        try:
            for f in range(FPS*T):
                j=next(i for i,s in enumerate(SHOTS) if s[0]*FPS<=f<s[1]*FPS); s=SHOTS[j]
                fi=f-s[0]*FPS;u=fi/((s[1]-s[0])*FPS-1)
                if j!=last_shot:
                    page=np.asarray(coded(sheets[j])).copy()
                    last_shot=j
                if j in fade and fi<24:
                    text_only,pos,layers=fade[j]; eq=layers[fi]
                    tile=text_only.crop((pos[0],pos[1],pos[0]+eq.width,pos[1]+eq.height)); tile.alpha_composite(eq)
                    page[pos[1]:pos[1]+eq.height,pos[0]:pos[0]+eq.width]=np.asarray(coded(tile))
                elif j in fade and fi==24:
                    _,pos,layers=fade[j]; w,h=layers[-1].size
                    tile=sheets[j].crop((*pos,pos[0]+w,pos[1]+h))
                    page[pos[1]:pos[1]+h,pos[0]:pos[0]+w]=np.asarray(coded(tile))
                if j in (0,4,5):
                    args=(.008,u,40,63,-22,6) if j==0 else ((.06,u,43,55,-16,9) if j==4 else (.008,u,58,40,9,-22))
                    panel=relief.image(*args)
                elif j==1:panel=plane
                elif j==2:
                    step=fi//47
                    if last_orbit!=step: orbit_im=orbit_map(fi,probe,width);last_orbit=step
                    panel=orbit_im
                else:
                    row,rgb=zoom_panel(fi,P,zoom_cache)
                    trace.append(row); span=row['span']; n=row['limit']
                    panel=Image.fromarray(rgb)
                    d=ImageDraw.Draw(panel);d.rounded_rectangle((7*k,7*k,385*k,59*k),radius=13*k,fill=(8,25,38))
                    d.text((20*k,14*k),f'{3.25/span:6.2f} ×     /     {n} 步',font=font(28*k),fill='#f4dba5')
                # Composite at the canvas pixel pitch, never enlarge an old field or video.
                if panel.mode=='RGBA':
                    src=sheets[j].crop((X,Y,X+P,Y+P)); src.alpha_composite(panel);panel=src
                if f in refs:
                    ref=sheets[j].copy()
                    if j in fade and fi<24:
                        text_only,pos,layers=fade[j];ref=text_only.copy();ref.alpha_composite(layers[fi],pos)
                    ref.paste(panel,(X,Y));ref.convert('RGB').save(out/f'frame_{f:04}.png')
                page[Y:Y+P,X:X+P]=np.asarray(coded(panel));enc.stdin.write(memoryview(page))
                if f%240==0:print(f'{f}/{FPS*T}',flush=True)
        finally:
            enc.stdin.close();code=enc.wait();relief.win.Finalize()
            if code:raise RuntimeError('H.264/AAC encoding failed')
        if len(trace)!=1080 or any(x['span']<=y['span'] for x,y in zip(trace,trace[1:])):raise ValueError('zoom trace inconsistent')
        check_video(pending,W,FPS,T*FPS);audio=check_audio(pending,T*48000);pending.replace(target)
    finally:pending.unlink(missing_ok=True)
    tp=out/'zoom.json'; tp.write_text(json.dumps({'size':P,'sentinel_xy':sent,'rows':trace},separators=(',',':'))+'\n')
    r={'status':'COMPATIBILITY_RENDERED' if width==1080 else 'NATIVE_4K_ENGINEERING_RENDERED','width':W,'height':H,'fps':FPS,'frames':T*FPS,'duration':T,'source_interval':[0,T],
       'sha256':digest(target),'score_sha256':digest(score),'audio':audio,'score':music,'formula_backend':'manim','formulas':formulas,'text_boxes':boxes,
       'panel_xywh':[X,Y,P,P],'zoom_frames':len(trace),'zoom_trace_sha256':digest(tp),'meshes':relief.meshes,'probe':probe_info,
       'reference_frames':refs,'field_kernel':kernel()[1] if width==2160 else {'recurrence':'binary64'},'elapsed_seconds':round(time.monotonic()-start,2)}
    ready.write_text(json.dumps(r,indent=2)+'\n');print('Completed native render:',r['sha256'],flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=Path,required=True);p.add_argument('--glb',type=Path,required=True);p.add_argument('--probe',type=Path,required=True)
    p.add_argument('--width',type=int,choices=(1080,2160),default=1080)
    p.add_argument('--zoom-cache',type=Path,help='lossless, versioned native fields, optional')
    a=p.parse_args();render(a.out,a.glb,a.probe,a.width,a.zoom_cache)
