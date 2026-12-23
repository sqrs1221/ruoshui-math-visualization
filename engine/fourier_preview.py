"""EP050: native, computed Fourier drawing with a matched pen, TeX layers and score."""
import argparse,json,subprocess,time
from pathlib import Path
import numpy as np
import vtk
from vtk.util.numpy_support import vtk_to_numpy
from PIL import Image,ImageDraw,ImageFont
from engine.fourier import verify,reconstruct
from engine.vtk_preview import actor,set_lines,transparent_scene
from engine.color_pipeline import LUT,MATRIX_FILTER,COLOR_ARGS
from engine.episode_formula import compile_layer
from engine.fourier_story import SHOTS,DURATION,REVEAL,GAIN,state,chain_at,growing_trace,residual_vectors
from engine.frame_checkpoint import digest
from engine.join_preview import check_audio,check_video
from engine.sculta_asset import load_node
from engine.score import make_score

FONT='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
FADE=.4


def xyz(z):
    return np.column_stack((np.real(z),np.imag(z),np.zeros(len(z))))


def line_actor(poly,color,width):
    mapper=vtk.vtkPolyDataMapper(); mapper.SetInputData(poly); obj=vtk.vtkActor(); obj.SetMapper(mapper)
    p=obj.GetProperty(); p.SetColor(*color); p.SetLineWidth(width); p.LightingOff()
    return obj


def layout(out,w,h,fps,backend,math):
    k=w/540; eqs=[]; motion=[]; formulas=[]; boxes=[]
    for i,source in enumerate(Path('episodes/EP050/formulas.tex').read_text().splitlines()):
        eq,masks,record=compile_layer(source,source,out/f'F{i+1:02}.png',(359*k,89*k),backend,round(FADE*fps))
        eqs.append(eq); motion.append(masks); formulas.append(record)
    yy,xx=np.ogrid[:h,:w]; glow=np.exp(-(((xx-210*k)/(218*k))**2+((yy-458*k)/(278*k))**2))
    warm=np.exp(-(((xx-384*k)/(125*k))**2+((yy-524*k)/(250*k))**2))
    bg=Image.fromarray(np.stack([6+glow*11+warm*8,12+glow*20+warm*2,23+glow*27],-1).astype(np.uint8)).convert('RGBA')
    layers=[]; fades={}
    for j,(a,b,m,idx,title,caption) in enumerate(SHOTS):
        layer=Image.new('RGBA',(w,h)); d=ImageDraw.Draw(layer)
        for text,y,size,col in [('MATHEMATICAL WONDERS   /   050',122,13,(148,185,194)),
                (title,152,28,(248,243,225)),(f'{m} 个旋转项   ·   离散误差 {math["rms_errors"][math["terms"].index(m)]:.5f}',648,18,(172,238,213)),
                (caption,687,20,(225,233,237)),('三千弱水杂谈',730,16,(166,193,205))]:
            pos=(round(238*k),round(y*k)); font=ImageFont.truetype(FONT,round(size*k))
            while True:
                box=d.textbbox(pos,text,font=font,anchor='mt')
                if box[0]>=.08*w and box[2]<=.8*w: break
                size-=1; font=ImageFont.truetype(FONT,round(size*k))
            d.text(pos,text,font=font,anchor='mt',fill=col); boxes.append(list(box))
        eq=eqs[idx]; pos=(round(238*k-eq.width/2),round(195*k))
        if j and SHOTS[j-1][3]!=idx and motion[idx]:
            fades[j]=(Image.alpha_composite(bg,layer),pos,motion[idx])
        layer.alpha_composite(eq,pos)
        x0,y0,x1,y1=layer.getbbox()
        if not (.08*w<=x0<=x1<=.8*w and .12*h<=y0<=y1<=.78*h): raise ValueError((j,layer.getbbox()))
        layers.append(Image.alpha_composite(bg,layer))
    return layers,fades,formulas,boxes


def render(width=540,fps=30,out='renders/EP050_fourier',glb=None,formula_backend='latex',score_preset='legacy',first=0,last=45,*,probe=None):
    if width not in (540,720,1080,2160) or fps not in (30,60) or not 0<=first<last<=DURATION or any(t*fps!=round(t*fps) for t in [first,last]):
        raise ValueError('invalid render specification or nonintegral interval')
    if probe is not None and (width<1080 or fps!=60 or not glb or formula_backend!='manim' or score_preset!='kinetic'):
        raise ValueError('native production uses verified GLB/probe, true TeX/Manim and original kinetic score')
    start=time.monotonic(); w,h=width,width*16//9; resolution=w/540; total=round((last-first)*fps)
    z,center,k,c,math=verify(); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    target=out/'preview.mp4'; pending=out/'preview.pending.mp4'; pending.unlink(missing_ok=True); (out/'report.json').unlink(missing_ok=True)
    np.savez_compressed(out/'coefficients.npz',outline=z,center=center,frequencies=k,coefficients=c)
    layers,fades,formulas,text_boxes=layout(out,w,h,fps,formula_backend,math)
    # The VTK subfrustum samples linework at its final pixel pitch. No 1080p
    # image is used as input, nor is any crop enlarged. Static type plates are
    # cached, but each frame still advances the camera, phase and pen.
    crop=(round(.072*w),round(.296*h),round(.808*w),round(.68*h)) if probe else (0,0,w,h)
    l,t0,r0,b=crop; rw,rh=r0-l,b-t0
    from engine.vtk_preview import native_window
    cx,cy,pitch=native_window(w,h,crop,.12,0.)
    r,win=transparent_scene(rw,rh,automatic_lights=True)
    polys=[vtk.vtkPolyData() for _ in range(5)]
    for p,col,thickness in zip(polys,[(.41,.60,.73),(.18,.47,.62),(1.,.69,.26),(.40,.98,.77),(1.,.72,.36)],[1.2,1.22,1.9,3.25,2.3]):
        r.AddActor(line_actor(p,col,thickness*resolution))
    asset=None; marker_meta=None; bead=None
    if glb: sph,asset=load_node(glb,radius=.047)
    else:
        sph=vtk.vtkSphereSource(); sph.SetRadius(.047); sph.SetThetaResolution(24); sph.SetPhiResolution(16)
    if probe:
        from engine.lorenz_preview import annotation
        # Share the same hash-verified straight-alpha Cycles rendering as EP021.
        bead,marker_meta=annotation(Path(glb),Path(probe),w)
    tip=actor(sph,(1.,.83,.40),.08); tip.GetProperty().SetAmbient(.38); r.AddActor(tip)
    cam=r.GetActiveCamera(); cam.ParallelProjectionOn(); cam.SetWindowCenter(cx,cy)
    grab=vtk.vtkWindowToImageFilter(); grab.SetInput(win); grab.SetInputBufferTypeToRGBA(); grab.ReadFrontBufferOff(); grab.ShouldRerenderOff()
    circle=np.exp(2j*np.pi*np.linspace(0,1,97)); tt=np.linspace(0,1,len(z)+1)
    recon={m:reconstruct(tt,center,k,c,m) for m in math['terms']}; errors=residual_vectors(z,recon[64][:-1])
    original_xyz=xyz(np.r_[z,z[0]]); error_xyz=[xyz(pair) for pair in errors]
    # Fit actual entire animation, including full epicycle envelopes, in one fixed camera framing.
    xmin=xmax=center.real; ymin=ymax=center.imag
    for f in range(DURATION*fps):
        j,s,u=state(f,fps); m=s[2]
        if j<5:
            ch=chain_at(center,k,c,m,u); rad=np.abs(c[:m])
            xmin=min(xmin,np.min(ch[:-1].real-rad)); xmax=max(xmax,np.max(ch[:-1].real+rad))
            ymin=min(ymin,np.min(ch[:-1].imag-rad)); ymax=max(ymax,np.max(ch[:-1].imag+rad))
    for line in [z,errors.ravel(),*(recon[m] for m in math['terms'])]:
        xmin=min(xmin,line.real.min()); xmax=max(xmax,line.real.max()); ymin=min(ymin,line.imag.min()); ymax=max(ymax,line.imag.max())
    xmid=(xmin+xmax)/2; ymid=(ymin+ymax)/2
    zoom=max((xmax-xmin+.17)/(2*(w/h)*.66),(ymax-ymin+.17)/(2*.34))
    score_meta=None
    if score_preset=='kinetic':
        from engine.lorenz_score import make_cued_score
        score,score_meta=make_cued_score(out/'score.wav',REVEAL*60,50037,45)
    elif score_preset=='legacy':
        score=make_score(out/'score.wav')
    else: raise ValueError('unknown score preset')
    af=f'atrim=start_sample={round(first*48000)}:end_sample={round(last*48000)},asetpts=PTS-STARTPTS'
    if score_preset=='legacy': af+=',volume=10.4dB'
    audio_bitrate='320k' if score_preset=='kinetic' else '192k'
    enc=subprocess.Popen(['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-','-i',str(score),'-filter_threads','2' if probe else '1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','5' if probe else '2','-preset','ultrafast' if probe else 'veryfast','-crf','13' if probe else '15','-pix_fmt','yuv420p',*COLOR_ARGS,'-af',af,'-c:a','aac','-b:a',audio_bitrate,'-movflags','+faststart',str(pending)],stdin=subprocess.PIPE)
    lut=LUT.tolist()*3
    # Reuse translated static RGB plates only. Fill the native geometric patch
    # anew each frame, including the backdrop, so no stale moving pixels remain.
    coded=None; rows=[]; tip_pixels=[]; tips=[]; tilts=[]; shots=[]
    bounds=[]; tip_error=0.; max_trail_error=0.; previous=-1
    capture=sorted(set([round((a+.7)*fps) for a,*_ in SHOTS]+[0,round(36.98*fps),37*fps,round(last*fps)-1]))
    capture=[f for f in capture if round(first*fps)<=f<round(last*fps)]
    try:
        try:
            for f in range(round(first*fps),round(last*fps)):
                t=f/fps; j,s,u=state(f,fps); m=s[2]; chain=chain_at(center,k,c,m,u)
                independent=center+np.dot(c[:m],np.cos(2*np.pi*k[:m]*u)+1j*np.sin(2*np.pi*k[:m]*u))
                tip_error=max(tip_error,abs(chain[-1]-independent))
                if j!=previous:
                    set_lines(polys[0],[original_xyz] if j in (0,5) else [])
                    set_lines(polys[4],error_xyz if j==5 else [])
                    if j>=5: set_lines(polys[1],[]); set_lines(polys[2],[])
                    if j in (0,5,6): set_lines(polys[3],[xyz(recon[m])])
                if j<5:
                    set_lines(polys[1],[xyz(ch+radius*circle) for ch,radius in zip(chain[:-1],np.abs(c[:m]))]); set_lines(polys[2],[xyz(chain)])
                if j in (1,2,3,4):
                    trail=growing_trace(recon[m],u,chain[-1]); max_trail_error=max(max_trail_error,abs(trail[-1]-independent)); set_lines(polys[3],[xyz(trail)])
                tip.SetPosition(chain[-1].real,chain[-1].imag,.02)
                tilt=.14+.085*np.sin(2*np.pi*t/45); focal=np.array([xmid,ymid,0.]); cam.SetFocalPoint(*focal); cam.SetPosition(*(focal+np.array([0.,-12*np.sin(tilt),12*np.cos(tilt)]))); cam.SetViewUp(0,1,0); cam.SetParallelScale(zoom*pitch)
                r.ResetCameraClippingRange(); win.Render(); grab.Modified(); grab.Update()
                rgba=vtk_to_numpy(grab.GetOutput().GetPointData().GetScalars()).reshape(rh,rw,4)[::-1]
                geom=Image.fromarray(rgba)
                box=geom.getchannel('A').getbbox()
                if not box or (probe and min(box[0],box[1],rw-box[2],rh-box[3])<=0):
                    raise ValueError(f'clipped geometry at {f}: {box}')
                if bead is not None:
                    r.SetWorldPoint(float(chain[-1].real),float(chain[-1].imag),.02,1.)
                    r.WorldToDisplay(); px,py,_=r.GetDisplayPoint()
                    bx,by=round(px),round(rh-py)
                    bx0,by0=bx-bead.width//2,by-bead.height//2
                    if not 0<=bx0<=rw-bead.width or not 0<=by0<=rh-bead.height:
                        raise ValueError(f'clipped marker at {f}')
                    geom.alpha_composite(bead,(bx0,by0))
                    box=geom.getchannel('A').getbbox()
                    rows.append(f); tips.append(chain[-1]); tilts.append(tilt); shots.append(j)
                    tip_pixels.append((px+l,rh-py+t0,bx+l,by+t0))
                full_box=(box[0]+l,box[1]+t0,box[2]+l,box[3]+t0)
                if not (.08*w<=full_box[0]<full_box[2]<=.8*w and .305*h<=full_box[1]<full_box[3]<=.67*h):
                    raise ValueError((f,full_box))
                bounds.append(full_box); step=f-s[0]*fps; layer=layers[j]
                fading=j in fades and step<len(fades[j][2])
                if fading:
                    base,pos,masks=fades[j]; layer=base.copy(); layer.alpha_composite(masks[step],pos)
                if probe:
                    if j!=previous or fading or coded is None or (j in fades and step==len(fades[j][2])):
                        coded=np.array(layer.convert('RGB').point(lut))
                    tile=layer.crop(crop)
                    tile.alpha_composite(geom)
                    coded[t0:b,l:r0]=np.asarray(tile.convert('RGB').point(lut))
                    if f in capture:
                        ref=layer.copy(); ref.paste(tile,(l,t0)); ref.convert('RGB').save(out/f'frame_{f:04}.png')
                    enc.stdin.write(memoryview(coded))
                else:
                    im=layer.copy(); im.alpha_composite(geom.crop(box),(full_box[0],full_box[1]))
                    im=im.convert('RGB')
                    if f in capture: im.save(out/f'frame_{f:04}.png')
                    enc.stdin.write(im.point(lut).tobytes())
                previous=j
                if f%300==0: print(f'{f}/{DURATION*fps}',flush=True)
        finally:
            enc.stdin.close(); code=enc.wait(); win.Finalize()
            if code: raise RuntimeError('encoder failed')
        if max(tip_error,max_trail_error)>1e-12: raise ValueError('Fourier pen missed mathematical endpoint')
        check_video(pending,w,fps,total); audio=check_audio(pending,round((last-first)*48000)); pending.replace(target)
    finally: pending.unlink(missing_ok=True)
    report={'status':'PREVIEW_ONLY','formula_backend':formula_backend,'score_preset':score_preset,'audio_bitrate':audio_bitrate,'score':score_meta,'audio':audio,'frames':len(bounds),'width':w,'height':h,'fps':fps,'duration':last-first,'source_interval':[first,last],'math':math,'tip_error':float(tip_error),'growing_trail_error':float(max_trail_error),'residual_gain':GAIN,'residual_indices':list(range(0,len(z),16)),'node_asset':asset,'formulas':formulas,'text_boxes':text_boxes,'reference_frames':capture,'alpha_extrema_xyxy':[np.min(bounds,axis=0).tolist(),np.max(bounds,axis=0).tolist()],'sha256':digest(target),'coefficients_sha256':digest(out/'coefficients.npz'),'elapsed_seconds':round(time.monotonic()-start,2)}
    if probe:
        positions=np.asarray(tip_pixels)
        np.savez_compressed(out/'frame_geometry.npz',frame=rows,tip_complex=tips,tip_xy=positions[:,:2],
                            bead_center_xy=positions[:,2:].astype(np.int32),alpha_bbox=bounds,tilt=tilts,shot=shots)
        report.update(native_viewport_xyxy=list(crop),camera_xy=[xmid,ymid],camera_scale=zoom,
                      frame_geometry_sha256=digest(out/'frame_geometry.npz'),blender_marker=marker_meta,
                      marker_screen_pixels=bead.width,score_sha256=digest(score),
                      geometry_backend='VTK native-pitch subfrustum, matched Sculta mesh plus Blender Cycles pen sprite',
                      physical_phone='NOT_RUN',formal_art_review='NOT_RUN')
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n'); print(report,flush=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--width',type=int,choices=[540,720,1080,2160],default=540); p.add_argument('--fps',type=int,choices=[30,60],default=30)
    p.add_argument('--out',default='renders/EP050_fourier'); p.add_argument('--glb',type=Path); p.add_argument('--start',type=float,default=0); p.add_argument('--end',type=float,default=45)
    p.add_argument('--formula-backend',choices=['latex','manim'],default='latex'); p.add_argument('--score-preset',choices=['legacy','kinetic'],default='legacy')
    p.add_argument('--probe',type=Path,help='verified Blender rendering of the Sculta pen; use native production subfrustum')
    a=p.parse_args(); render(a.width,a.fps,a.out,a.glb,a.formula_backend,a.score_preset,a.start,a.end,probe=a.probe)
