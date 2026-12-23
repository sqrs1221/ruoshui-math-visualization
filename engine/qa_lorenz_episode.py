"""Whole-episode Lorenz audit: numerical grid, decoded pictures, compiled formulas and sound."""
import argparse
import json
from pathlib import Path
import wave

import numpy as np
from PIL import Image
from scipy.integrate import solve_ivp

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_timeline import frame_state
from engine.qa_lorenz_details import (decoded_roi, fraction_cover, fraction_reference,
                                     match_cue_waveform, verify_cue_coverage)
from engine.qa_lorenz_score import audit as score_audit
from engine.qa_portrait import portrait_frames
from engine.qa_seams import pcm

FPS, COUNT, RATE = 60, 2700, 48000
CHOSEN = [0, 90, 260, 648, 1010, 1593, 1594, 2060, 2699]
HOLDS = [(0,180,'F03'), (204,540,'F01'), (564,900,'F02'), (924,2700,'F03')]


def numeric_grid(path):
    # Independent RHS and integrator. Compare the claimed event at *sample times*,
    # not the long-duration chaotic trajectories pointwise.
    with np.load(path, allow_pickle=False) as data:
        ts, q, d = (data[k] for k in ('t','paths','distance'))
    if q.shape != (7001,2,3) or d.shape != (7001,) or not np.all(np.isfinite(q)):
        raise ValueError('incomplete numerical path')
    np.testing.assert_array_equal(ts, np.arange(7001)*.005)
    initial=np.array([[1.,1.,1.],[1.00001,1.,1.]])
    np.testing.assert_array_equal(q[0], initial)
    np.testing.assert_allclose(d, np.linalg.norm(q[:,1]-q[:,0],axis=1), rtol=4e-15, atol=0.)
    def independent_rhs(t,flat):
        x,y,z=flat.reshape(2,3).T
        return np.stack((10*(y-x),x*(28-z)-y,x*y-(8/3)*z),-1).ravel()
    # Replay *all* local RK4 updates in parallel using an independently written
    # componentwise RHS. This checks 14,000 state advances, including the tail
    # beyond the DOP853 event check. It is not a long-time exact-solution bound.
    def slopes(a):
        x,y,z=np.moveaxis(a,-1,0)
        return np.stack((10*(y-x),(28-z)*x-y,x*y-(8/3)*z),axis=-1)
    old=q[:-1]; h=.005
    a=slopes(old); b=slopes(old+(h/2)*a); c=slopes(old+(h/2)*b); e=slopes(old+h*c)
    residual=float(np.max(np.abs(q[1:]-(old+(h/6)*(a+2*b+2*c+e)))))
    if residual>2e-14:
        raise ValueError(f'local RK4 arithmetic does not reproduce stored samples: {residual}')
    reference=solve_ivp(independent_rhs,(0.,22.),initial.ravel(),method='DOP853',
                        rtol=2e-13,atol=1e-15,t_eval=ts[:4401])
    if not reference.success or reference.y.shape!=(6,4401):
        raise ValueError('independent integrator failed')
    ref=np.linalg.norm(reference.y[3:]-reference.y[:3],axis=0)
    crossings=[int(np.flatnonzero(v>1)[0]) for v in (d,ref)]
    if crossings!=[4312,4312]: raise ValueError(f'sampled threshold disagrees: {crossings}')
    # A second view from the video: 0-3s is the deliberate recap; the badge and
    # musical cue belong to the 15-33s explanation, not the opening recap.
    states=[frame_state(f,FPS,.005,7001) for f in range(COUNT)]
    badge=[f for f,(s,t,n) in enumerate(states) if s==3 and 4312<=n<4712]
    if badge!=list(range(1594,1714)) or any(states[f][0]!=s for f,s in
            [(0,0),(179,0),(180,1),(540,2),(900,3),(1980,4),(2520,5),(2699,5)]):
        raise ValueError('shot boundary or crossing badge grid mismatch')
    return d,dict(independent_local_advances=14000,max_local_component_residual=residual,initial=initial.tolist(),samples=len(d),sample_index=4312,model_time=21.56,
                  rk4_adjacent=d[4311:4313].tolist(),dop853_adjacent=ref[4311:4313].tolist(),
                  max_prior_reference=float(ref[:4312].max()),badge_half_open=[1594,1714],
                  cue_pcm_sample=1594*800,scope='Numerical agreement on a 0.005 grid, not a continuous root or a Lyapunov exponent.')


def geometry_grid(rows,d,viewport,*,cycles=False):
    if list(viewport)!=([0,0,1080,1920] if cycles else [72,550,880,1204]):
        raise ValueError('unexpected native-pitch geometry viewport')
    safe=(87,231,864,1497); vx,vy,vr,vb=viewport
    min_viewport_margin=1920; min_type_separation=1920
    def overlap(a,b):
        return a[0]<b[2] and b[0]<a[2] and a[1]<b[3] and b[1]<a[3]
    lo=min(-6.,float(np.log10(d).min()))
    for row in rows:
        f=row['frame']
        shot,_,n=frame_state(f,FPS,.005,7001)
        gx=round(2*(82+330*n*.005/35)); gy=round(2*(626+62*(2-np.log10(d[n]))/(2-lo)))
        if [row['shot'],row['sample'],*row['graph_probe_xy']] != [shot,n,gx,gy]:
            raise ValueError(f'graph point or trajectory index mismatched at frame {f}')
        x0,y0,x1,y1=row['alpha_bbox']
        if not 86<=x0<x1<=864 or not 568<=y0<y1<=1200:
            raise ValueError(f'geometry exceeds declared native picture range at frame {f}')
        margin=min(x0-vx,y0-vy,vr-x1,vb-y1)
        if margin<=0: raise ValueError(f'clipped native geometry inset at frame {f}')
        min_viewport_margin=min(min_viewport_margin,margin)
        # The marker is centred at the first/last x edge at the endpoints. Its
        # 8px radius may straddle that graph edge but must never overlap text.
        if not (164<=gx<=824 and 1252<=gy<=1376):
            raise ValueError(f'graph sampling point outside plotted axes at frame {f}')
        bead=(gx-8,gy-8,gx+8,gy+8)
        if list(safe)!=row['overlay_ink']['safe_xyxy']:
            raise ValueError('safe portrait coordinates changed')
        boxes=list(row['overlay_ink']['ink_xyxy'].items())
        for i,(name,box) in enumerate(boxes):
            l,t,r,b=box
            if not (safe[0]<=l<r<=safe[2] and safe[1]<=t<b<=safe[3]):
                raise ValueError(f'{name} clipped at frame {f}')
            if overlap(box,bead) or overlap(box,(x0,y0,x1,y1)):
                raise ValueError(f'{name} overlaps native geometry or graph marker: frame {f}')
            if any(overlap(box,other) for _,other in boxes[i+1:]):
                raise ValueError(f'overlapping type at frame {f}: {name}')
            min_type_separation=min(min_type_separation,max(x0-r,l-x1,y0-b,t-y1))
    return dict(checked_source_rows=len(rows),native_viewport=viewport,
                min_geometry_to_viewport_edge_px=min_viewport_margin,
                min_geometry_to_type_clearance_px=min_type_separation,
                graph_probe_outside_axes=0,overlap_frames=0)


def audit(video,receipt,out,cycles_sources=None):
    r=json.loads(receipt.read_text()); base=receipt.parent
    if [r[k] for k in ('width','height','fps','frames')]!=[1080,1920,FPS,COUNT] or digest(video)!=r['sha256']:
        raise ValueError('video identity differs from 45s native render receipt')
    traj=base/'trajectory.npz'; score=base/'score.wav'
    if digest(traj)!=r['trajectory_sha256'] or digest(score)!=r['render_identity']['score_sha256']:
        raise ValueError('math or PCM source differs from receipt')
    rows=r['frame_records']
    if [row['frame'] for row in rows]!=list(range(COUNT)):
        raise ValueError('frame records not in global order')
    d,math=numeric_grid(traj)
    inspect=None
    if cycles_sources:
        from engine.qa_lorenz_blender_release import inspector, captions, formula_ids
        if r['render_identity'].get('backend')!='Blender Cycles' or not r['render_identity'].get('sampled_threshold_caption'):
            raise ValueError('not the full native Cycles sampled-cue edition')
        geometry=geometry_grid(rows,d,[0,0,1080,1920],cycles=True)
        inspect,geometry['decoded_source_binding']=inspector(cycles_sources,r,rows)
    else:
        geometry=geometry_grid(rows,d,r['render_identity']['native_pitch_viewport_xyxy'])
    check_video(video,1080,FPS,COUNT); audio=check_audio(video,RATE*45)
    expected=Path('episodes/EP021/formulas.tex').read_text().splitlines()
    if len(expected)!=3 or [s['tex'] for s in r['formulas']]!=expected:
        raise ValueError('three formulas must match episode source verbatim')
    for i,f in enumerate(r['formulas'],1):
        if f['layer_backend']!='manim': raise ValueError('missing Manim formula')
        for suffix,key in [('.pdf','pdf_sha256'),('.log','log_sha256'),('-manim.svg','svg_sha256'),
                           ('-manim.png','manim_png_sha256')]:
            if digest(base/f'F{i:02d}{suffix}')!=f[key]: raise ValueError(f'formula {i}: {suffix}')
    out.mkdir(parents=True,exist_ok=True)
    portrait=portrait_frames(video,out,frame_count=COUNT,fps=FPS,holds=HOLDS,
                             chosen=CHOSEN,samples=sorted(set(CHOSEN+[179,180,539,540,899,900,1713,1714,2520])),
                             formula_roi=(28,132,289,189),inspect_frame=inspect)
    if cycles_sources:
        portrait['decoded_chinese']=captions(out)
        portrait['decoded_formula_ids']=formula_ids(base,out,r['formulas'])
    f=r['formulas'][1]; w,h=f['display_size']; x,y=476-w//2,400
    with Image.open(base/'F02-manim.png') as im:
        parts=fraction_reference(np.asarray(im.resize((w,h),Image.Resampling.LANCZOS).getchannel('A'))>=155)
    coverage={k:1. for k in parts}
    for rgb in decoded_roi(video,(x,y,x+w,y+h),564,336):
        for k,v in fraction_cover(rgb.max(axis=2)>145,parts).items(): coverage[k]=min(coverage[k],v)
    roi=rows[1594]['overlay_ink']['ink_xyxy']['note']
    votes=[]
    for rgb in decoded_roi(video,roi,1590,128):
        a,b,c=np.moveaxis(rgb.astype(np.int16),-1,0)
        votes.append(int(np.count_nonzero((a>156)&(a-b>18)&(b-c>23))))
    verify_cue_coverage(votes[:124],4)
    if max(votes[124:])>12: raise ValueError('badge remains after its designated interval')
    mix=score_audit(video,r['score'],d,full=True)
    with wave.open(str(score),'rb') as wav:
        if (wav.getframerate(),wav.getnchannels(),wav.getsampwidth(),wav.getnframes())!=(RATE,2,2,45*RATE):
            raise ValueError('unexpected original score dimensions')
        src=np.frombuffer(wav.readframes(wav.getnframes()),'<i2').reshape(-1,2)
    timing=match_cue_waveform(src,pcm(video,2),1594*800,1594*800)
    result=dict(status='PASS_NATIVE_COMPATIBILITY_PROXY',math=math,frames=COUNT,video_sha256=digest(video),
                formula_hashes=[f['pdf_sha256'] for f in r['formulas']],fraction_min_coverage=coverage,
                badge_gold_pixels={'before_max':max(votes[:4]),'during_min':min(votes[4:124]),'after_max':max(votes[124:])},
                portrait=portrait,source_geometry=geometry,exact_muxed_audio=audio,decoded_audio=mix,waveform=timing,
                physical_phone='NOT_RUN',formal_4k_master='NOT_RUN',art_jury='NOT_RUN')
    (out/'acceptance.json').write_text(json.dumps(result,indent=2,ensure_ascii=False)+'\n')
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('video','receipt','out'): p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--cycles-source',action='append',type=Path,help='repeat each authenticated geometry directory in global frame order for native Blender/Manim edition')
    a=p.parse_args(); print(json.dumps(audit(a.video,a.receipt,a.out,a.cycles_source),indent=2,ensure_ascii=False))
