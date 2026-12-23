"""EP021 VTK geometry, never spliced with the separate Blender Cycles frame archive.

Release compatibility version:
python -m engine.lorenz_preview --native --width 1080 --fps 60 --glb sphere.glb --probe probe.png --out renders/EP021_native_vtk
"""
import argparse,hashlib,json,subprocess,time
from pathlib import Path
import numpy as np
from PIL import Image
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from engine.lorenz import verify,DT,T
from engine.lorenz_timeline import SHOTS,frame_state
from engine.lorenz_graphics import LorenzGraphics
from engine.score import make_score
from engine.vtk_preview import actor,set_path,tube,transparent_scene
from engine.color_pipeline import LUT,MATRIX_FILTER,COLOR_ARGS,assert_metadata
from engine.join_preview import check_video,check_audio


def digest(path):
    with Path(path).open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()


def native_window(w,h,box,cx,cy):
    """Parallel camera on a subrectangle, at the *same* final pixel pitch.

    VTK's window centre is in normalised camera units, positive up/right;
    a positive value shifts the object origin negatively on that axis.
    Coordinates of box are edge-based, from the top of the portrait.
    """
    x,y,r,b=box
    if not 0<=x<r<=w or not 0<=y<b<=h: raise ValueError('invalid native viewport')
    return (1-2*((1-cx)*w/2-x)/(r-x),
            2*((1+cy)*h/2-y)/(b-y)-1,(b-y)/h)


def annotation(glb,probe,w):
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


def render(width=540,fps=30,out='renders/EP021_lorenz',first=0,last=45,*,native=False,glb=None,probe=None):
    if width not in (540,720,1080,2160) or fps not in (30,60): raise ValueError('unsupported native specification')
    if not 0<=first<last<=45 or any(round(t*fps)!=t*fps for t in (first,last)): raise ValueError('invalid frame interval')
    if native and (width<1080 or fps!=60 or not glb or not probe):
        raise ValueError('native edition requires at least 1080p60 and verified Sculta/Blender sources')
    start=time.monotonic(); W,H,FPS=width,width*16//9,fps; k=W/540
    f0,f1=round(first*FPS),round(last*FPS); total=f1-f0
    paths,dist,math=verify(); out=Path(out); out.mkdir(parents=True,exist_ok=True); (out/'report.json').unlink(missing_ok=True)
    np.savez_compressed(out/'trajectory.npz',t=np.arange(len(paths))*DT,paths=paths,distance=dist)
    backend='manim' if native else 'latex'
    motion='fade' if native else 'static'
    graphics=LorenzGraphics(W,out,dist,backend,motion,fps,sampled_label=native); formulas=graphics.formulas
    # Frustum crop, not low-res offscreen content resized to portrait.
    crop=tuple(round(v*k) for v in (36,275,440,602)) if native else (0,0,W,H)
    x0,y0,x1,y1=crop; rw,rh=x1-x0,y1-y0
    cx,cy,scale_factor=native_window(W,H,crop,.12,-.07 if native else -.01)
    r,win=transparent_scene(rw,rh)
    coords=(paths-np.array([0,0,25]))/8; colors=[(.09,.85,1.),(1.,.43,.12)]
    context=vtk.vtkPolyData(); set_path(context,coords[::3,0]); r.AddActor(tube(context,(.08,.23,.37),.022))
    markers=[]; trails=[]; mesh=None; probe_info=None; score_meta=None
    if native:
        from engine.sculta_asset import load_node
        sphere,mesh=load_node(glb,radius=.12)
        bead,probe_info=annotation(Path(glb),Path(probe),W)
    for i,col in enumerate(colors):
        if i==0 and native:
            sph=sphere
        else:
            sph=vtk.vtkSphereSource() if i==0 else vtk.vtkCubeSource()
            if i==0: sph.SetRadius(.12); sph.SetThetaResolution(16); sph.SetPhiResolution(12)
            else: sph.SetXLength(.19); sph.SetYLength(.19); sph.SetZLength(.19)
        obj=actor(sph,col,.1); r.AddActor(obj); markers.append(obj)
        poly=vtk.vtkPolyData(); trails.append(poly); r.AddActor(tube(poly,col,.047))
    for pos,col,power in [((4,-6,7),(.8,.9,1),1.8),((-5,4,3),(1,.7,.4),1.4)]:
        light=vtk.vtkLight(); light.SetLightTypeToSceneLight(); light.SetPosition(*pos); light.SetFocalPoint(0,0,0); light.SetColor(*col); light.SetIntensity(power); r.AddLight(light)
    cam=r.GetActiveCamera(); cam.ParallelProjectionOn(); cam.SetWindowCenter(cx,cy)
    grab=vtk.vtkWindowToImageFilter(); grab.SetInput(win); grab.SetInputBufferTypeToRGBA(); grab.ReadFrontBufferOff(); grab.ShouldRerenderOff()
    if native:
        from engine.lorenz_score import make_lorenz_score
        score,score_meta=make_lorenz_score(out/'score.wav',dist)
    else:
        score=make_score(out/'score.wav')
    af=f'atrim=start_sample={f0*48000//fps}:end_sample={f1*48000//fps},asetpts=PTS-STARTPTS'
    if not native: af+=',volume=10.4dB'
    target=out/'preview.mp4'; pending=out/'preview.pending.mp4'; pending.unlink(missing_ok=True)
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-xerror','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-i',str(score),'-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','2','-preset','veryfast','-crf','15' if native else '18','-pix_fmt','yuv420p',*COLOR_ARGS,'-af',af,'-c:a','aac','-b:a','320k' if native else '192k','-movflags','+faststart',str(pending)],stdin=subprocess.PIPE)
    bounds=[]; rows=[]; lut=LUT.tolist()*3
    keyframes={f0,f1-1,*[round((s[0]+.7)*FPS) for s in SHOTS]}
    if score_meta:
        cue=score_meta['cue_frame']
        keyframes.update((cue-1,cue,cue+1,FPS*9+24))
    capture=sorted(f for f in keyframes if f0<=f<f1)
    allp=coords.reshape(-1,3)
    try:
        try:
            for f in range(f0,f1):
                t=f/FPS; j,model,n=frame_state(f,FPS,DT,len(paths))
                for i in range(2):
                    markers[i].SetPosition(*coords[n,i]); set_path(trails[i],coords[max(0,n-400):n+1:2,i])
                angle=(.48 if native else 0.)+.18*np.sin(2*np.pi*t/45); back=np.array([np.sin(angle),-np.cos(angle),.18]); back/=np.linalg.norm(back); right=np.cross([0.,0.,1.],back); right/=np.linalg.norm(right); up=np.cross(back,right)
                x,y=allp@right,allp@up; focal=(x.max()+x.min())/2*right+(y.max()+y.min())/2*up
                scale=max(((x.max()-x.min())/2+.17)/(W/H*.62),((y.max()-y.min())/2+.17)/.28)
                cam.SetFocalPoint(*focal); cam.SetPosition(*(focal+12*back)); cam.SetViewUp(*up); cam.SetParallelScale(scale*scale_factor); r.ResetCameraClippingRange(); win.Render(); grab.Modified(); grab.Update()
                rgba=vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(rh,rw,4)[::-1]
                geom=Image.fromarray(rgba)
                bb=geom.getchannel('A').getbbox()
                if not bb or min(bb[0],bb[1],rw-bb[2],rh-bb[3])<=0:
                    raise ValueError(f'empty or clipped mathematical geometry at frame {f}: {bb}')
                box=[bb[0]+x0,bb[1]+y0,bb[2]+x0,bb[3]+y0] # half-open, native portrait coordinates
                if not (43*k<=box[0]<box[2]<=432*k and 284*k<=box[1]<box[3]<= (600 if native else 620)*k):
                    raise ValueError(f'geometry outside safe area at frame {f}: {box}')
                bounds.append([box[0],box[2]-1,box[1],box[3]-1]) # historical order [xmin,xmax,ymin,ymax]
                im=graphics.compose(geom,j,n,frame=f,geometry_xy=(x0,y0))
                if native:
                    # This is a graph reading aid (not a third orbit). Its y-coordinate is the
                    # log of the actual current sample, not the decimated line's interpolation.
                    gx,gy,gw,gh=graphics.graph_box; lo,hi=graphics.log_limits
                    mx,my=round(k*(gx+gw*n*DT/T)),round(k*(gy+gh*(hi-np.log10(dist[n]))/(hi-lo)))
                    im.alpha_composite(bead,(mx-bead.width//2,my-bead.height//2))
                    row={'frame':f,'sample':n,'shot':j,'alpha_bbox':box,'graph_probe_xy':[mx,my],
                         'overlay_ink':graphics.last_layout}
                    rows.append(row)
                if f in capture: im.save(out/f'frame_{f:04}.png')
                enc.stdin.write(im.convert('RGB').point(lut).tobytes())
                if (f-f0)%120==0: print(f'{f-f0}/{total}',flush=True)
        finally:
            enc.stdin.close(); code=enc.wait(); win.Finalize()
            if code: raise RuntimeError('encoder failed')
        check_video(pending,W,fps,total); audio=check_audio(pending,(f1-f0)*48000//fps)
        info=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(pending)])); v=next(s for s in info['streams'] if s['codec_type']=='video')
        metadata=assert_metadata(v); pending.replace(target)
    finally: pending.unlink(missing_ok=True)
    report={'status':'NATIVE_COMPATIBILITY_RENDER' if native else 'PREVIEW_ONLY','frames':len(bounds),'width':W,'height':H,'fps':FPS,'duration':last-first,'source_interval':[first,last],'math':math,'formulas':formulas,'reference_frames':capture,'color_metadata':metadata,'alpha_bounds_min':np.min(bounds,0).tolist(),'alpha_bounds_max':np.max(bounds,0).tolist(),'sha256':digest(target),'trajectory_sha256':digest(out/'trajectory.npz'),'elapsed_seconds':round(time.monotonic()-start,2)}
    if native:
        report.update(frame_records=rows,formula_backend=backend,formula_motion=motion,score=score_meta,audio=audio,
                      render_identity={'backend':'VTK native trajectory geometry; Sculta GLB round orbit marker; Blender Cycles graph probe',
                        'vtk_version':vtk.vtkVersion.GetVTKVersion(),'native_pitch_viewport_xyxy':crop,'score_sha256':digest(score),
                        'source_inputs':'computed model samples; no archived video or Blender trajectory frames spliced',
                        'sculta_node':mesh,'blender_graph_probe':probe_info},
                      physical_phone='NOT_RUN',formal_master='NOT_RUN')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print({k:report[k] for k in ('status','frames','width','height','fps','sha256','elapsed_seconds')},flush=True)
    return report


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--width',type=int,choices=[540,720,1080,2160],default=540); p.add_argument('--fps',type=int,choices=[30,60],default=30); p.add_argument('--out',default='renders/EP021_lorenz'); p.add_argument('--start',type=float,default=0); p.add_argument('--end',type=float,default=45)
    p.add_argument('--native',action='store_true',help='unified native compatibility edition with true Sculta/Blender/Manim assets and kinetic score')
    p.add_argument('--glb',type=Path); p.add_argument('--probe',type=Path)
    a=p.parse_args(); render(a.width,a.fps,a.out,a.start,a.end,native=a.native,glb=a.glb,probe=a.probe)
