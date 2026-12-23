"""Bind actual EP011 output to mathematical trace, motion, and original score."""
import argparse
import json
import math
from pathlib import Path
import wave
from decimal import Decimal, localcontext

import numpy as np
from PIL import Image

from engine.frame_checkpoint import digest
from engine.join_preview import check_audio, check_video
from engine.lorenz_score import RATE, loudness
from engine.qa_lorenz_details import decoded_roi, match_cue_waveform
from engine.qa_lorenz_score import measure_cue, proxy_pcm
from engine.qa_portrait import portrait_frames
from engine.qa_seams import pcm

FPS, FRAMES, REVEAL = 60, 2400, 1980
HOLDS = [(0,120,'F03'), (144,1980,'F01'), (2004,2160,'F02'), (2184,2400,'F03')]
CHOSEN=[0,240,690,900,1200,1500,1950,2060,2310]
SAMPLES=sorted(set(CHOSEN + [118,120,144,478,480,898,1978,1979,1980,1981,2159,2160,2340,2399]))


def exact_input_escape(a, b, limit):
    """Independent decimal check of the same exact stored binary64 parameter."""
    u=v=Decimal(0)
    for n in range(1,limit+1):
        u,v=u*u-v*v+a,2*u*v+b
        if u*u+v*v>4:
            return n
    return 0


def trace_audit(path):
    source=json.loads(path.read_text()); rows=source['rows']; size=source['size']; xy=source['sentinel_xy']
    if (size,len(rows),len(xy))!=(672,1080,7) or [r['frame'] for r in rows]!=list(range(900,1980)):
        raise ValueError('zoom parameters must bind to each displayed frame in [900,1980)')
    if not all(0.05<=r['escape_fraction']<=.95 and r['precision']=='float64'
               and 256<=r['limit']<=512 and math.isfinite(r['span']) for r in rows):
        raise ValueError('zoom source parameters outside declared mathematical bounds')
    if not (rows[0]['span']==3.25 and abs(rows[-1]['span']-.008)<1e-15
            and rows[0]['limit']==256 and rows[-1]['limit']==512
            and all(r['span']>s['span'] and r['limit']<=s['limit'] for r,s in zip(rows,rows[1:]))):
        raise ValueError('zoom does not continuously narrow its field / increase iteration cap')
    if any(not (0<=x<size and 0<=y<size) for x,y in xy): raise ValueError('invalid sentinel pixel')
    failures=[]
    with localcontext() as ctx:
        ctx.prec=80
        late=exact_input_escape(Decimal('0.2501'),Decimal(0),512)
        radius_boundary=exact_input_escape(Decimal('-2'),Decimal(0),512)
        if late!=312 or radius_boundary!=0:
            raise ValueError('late escape and strict radius controls differ')
        for r in rows:
            a,b=r['center']; span=r['span']; cap=r['limit']
            if not math.isfinite(a) or not math.isfinite(b) or len(r['sentinels'])!=len(xy):
                raise ValueError('bad sampled parameter or count receipt')
            for k,(x,y) in enumerate(xy):
                cr=Decimal.from_float(a+span*((x+.5)/size-.5))
                ci=Decimal.from_float(b-span*((y+.5)/size-.5))
                c=exact_input_escape(cr,ci,cap)
                if c!=r['sentinels'][k]:
                    failures.append((r['frame'],x,y,r['sentinels'][k],c))
    if failures:
        raise ValueError(f'decimal escape countercheck disagrees at {len(failures)} sampled pixels: {failures[:15]}')
    rates=[r['escape_fraction'] for r in rows]
    return {'span_endpoints':[rows[0]['span'],rows[-1]['span']],'zoom_ratio':rows[0]['span']/rows[-1]['span'],
            'frame_count':len(rows),'computed_pixel_samples':len(rows)*size**2,'precision':'binary64',
            'sentinels_checked_with_80_decimal_digits':len(rows)*len(xy),'disagreements':len(failures),
            'min_max_escaped_fraction':[min(rates),max(rates)],'escape_of_c_0_2501':late,
            'scope':'All frames sampled at seven fixed pixels; not an enclosure of all raster points or a proof for dark areas.'}


def audit(video, receipt, score, out):
    r=json.loads(receipt.read_text())
    if tuple(r[k] for k in ('width','height','fps','frames','duration')) != (1080,1920,FPS,FRAMES,40):
        raise ValueError('render receipt is not the full native EP011')
    if digest(video)!=r['sha256'] or digest(score)!=r['score_sha256'] or r.get('formula_backend')!='manim':
        raise ValueError('video/PCM identity or source formula backend does not match receipt')
    z=receipt.parent/'zoom.json'
    if digest(z)!=r['zoom_trace_sha256']:
        raise ValueError('zoom trace bytes do not match render intake')
    math_qc=trace_audit(z)
    check_video(video,1080,FPS,FRAMES)
    sound=check_audio(video,40*RATE)
    levels=loudness(video)
    if not -16<=levels['lufs_i']<=-14 or levels['dbtp']>-1:
        raise ValueError(f'decoded audio violates limits: {levels}')
    out.mkdir(parents=True,exist_ok=True)
    mobile=portrait_frames(video,out,frame_count=FRAMES,fps=FPS,holds=HOLDS,samples=SAMPLES,chosen=CHOSEN,formula_roi=(28,128,289,188))
    sample=REVEAL*RATE//FPS
    if (r['score']['cue_frame'],r['score']['cue_pcm_sample'],r['score']['closing_frame'],r['score']['closing_pcm_sample'])!=(REVEAL,sample,39*FPS,39*RATE):
        raise ValueError('unverified score cue and closing time')
    stereo=pcm(video,2)
    proxy=proxy_pcm(video)
    with wave.open(str(score),'rb') as w:
        if (w.getframerate(),w.getnchannels(),w.getsampwidth(),w.getnframes())!=(RATE,2,2,40*RATE):
            raise ValueError('expected full original 40s 48kHz stereo PCM')
        source=np.frombuffer(w.readframes(w.getnframes()),'<i2').reshape(-1,2)
    x,y,w,h=r['panel_xywh']
    four=[a.astype(np.int16) for a in decoded_roi(video,(x,y,x+w,y+h),REVEAL-2,4)]
    change=[float(np.abs(b-a).mean()) for a,b in zip(four,four[1:])]
    if change[1]<=max(.5,2*max(change[0],change[2])):
        raise ValueError(f'33s orbital boundary-to-relief cut not present: {change}')
    hit,mono=measure_cue(stereo,sample),measure_cue(proxy,sample)
    closing=measure_cue(stereo,39*RATE); tail=stereo[int(39.85*RATE):int(39.99*RATE)]
    tail_ratio=float(np.sqrt(np.mean(tail.astype(float)**2)))/closing['post_rms']
    if min(hit['increase_db'],mono['increase_db'],closing['increase_db'])<6 or tail_ratio>.12:
        raise ValueError('musical reveals or natural closing decay missing')
    cover=list(decoded_roi(video,(0,0,1080,1920),0,1))[0]
    Image.fromarray(cover).save(out/'cover.png')
    return dict(status='PASS_FULL_1080_DECODE',sha256=digest(video),score_sha256=digest(score), math=math_qc,
                video=dict(width=1080,height=1920,fps=60,frames=FRAMES,exact_pts_grid=True),
                audio=sound,levels=levels,mobile_proxy=mobile,reveal_frame=REVEAL,
                reveal_pcm_sample=sample,scene_cut_rgb_mae=change,
                stereo_reveal=hit,band_limited_mono_reveal=mono,
                waveform_alignment=match_cue_waveform(source,stereo,sample,sample),
                closing=closing,tail_ratio=tail_ratio,physical_phone='NOT_RUN')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('video','receipt','score','out'):
        p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(audit(a.video,a.receipt,a.score,a.out),indent=2))
