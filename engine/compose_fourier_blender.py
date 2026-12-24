"""EP050: verified native Blender plates + native text/Manim; optional supplied PCM.

From the checkout root:
python -m engine.compose_fourier_blender GEOMETRY OUT --wait 60 [--audio EXISTING.wav]
Absent an explicitly provided track the deliverable contains no audio stream.
"""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time
import wave

import numpy as np

from engine.color_pipeline import COLOR_ARGS, LUT, MATRIX_FILTER, assert_metadata
from engine.fourier import verify
from engine.fourier_layout import layout
from engine.fourier_story import DURATION, REVEAL, GAIN, SHOTS, state
from engine.frame_checkpoint import atomic_json, digest
from engine.join_preview import check_audio, check_video, video_info
from engine.native_plates import NativePlates

ROOT=Path(__file__).resolve().parents[1]
W,H,FPS=1080,1920,60
N=FPS*DURATION
GLB='ab27c5dc1c487249b2827723bb8d1b5e35657cdce0afb44f879beb327f42ef99'
SOURCE_NAMES=('fourier.py','fourier_story.py','fourier_scene_data.py','blender_fourier.py')
# Native, inclusive minima / exclusive maxima; between equation and RMS footer.
BOUNDS=(87,586,864,1286)
# Clean title/subtitle wording; retain the established seven cuts, term count and equation IDs.
PRINT_SHOTS=list(SHOTS)
PRINT_SHOTS[1]=(*SHOTS[1][:4],'一个旋转向量，画出一个圆','半径由振幅决定；频率的正负决定转向')
PRINT_SHOTS[4]=(*SHOTS[4][:5],'转向可以相反，这些向量仍有共同周期')
PRINT_SHOTS=tuple(PRINT_SHOTS)
ERROR_LABEL='采样均方根误差'


def validate_job(job):
    if [job[k] for k in ('engine','alpha','width','height','fps','start','stop')]!=[
            'CYCLES','straight',W,H,FPS,0,N] or job['samples']<8:
        raise ValueError('expected complete native EP050 Cycles job')
    if job['sources'].get('sphere.glb')!=GLB:
        raise ValueError('invalid Sculta pen asset')
    for name in SOURCE_NAMES:
        if job['sources'].get(name)!=digest(ROOT/'engine'/name):
            raise ValueError('geometry source hash mismatch: '+name)


def validate_pcm(path):
    """Refuse timing/format drift, or a truncated WAV header claiming more samples."""
    path=Path(path)
    with wave.open(str(path),'rb') as wav:
        count=DURATION*48000
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes())!=(48000,2,2,count):
            raise ValueError('expected one complete 45 s, 48 kHz PCM16 stereo track')
        if len(wav.readframes(count))!=4*count: raise ValueError('truncated PCM')
    return digest(path)


def save_track(out,plates,boxes):
    rows=plates.rows; report=json.loads((plates.folder/'report.json').read_bytes())
    xy=np.array([r['tip_xy'] for r in rows],dtype='f8')
    tip=np.array([complex(*r['tip_complex']) for r in rows])
    tilt=np.array([r['tilt'] for r in rows])
    if xy.shape!=(N,2) or not all(np.isfinite(x).all() for x in (xy,tip,tilt)):
        raise ValueError('invalid native pen telemetry')
    if not np.all((boxes[:,:2]<=xy)&(xy<boxes[:,2:])):
        raise ValueError('native pen not in decoded alpha bounds')
    path=out/'frame_geometry.npz'
    np.savez_compressed(path,frame=np.arange(N),tip_complex=tip,tip_xy=xy,
                        bead_center_xy=np.rint(xy).astype('i4'),alpha_bbox=boxes,
                        tilt=tilt,shot=[r['shot'] for r in rows])
    return dict(frame_geometry_sha256=digest(path),camera_xy=report['camera_xy'],
                camera_scale=report['camera_scale'],native_viewport_xyxy=[0,0,W,H])


def compose(folder,out,wait=0,*,audio=None):
    """Compile/recompose; sign a full release only after every input frame is sealed."""
    start=time.monotonic(); out=Path(out); out.mkdir(parents=True,exist_ok=True)
    target=out/'preview.mp4'; pending=out/'preview.pending.mp4'; silent=out/'picture.pending.mp4'
    if any(p.exists() for p in (target,out/'report.json',pending,silent)):
        raise FileExistsError('use a new output directory for each compose attempt')
    z,dc,k,c,math=verify(); coefficients=out/'coefficients.npz'
    np.savez_compressed(coefficients,outline=z,center=dc,frequencies=k,coefficients=c)
    layers,fades,formulas,text_boxes=layout(out,W,H,FPS,'manim',math,shots=PRINT_SHOTS,error_label=ERROR_LABEL)
    if len(formulas)!=4 or any(len(masks)!=24 for _,_,masks in fades.values()):
        raise ValueError('expected four native formula assets and 24-frame fades')
    plates=NativePlates(folder,wait,validate_job=validate_job,shot=lambda f:state(f,FPS)[0],bounds=BOUNDS,glb=GLB)
    captures=sorted({0,N-1,REVEAL*FPS-1,REVEAL*FPS,*(a*FPS+42 for a,*_ in SHOTS)})
    cmd=['ffmpeg','-y','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),
         '-i','-','-an','-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','3',
         '-preset','veryfast','-crf','15','-pix_fmt','yuv420p',*COLOR_ARGS,'-movflags','+faststart',str(silent)]
    enc=subprocess.Popen(cmd,stdin=subprocess.PIPE)
    boxes=[]; lut=LUT.tolist()*3; last_key=None
    l,t,r,b=BOUNDS
    try:
        try:
            for f in range(N):
                plate,box=plates.load(f); boxes.append(box)
                j,s,_=state(f,FPS); step=f-s[0]*FPS
                fading=j in fades and step<len(fades[j][2])
                key=(j,step if fading else None)
                if key!=last_key:
                    layer=layers[j]
                    if fading:
                        base,pos,masks=fades[j]; layer=base.copy(); layer.alpha_composite(masks[step],pos)
                    coded=np.array(layer.convert('RGB').point(lut)); last_key=key
                # Only the geometric region changes from one steady-title frame to the next.
                # Reconstruct it on the current frame's original backing each time (no trails).
                tile=layer.crop(BOUNDS); tile.alpha_composite(plate.crop(box),(box[0]-l,box[1]-t))
                coded[t:b,l:r]=np.asarray(tile.convert('RGB').point(lut))
                if f in captures:
                    ref=layer.copy(); ref.paste(tile,(l,t)); ref.convert('RGB').save(out/f'frame_{f:04}.png')
                enc.stdin.write(memoryview(coded))
                if f%120==0: print(f'EP050 composited frame {f}/{N}',flush=True)
        finally:
            enc.stdin.close(); code=enc.wait()
        if code: raise RuntimeError('ffmpeg picture encode failed')
        sealed=plates.seal(); boxes=np.asarray(boxes)
        tracking=save_track(out,plates,boxes)
        if audio is not None:
            audio_hash=validate_pcm(audio)
            subprocess.run(['ffmpeg','-v','error','-y','-i',str(silent),'-i',str(audio),'-map','0:v:0',
                            '-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','320k','-movflags','+faststart',
                            str(pending)],check=True)
            if digest(audio)!=audio_hash: raise ValueError('source PCM changed during mux')
            sound=check_audio(pending,DURATION*48000)
        else:
            silent.replace(pending); audio_hash=None; sound={'status':'NO_AUDIO_STREAM'}
            result=subprocess.check_output(['ffprobe','-v','error','-select_streams','a','-show_entries',
                                            'stream=index','-of','csv=p=0',str(pending)])
            if result.strip(): raise ValueError('unexpected audio in silent picture')
        check_video(pending,W,FPS,N); color=assert_metadata(video_info(pending))
        record=dict(status='COMPOSITED_PENDING_INDEPENDENT_QA',width=W,height=H,fps=FPS,frames=N,
                    duration=DURATION,source_interval=[0,DURATION],geometry_job_sha256=plates.identity,
                    geometry_receipt_sha256=sealed,geometry_frames_decoded=len(boxes),
                    geometry_frame_hash_sequence_sha256=hashlib.sha256(''.join(plates.loaded.values()).encode()).hexdigest(),
                    geometry_backend='Blender Cycles native RGBA8',sculta_sha256=GLB,
                    alpha_extrema_xyxy=[boxes.min(axis=0).tolist(),boxes.max(axis=0).tolist()],
                    math=math,coefficients_sha256=digest(coefficients),residual_gain=GAIN,
                    residual_indices=list(range(0,len(z),16)),formula_backend='manim',formulas=formulas,
                    captions=[dict(start=a,end=b,terms=m,formula=i+1,title=title,detail=detail)
                              for a,b,m,i,title,detail in PRINT_SHOTS],
                    error_label=ERROR_LABEL,text_boxes=text_boxes,audio=sound,score_sha256=audio_hash,
                    color_metadata=color,reference_frames=captures,sha256=digest(pending),
                    physical_phone='NOT_RUN',formal_art_review='NOT_RUN',
                    elapsed_seconds=round(time.monotonic()-start,2),**tracking)
        pending.replace(target); atomic_json(out/'report.json',record)
        print(target,record['sha256'],flush=True)
        return record
    finally:
        silent.unlink(missing_ok=True); pending.unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('geometry',type=Path); p.add_argument('out',type=Path)
    p.add_argument('--wait',type=float,default=0,help='minutes to wait for next signed frame')
    p.add_argument('--audio',type=Path,help='existing full-length 48 kHz stereo PCM16 WAV')
    a=p.parse_args(); compose(a.geometry,a.out,a.wait,audio=a.audio)
