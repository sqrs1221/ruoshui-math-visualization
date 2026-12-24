"""EP011: a native 40-second, episode-plan-accurate Mandelbrot production.

The zoom is computed at one complex sample per *displayed* panel pixel. The three
relief sections use a finite mesh and actual lights. No cooked frames are inputs.
"""
import argparse
import json
import math
from pathlib import Path
import subprocess
import time

import numpy as np
from PIL import Image
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from engine.color_pipeline import COLOR_ARGS, MATRIX_FILTER
from engine.fractal_preview import mesh
from engine.fractal_zoom import END
from engine.fractal_panel_cache import panel as zoom_panel, sentinel_pixels
from engine.fractal_extended import kernel
from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import make_cued_score
from engine.vtk_preview import transparent_scene

from engine.fractal_layers import (FPS,T,FRAMES,SHOTS,base_layers,compose_pages,font,
                                  load_probe,orbit_map,parameter_map,raster_layout,text_at)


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


def render(out,glb,probe_path,width=1080,zoom_cache=None):
    k,W,H,P,X,Y=raster_layout(width)
    sent=sentinel_pixels(k)
    refs=sorted(set(FRAMES).union((1573,1791,1876) if k==2 else ()))
    start=time.monotonic();out=Path(out);out.mkdir(exist_ok=True,parents=True)
    ready=out/'report.json';ready.unlink(missing_ok=True)
    probe,probe_info=load_probe(glb,probe_path,k)
    sheets,fade,formulas,boxes=base_layers(out,width)
    relief=Relief(P); plane=parameter_map(probe,width);score,music=make_cued_score(out/'score.wav',1980,11033,40,duration_seconds=40,closing_seconds=39)
    target=out/'preview.mp4';pending=out/'preview.pending.mp4'
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(score),'-map','0:v:0','-map','1:a:0','-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',*COLOR_ARGS,'-c:a','aac','-b:a','320k','-movflags','+faststart',str(pending)],stdin=subprocess.PIPE)
    trace=[]
    def relief_frame(j,f,u):
        args=(.008,u,40,63,-22,6) if j==0 else ((.06,u,43,55,-16,9) if j==4 else (.008,u,58,40,9,-22))
        return relief.image(*args)
    try:
        try:
            for page in compose_pages(out,width,probe,plane,sheets,fade,refs,trace,relief_frame=relief_frame,
                                      zoom_frame=lambda fi,P:zoom_panel(fi,P,zoom_cache)):
                enc.stdin.write(memoryview(page))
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
