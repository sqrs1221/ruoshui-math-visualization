"""EP011: native Cycles relief, direct complex-plane fields, and TeX/Manim pages.

From repository root: python -m engine.compose_fractal_blender GEOMETRY OUT
--glb sphere.glb --probe probe.png --zoom-cache CORRECTED_CACHE
--precision-manifest MANIFEST [--resume-formulas] [--audio EXISTING.wav].
No audio is created. With no explicit original EP011 score the movie is silent.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import wave

from engine.color_pipeline import COLOR_ARGS, MATRIX_FILTER, assert_metadata
from engine.fractal_extended import kernel
from engine.fractal_layers import FPS,T,FRAMES,base_layers,compose_pages,load_probe,parameter_map,raster_layout
from engine.fractal_panel_cache import panel,sentinel_pixels
from engine.frame_checkpoint import atomic_json,digest
from engine.join_preview import check_audio,check_video,video_info
from engine.native_plates import NativePlates

ROOT=Path(__file__).resolve().parents[1]
INTERVALS=[[0,120],[1980,2160],[2160,2400]]
BOUNDS=(140,584,812,1256)
GLB='ab27c5dc1c487249b2827723bb8d1b5e35657cdce0afb44f879beb327f42ef99'


def local_frame(f):
    if 0<=f<120:return f
    if 1980<=f<2400:return f-1860
    raise ValueError('no relief frame in this interval')


def job_check(job,glb,probe):
    if ([job[k] for k in ('width','height','fps','start','stop','engine','alpha','global_intervals')]!=
        [1080,1920,60,0,540,'CYCLES','straight',INTERVALS] or job['samples']<8):
        raise ValueError('incomplete or wrong native relief timeline')
    if digest(glb)!=GLB:raise ValueError('wrong source GLB')
    sources={s:digest(ROOT/'engine'/s) for s in ('fractal.py','fractal_relief.py','blender_fractal_relief.py')}
    sources.update({'sphere.glb':GLB,'probe.png':digest(probe),'probe.json':digest(probe.with_suffix('.json'))})
    if job['sources']!=sources:raise ValueError('native job/source identities differ')


def original_score(audio):
    if audio is None:return None,None
    meta=json.loads((ROOT/'episodes/EP011/manifest_m261.json').read_bytes())
    before=digest(audio)
    if before!=meta['decoded_qa']['score_sha256']:raise ValueError('not original EP011 score')
    with wave.open(str(audio),'rb') as wav:
        n=T*48000
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes())!=(48000,2,2,n) or len(wav.readframes(n))!=4*n:raise ValueError('incomplete PCM')
    return before,meta['score']


def precision_plan(path):
    path=Path(path); raw=path.read_bytes(); manifest=json.loads(raw)
    frames=manifest['frames']
    if (manifest['schema']!='ep011-sensitive-pixel-repairs-v1' or manifest['size']!=672 or
        len(frames)!=1080 or [r['frame'] for r in frames]!=list(range(900,1980))):
        raise ValueError('invalid precision screen: incomplete native zoom coverage')
    for r in frames:
        for key in ('rgb_sha256','panel_sha256','base_rgb_sha256','base_panel_sha256'):
            val=r.get(key)
            if not isinstance(val,str) or len(val)!=64 or any(x not in '0123456789abcdef' for x in val):
                raise ValueError('invalid precision screen: hash')
        if not isinstance(r['corrections'],list) or not isinstance(r['checked'],int) or r['checked']<len(r['corrections']):
            raise ValueError('invalid precision screen: counts')
    return frames,hashlib.sha256(raw).hexdigest()


def formula_checkpoint(out,formulas):
    suffixes=('.tex','.log','.pdf','.png','-manim.png','-manim.svg','-manim.poppler.svg')
    return [dict(tex=r['tex'],display_tex=r['display_tex'],files={x:digest(out/(f'F{i:02}'+x)) for x in suffixes}) for i,r in enumerate(formulas,1)]


def compose(folder,out,*,glb,probe_path,precision_manifest,zoom_cache,wait=0,audio=None,resume_formulas=False):
    start=time.monotonic(); out=Path(out);out.mkdir(exist_ok=True,parents=True)
    ready=out/'report.json';ready.unlink(missing_ok=True)
    k,W,H,P,X,Y=raster_layout(1080); refs=sorted(set(FRAMES+[1573,1791,1876]))
    audited,plan_hash=precision_plan(precision_manifest)
    audio_hash,score=original_score(audio)
    plates=NativePlates(folder,wait,validate_job=lambda j:job_check(j,glb,probe_path),
        shot=lambda f:0 if f<120 else 4 if f<300 else 5,bounds=BOUNDS,glb=GLB)
    probe,pi=load_probe(glb,probe_path,1)
    formula_cp=out/'compiled-formulas.json'
    previous=json.loads(formula_cp.read_bytes()) if resume_formulas else None
    sheets,fade,formulas,boxes=base_layers(out,W,previous=previous)
    saved=formula_checkpoint(out,formulas)
    if previous is not None and saved!=previous:raise ValueError('compiled formula identity drift')
    atomic_json(formula_cp,saved)
    trace=[]
    def relief_frame(j,f,u):
        l=local_frame(f); im,box=plates.load(l)
        if (plates.rows[l]['global_frame'],plates.rows[l]['shot'])!=(f,j):raise ValueError('relief timeline mismatch')
        return im.crop(BOUNDS)
    def zoom_frame(fi,size):
        target=Path(zoom_cache)/'672-extended'/f'{fi:04}.panel'
        signed=audited[fi]
        if digest(target)!=signed['panel_sha256']:raise ValueError(f'unverified precision cache at frame {fi+900}')
        row,rgb=panel(fi,size,zoom_cache,extended=True)
        actual=hashlib.sha256(memoryview(rgb)).hexdigest()
        if actual!=signed['rgb_sha256']:raise ValueError(f'corrected RGB identity differs at {fi+900}')
        for c in signed['corrections']:
            x,y=c['x'],c['y']
            if not (c['frame']==fi+900 and 0<=x<size and 0<=y<size and 0<=c['count']<=row['limit']
                    and c['digits']>=160 and list(rgb[y,x])==c['rgb']):
                raise ValueError(f'certified cell not painted in native panel {fi+900}')
        return dict(row,rgb_sha256=actual),rgb
    # The opening parameter diagram uses exactly the first zoom window: reuse its
    # certified lossless pixels instead of independently recomputing an unchecked map.
    initial,initial_rgb=zoom_frame(0,P)
    from engine.fractal_zoom import START
    if (initial['center'],initial['span'],initial['limit'])!=([START.real,START.imag],3.25,256):raise ValueError('wrong overview field')
    plane=parameter_map(probe,W,background_rgb=initial_rgb)
    target=out/'preview.mp4'; pending=out/'preview.pending.mp4'
    picture=out/'picture.pending.mp4'
    command=['ffmpeg','-nostdin','-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','pipe:0','-an','-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','3','-preset','veryfast','-crf','15','-pix_fmt','yuv420p',*COLOR_ARGS,'-movflags','+faststart',str(picture)]
    enc=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        for page in compose_pages(out,W,probe,plane,sheets,fade,refs,trace,relief_frame=relief_frame,zoom_frame=zoom_frame):
            enc.stdin.write(memoryview(page))
    finally:
        enc.stdin.close();code=enc.wait()
    if code:raise RuntimeError('native H.264 encoding failed')
    if ([r['frame'] for r in trace]!=list(range(900,1980)) or any(r['precision']!='longdouble' for r in trace)
        or any(x['span']<=y['span'] for x,y in zip(trace,trace[1:]))):raise ValueError('numerical zoom trace inconsistent')
    geom_hash=plates.seal();geom=json.loads((Path(folder)/'report.json').read_bytes())
    if audio is not None:
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(picture),'-i',str(audio),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',str(pending)],check=True)
        if digest(audio)!=audio_hash:raise ValueError('source audio changed during mux')
        sound=check_audio(pending,T*48000)
    else:
        picture.replace(pending);sound={'status':'NO_AUDIO_STREAM'}
        tracks=subprocess.check_output(['ffprobe','-v','error','-select_streams','a','-show_entries','stream=index','-of','csv=p=0',str(pending)])
        if tracks.strip():raise ValueError('unexpected audio stream')
    check_video(pending,W,FPS,T*FPS);assert_metadata(video_info(pending))
    tp=out/'zoom.json';atomic_json(tp,{'size':P,'sentinel_xy':sentinel_pixels(k),'rows':trace})
    if digest(precision_manifest)!=plan_hash:raise ValueError('precision manifest changed during encode')
    screen=dict(manifest_sha256=plan_hash,compared_frames=len(audited),checked_pixels=sum(r['checked'] for r in audited),
                corrected_pixels=sum(len(r['corrections']) for r in audited),
                corrected_frames=sum(bool(r['corrections']) for r in audited),
                note='Sensitive disagreements checked by directed interval; not a certificate for every pixel.')
    report=dict(precision_screen=screen,compiled_formulas_sha256=digest(formula_cp),status='NATIVE_1080P_BLENDER_RELIEF_ENGINEERING_RENDERED',width=W,height=H,fps=FPS,frames=T*FPS,duration=T,
        source_interval=[0,T],sha256=digest(pending),score_sha256=audio_hash,audio=sound,score=score,formula_backend='manim',
        formulas=formulas,text_boxes=boxes,panel_xywh=[X,Y,P,P],zoom_frames=len(trace),zoom_trace_sha256=digest(tp),meshes=geom['meshes'],
        probe=pi,reference_frames=refs,reference_sha256={str(n):digest(out/f'frame_{n:04}.png') for n in refs},field_kernel=kernel()[1],
        geometry=dict(job_sha256=plates.identity,report_sha256=geom_hash,sculta_sha256=GLB,relief_frames=len(plates.loaded),
          relief_global_intervals=INTERVALS,sha256_sequence=hashlib.sha256(''.join(plates.loaded.values()).encode('ascii')).hexdigest(),
          source_frame_xyxy=list(BOUNDS),scale=1,other_frames='native numerical parameter plane, orbit diagrams and escape-time zoom'),
        elapsed_seconds=round(time.monotonic()-start,2))
    pending.replace(target);atomic_json(ready,report);print('Ready:',report['sha256'],flush=True)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('geometry',type=Path);ap.add_argument('out',type=Path)
    for flag in ('glb','probe'):ap.add_argument('--'+flag,type=Path,required=True)
    ap.add_argument('--audio',type=Path);ap.add_argument('--zoom-cache',type=Path,required=True);ap.add_argument('--precision-manifest',type=Path,required=True);ap.add_argument('--resume-formulas',action='store_true');ap.add_argument('--wait',type=float,default=0)
    a=ap.parse_args();compose(a.geometry,a.out,glb=a.glb,probe_path=a.probe,audio=a.audio,zoom_cache=a.zoom_cache,wait=a.wait,precision_manifest=a.precision_manifest,resume_formulas=a.resume_formulas)
