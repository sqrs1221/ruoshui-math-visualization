"""Verify and composite EP021's native Blender PNG geometry with shared LaTeX graphics."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image
from engine.color_pipeline import COLOR_ARGS, MATRIX_FILTER, LUT
from engine.frame_checkpoint import atomic_json
from engine.join_preview import check_video, check_audio
from engine.lorenz import DT, verify
from engine.lorenz_graphics import FONT, LorenzGraphics, annotation, place_graph_probe
from engine.lorenz_timeline import frame_state
from engine.score import make_score
from engine.recover_lorenz_geometry import ORIGIN, read_evidence, pixel_md5_bgra


def digest(path):
    with Path(path).open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def validate_receipt(receipt, trajectory_hash, n):
    if receipt['status']!='GEOMETRY_ONLY' or receipt['backend']!='Blender Cycles':
        raise ValueError('not a Blender geometry receipt')
    if receipt['trajectory_sha256']!=trajectory_hash:
        raise ValueError('trajectory provenance mismatch')
    w,h,fps = receipt['width'],receipt['height'],receipt['fps']
    if w not in (540,720,1080,2160) or h!=w*16//9 or fps not in (30,60):
        raise ValueError('invalid native geometry specification')
    records=receipt['frames']
    frames=[r['frame'] for r in records]
    if not frames or frames!=sorted(set(frames)):
        raise ValueError('empty, duplicate or unordered frames')
    for r in records:
        f=r['frame']
        shot,model,sample=frame_state(f,fps,DT,n)
        if (r['shot'],r['model_time'],r['sample'])!=(shot,model,sample):
            raise ValueError('frame state mismatch')
        if r['path']!=f'geometry_{f:04}.png':
            raise ValueError('unexpected geometry filename')
    return w,h,fps,frames


def validate_checkpoint(geometry, receipt, frames, pinned_recovery=False):
    """Require a complete job-bound receipt when the checkpoint protocol is used."""
    geometry=Path(geometry)
    if 'job_sha256' not in receipt:
        if (geometry/'job.json').exists() or (geometry/'checkpoint.json').exists():
            raise ValueError('checkpoint render has no job binding')
        return None
    jobfile=geometry/'job.json'
    if digest(jobfile)!=receipt['job_sha256']:
        raise ValueError('geometry job hash mismatch')
    job=json.loads(jobfile.read_text())
    if job['frames']!=frames:
        raise ValueError('geometry job frame list differs')
    if not pinned_recovery:
        checkpoint=json.loads((geometry/'checkpoint.json').read_text())
        if checkpoint['job_sha256']!=receipt['job_sha256'] or checkpoint['records']!=receipt['frames']:
            raise ValueError('geometry checkpoint incomplete or mismatched')
    for k in ('backend','blender','width','height','fps','samples','border','trajectory_sha256'):
        if job[k]!=receipt[k]:
            raise ValueError(f'geometry job metadata mismatch: {k}')
    # Frame interval is intentionally excluded so adjacent homogeneous jobs can join.
    return {k:v for k,v in job.items() if k!='frames'}


def border_clearance(bbox, region, width, height):
    """Distance from decoded Alpha to the render border, in native pixels.

    Blender records a bottom-origin, half-open rectangle. Pillow reports a
    top-origin, half-open bounding box. Zero clearance could hide clipping.
    """
    if not isinstance(region,(list,tuple)) or len(region)!=4 or any(type(x) is not int for x in region):
        raise ValueError('invalid render border')
    x0,y0,x1,y1=region
    if not (0<=x0<x1<=width and 0<=y0<y1<=height):
        raise ValueError('render border outside native canvas')
    a,b,c,d=bbox
    clearance=min(a-x0,b-(height-y1),x1-c,(height-y0)-d)
    if clearance<=0:
        raise ValueError('decoded Alpha reaches or crosses the render border')
    return clearance


def geometry_spans(geometry, trajectory_hash, samples, video=False):
    """Validate original, adjacent geometry receipts without rewriting checkpoints."""
    roots=[geometry] if isinstance(geometry,(str,Path)) else list(geometry)
    roots=[Path(p).resolve() for p in roots]
    if not roots or len(set(roots))!=len(roots):
        raise ValueError('missing or duplicate geometry sources')
    sources=[]
    frame_items=[]
    previous=None
    reference=None
    for root in roots:
        report=root/'report.json'
        receipt=json.loads(report.read_text())
        w,h,fps,frames=validate_receipt(receipt,trajectory_hash,samples)
        origin=root/'geometry-origin.json'
        pixel_hashes=None
        source={'origin':'original_png'}
        if origin.exists():
            recovery=json.loads(origin.read_text())
            if recovery.get('kind')!=ORIGIN:
                raise ValueError('unsupported geometry recovery origin')
            archive=root/'source-evidence.zip'
            _,job_bytes,report_bytes,pixel_hashes=read_evidence(archive,recovery['entry'])
            if ((root/'job.json').read_bytes()!=job_bytes or report.read_bytes()!=report_bytes
                    or list(pixel_hashes)!=frames or not receipt.get('job_sha256')):
                raise ValueError('recovered original receipts do not match pinned evidence')
            source={'origin':ORIGIN,'source_entry':recovery['entry'],'evidence_sha256':digest(archive)}
        identity=validate_checkpoint(root,receipt,frames,pinned_recovery=pixel_hashes is not None)
        key=(w,h,fps,identity)
        if len(roots)>1:
            if identity is None:
                raise ValueError('multi-span composition requires job-bound geometry')
            if reference is not None and key!=reference:
                raise ValueError('geometry spans have incompatible render identities')
            if previous is not None and frames[0]!=previous+1:
                raise ValueError('geometry spans have a gap, overlap or wrong order')
        if (video or len(roots)>1) and frames!=list(range(frames[0],frames[-1]+1)):
            raise ValueError('video requires a contiguous native frame interval')
        reference=key
        previous=frames[-1]
        sources.append({'global_frames':[frames[0],frames[-1]+1],
                        'receipt_sha256':digest(report),'job_sha256':receipt.get('job_sha256'),**source})
        frame_items.extend((root,r,receipt.get('border'),None if pixel_hashes is None else pixel_hashes[r['frame']]) for r in receipt['frames'])
    return reference,sources,frame_items


def validate_episode_inputs(w,h,fps,frames,job_identity,video,formula_backend,formula_motion,score_preset,audio_tail):
    if (w,h,fps)!=(1080,1920,60) or frames!=list(range(2700)) or not job_identity:
        raise ValueError('full EP021 requires a homogeneous native 1080x1920/60 Blender job set spanning all 2700 frames')
    if not video or (formula_backend,formula_motion,score_preset,audio_tail)!=('manim','fade','kinetic',0):
        raise ValueError('full EP021 requires video, real Manim FadeIn and untrimmed kinetic score')


def compose(geometry, trajectory, out, video=False, formula_backend='latex',formula_motion='static',crf=18,score_preset='legacy',audio_tail=0,*,release_check=False,glb=None,probe=None):
    if type(crf) is not int or not 12<=crf<=18:
        raise ValueError('delivery CRF must be an integer between 12 and 18')
    if score_preset not in ('legacy','kinetic') or not 0<=audio_tail<=.25:
        raise ValueError('invalid score options')
    trajectory,out=map(Path,(trajectory,out))
    roots=[geometry] if isinstance(geometry,(str,Path)) else list(geometry)
    if out.resolve() in [Path(p).resolve() for p in roots]:
        raise ValueError('composition output must not alias a geometry source')
    paths,dist,math_report=verify()
    with np.load(trajectory,allow_pickle=False) as data:
        if not (np.array_equal(paths,data['paths']) and np.array_equal(dist,data['distance'])
                and np.array_equal(np.arange(len(paths))*DT,data['t'])):
            raise ValueError('trajectory does not match verified mathematical model')
    (w,h,fps,job_identity),sources,items=geometry_spans(roots,digest(trajectory),len(paths),video)
    frames=[r['frame'] for _,r,_,_ in items]
    if release_check:
        validate_episode_inputs(w,h,fps,frames,job_identity,video,formula_backend,formula_motion,score_preset,audio_tail)
        if not glb or not probe:
            raise ValueError('full EP021 requires a Sculta GLB and matching Blender probe')
        bead,probe_receipt=annotation(Path(glb),Path(probe),w)
    start,end=frames[0]/fps,(frames[-1]+1)/fps
    out.mkdir(parents=True,exist_ok=True)
    (out/'report.json').unlink(missing_ok=True)
    graphics=LorenzGraphics(w,out,dist,formula_backend,formula_motion,fps,sampled_label=release_check)
    reference_frames={frames[0],frames[len(frames)//2],frames[-1]}
    if release_check:
        reference_frames.update((525,540,552,564,689,1593,1594,1595,1713,1714))
    pending=out/'preview.pending.mp4'
    rgb709_table=LUT.tolist()*3  # Pillow applies the same 256-entry 8-bit lookup to R, G and B.
    proc=None
    rows=[]
    try:
        if video:
            score_report=None
            if score_preset=='kinetic':
                from engine.lorenz_score import make_lorenz_score
                score,score_report=make_lorenz_score(out/'score.wav',dist)
            else:
                score=make_score(out/'score.wav')
            if release_check:
                pinned=json.loads((Path(__file__).resolve().parents[1]/'episodes/EP021/manifest_m257.json').read_text())
                if (digest(score)!=pinned['render_identity']['score_sha256'] or
                    (score_report['cue_frame'],score_report['cue_pcm_sample'])!=(1594,1275200)):
                    raise ValueError('full EP021 requires the exact prior 144 BPM PCM master and reveal cue')
            audio_filter=f'atrim=start_sample={frames[0]*48000//fps}:end_sample={(frames[-1]+1)*48000//fps},asetpts=PTS-STARTPTS'
            if score_preset=='legacy':
                audio_filter+=',volume=10.4dB'
            if audio_tail:
                if audio_tail>=end-start:
                    raise ValueError('audio tail fade is longer than the clip')
                audio_filter+=f',afade=t=out:st={end-start-audio_tail:.9f}:d={audio_tail:.9f}'
            proc=subprocess.Popen(['ffmpeg','-y','-v','error','-xerror','-f','rawvideo',
                '-pix_fmt','rgb24','-s',f'{w}x{h}','-r',str(fps),'-i','-',
                '-i',str(score),
                '-filter_threads','1','-vf',MATRIX_FILTER,'-c:v','libx264','-threads','2',
                '-preset','veryfast','-crf',str(crf),'-pix_fmt','yuv420p',*COLOR_ARGS,
                '-af',audio_filter,'-c:a','aac','-b:a','320k' if release_check else '192k','-movflags','+faststart',str(pending)],
                stdin=subprocess.PIPE)
        try:
            for root,record,use_border,expected_pixels in items:
                f=record['frame']; path=root/record['path']
                actual_sha=digest(path)
                if expected_pixels is None and actual_sha!=record['sha256']:
                    raise ValueError('geometry PNG hash mismatch')
                with Image.open(path) as im:
                    if im.size!=(w,h) or im.mode!='RGBA':
                        raise ValueError('geometry image format mismatch')
                    if expected_pixels is not None and pixel_md5_bgra(im.tobytes('raw','BGRA'))!=expected_pixels:
                        raise ValueError(f'recovered geometry differs from authenticated BGRA pixels: {f}')
                    bbox=im.getchannel('A').getbbox()
                    k=w/540
                    if not bbox or not (bbox[0]>=43*k and bbox[2]<=432*k and bbox[1]>=284*k and bbox[3]<=600*k):
                        raise ValueError(f'nontransparent geometry outside allowed band: {f}: {bbox}')
                    clearance=None
                    if use_border:
                        clearance=border_clearance(bbox,record.get('render_border_pixels'),w,h)
                    image=graphics.compose(np.asarray(im),record['shot'],record['sample'],f)
                row={'frame':f,'sample':record['sample'],'alpha_bbox':list(bbox),'geometry_sha256':actual_sha}
                if release_check:
                    row.update(shot=record['shot'],graph_probe_xy=place_graph_probe(image,bead,graphics,k,record['sample'],dist))
                if graphics.last_layout is not None:
                    row['overlay_ink']=graphics.last_layout
                if expected_pixels is not None:
                    row.update(original_png_sha256=record['sha256'],source_bgra_md5=expected_pixels)
                if clearance is not None:
                    row['border_clearance_px']=clearance
                if not video or f in reference_frames:
                    ref=out/f'frame_{f:04}.png'; image.save(ref)
                    row['composite_sha256']=digest(ref)
                if proc:
                    proc.stdin.write(image.convert('RGB').point(rgb709_table).tobytes())
                rows.append(row)
        finally:
            if proc:
                proc.stdin.close()
                if proc.wait():
                    raise RuntimeError('preview encoding failed')
        result={'status':'BLENDER_PREVIEW_ONLY' if video else 'BLENDER_SAMPLE_FRAMES_ONLY',
                'width':w,'height':h,'fps':fps,'frames':rows,'math':math_report,
                'geometry_sources':sources,'geometry_receipt_sha256':sources[0]['receipt_sha256'] if len(sources)==1 else None,
                'trajectory_sha256':digest(trajectory),'formulas':graphics.formulas,
                'formula_backend':formula_backend,'formula_motion':formula_motion,'physical_phone':'NOT_RUN','formal_master':'NOT_RUN'}
        if video:
            check_video(pending,w,fps,len(frames))
            root=Path(__file__).resolve().parents[1]
            identity={'backend':'Blender Cycles','geometry':job_identity,
                      'legacy_geometry':None if job_identity is not None else
                          {k:json.loads((items[0][0]/'report.json').read_text())[k] for k in ('blender','width','height','fps','samples','trajectory_sha256')},
                      'composite_sources':{p:digest(root/p) for p in (
                          'engine/compose_lorenz_blender.py','engine/recover_lorenz_geometry.py','engine/lorenz_graphics.py',
                          'engine/lorenz.py','engine/lorenz_timeline.py','engine/lorenz_formula_timeline.py','engine/latex.py',
                          'engine/color_pipeline.py','engine/score.py','episodes/EP021/formulas.tex')},
                      'font_sha256':digest(FONT),'score_sha256':digest(score)}
            identity['formula_backend']=formula_backend
            identity['formula_motion']=formula_motion
            identity['h264_crf']=crf
            if score_preset!='legacy' or audio_tail:
                identity.update(score_preset=score_preset,audio_tail_seconds=audio_tail)
            if score_preset=='kinetic':
                identity['composite_sources']['engine/lorenz_score.py']=digest(root/'engine/lorenz_score.py')
                result['score']=score_report
            if release_check:
                for key in ('engine/blender_probe.py','engine/sculta_smoke.py','episodes/EP001/vertex.sculta',
                            'episodes/EP021/manifest_m257.json'):
                    identity['composite_sources'][key]=digest(root/key)
                identity.update(sampled_threshold_caption=True,aac_bitrate=320000,
                                geometry_native_canvas_xyxy=[0,0,w,h],blender_graph_probe=probe_receipt)
                result['status']='FULL_BLENDER_COMPATIBILITY_ENCODED_AWAITING_INDEPENDENT_QA'
            if audio_tail:
                result['audio_tail_seconds']=audio_tail
            if formula_backend=='manim':
                provider='engine/manim_formula_asset.py'
                identity['composite_sources'][provider]=digest(root/provider)
                identity['manim_version']=graphics.formulas[0]['manim_version']
            result.update(source_interval=[start,end],audio=check_audio(pending,round((end-start)*48000)),
                          sha256=digest(pending),frames=len(rows),frame_records=rows,
                          render_identity=identity,geometry_job_sha256=sources[0]['job_sha256'] if len(sources)==1 else None,
                          continuous_video_encoded_once_from_rgba=True,continuous_audio_encoded_once=True)
            pending.replace(out/'preview.mp4')
        atomic_json(out/'report.json',result)
        return result
    finally:
        pending.unlink(missing_ok=True)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--geometry',required=True,action='append',help='Repeat for adjacent job-bound geometry in timeline order')
    p.add_argument('--trajectory',required=True)
    p.add_argument('--out',required=True)
    p.add_argument('--video',action='store_true')
    p.add_argument('--formula-backend',choices=('latex','manim'),default='latex')
    p.add_argument('--formula-motion',choices=('static','fade'),default='static')
    p.add_argument('--crf',type=int,choices=range(12,19),default=18)
    p.add_argument('--score-preset',choices=('legacy','kinetic'),default='legacy')
    p.add_argument('--audio-tail',type=float,default=0,help='Preview-only tail fade in seconds')
    p.add_argument('--glb',type=Path,help='Sculta GLB for the sampled-distance node')
    p.add_argument('--probe',type=Path,help='Blender RGBA probe with matching sibling JSON')
    p.add_argument('--release-check',action='store_true',help='Require the complete native EP021 compatibility edition and pinned PCM master')
    a=p.parse_args()
    compose(a.geometry,a.trajectory,a.out,a.video,a.formula_backend,a.formula_motion,a.crf,a.score_preset,a.audio_tail,release_check=a.release_check,glb=a.glb,probe=a.probe)
